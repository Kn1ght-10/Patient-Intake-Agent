"""The Patient Intake Agent: a multi-step, tool-using agent that takes an unstructured
patient message and drives the full intake workflow to a terminal state (booked, or
escalated to a human).

Pipeline:
  1. Extract a structured PatientRequest from the message (prompt-as-program).
  2. Run a deterministic guardrail check (confidence / required fields / emergency).
  3. Run the agentic tool loop: verify eligibility -> find a slot -> book -> confirm,
     or escalate. Hard ordering rules are enforced by the dispatcher, not the prompt.

The loop is written manually (rather than via an auto tool-runner) so every tool call
is intercepted, logged, and guardrail-checked.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import anthropic
import httpx

from agent.config import AGENT_MODEL, HTTP_TIMEOUT_SECONDS, MAX_AGENT_STEPS
from agent.extraction import extract_patient_request
from agent.guardrails import should_escalate
from agent.models import PatientRequest
from agent.tools import TOOL_DEFINITIONS, ToolSession, dispatch

_SYSTEM = """You are a patient intake and scheduling agent for a healthcare provider.

Your job: take a parsed patient request and either (a) get them booked with the right
provider, or (b) hand off to a human. Work in this order:

1. Call check_insurance_eligibility. If the result is not "active", call escalate_to_human
   and stop — do not book.
2. Call find_available_slots for the right provider type and urgency.
3. Call book_appointment with one slot_id from step 2.
4. Call send_confirmation to notify the patient on their preferred channel.

Rules:
- Never book before eligibility is "active".
- If the guardrail note below says you must escalate, call escalate_to_human immediately
  with that reason and do nothing else.
- Be decisive: pick a reasonable slot rather than asking the patient to choose.
- When the task is complete (confirmation sent, or escalated), stop and give a one-line
  summary of what you did.
"""


@dataclass
class AgentResult:
    request: PatientRequest
    escalated: bool
    booking: dict | None
    trace: list[dict] = field(default_factory=list)
    final_message: str = ""


def _request_brief(req: PatientRequest, escalate_reason: str) -> str:
    """Render the parsed request + guardrail verdict as the agent's kickoff message."""
    lines = [
        "Parsed patient request:",
        req.model_dump_json(indent=2),
        "",
    ]
    if escalate_reason:
        lines.append(f"GUARDRAIL: You MUST escalate. Reason: {escalate_reason}")
    else:
        lines.append("GUARDRAIL: Clear to proceed with scheduling.")
    return "\n".join(lines)


def run_intake(
    raw_message: str,
    client: anthropic.Anthropic | None = None,
    http_client: httpx.Client | None = None,
) -> AgentResult:
    """Run the full intake pipeline for one patient message."""
    client = client or anthropic.Anthropic()
    own_http = http_client is None
    http_client = http_client or httpx.Client(timeout=HTTP_TIMEOUT_SECONDS)
    trace: list[dict] = []

    try:
        # 1. Structured extraction (prompt-as-program).
        req = extract_patient_request(raw_message, client=client)
        trace.append({"type": "extraction", "request": req.model_dump()})

        # 2. Deterministic guardrail.
        escalate, reason = should_escalate(req)
        trace.append({"type": "guardrail", "escalate": escalate, "reason": reason})

        # 3. Agentic tool loop.
        session = ToolSession()
        messages: list[dict] = [{"role": "user", "content": _request_brief(req, reason)}]
        final_message = ""

        for _ in range(MAX_AGENT_STEPS):
            response = client.messages.create(
                model=AGENT_MODEL,
                max_tokens=1024,
                system=_SYSTEM,
                tools=TOOL_DEFINITIONS,
                messages=messages,
            )
            messages.append({"role": "assistant", "content": response.content})

            text = "".join(b.text for b in response.content if b.type == "text")
            if text:
                trace.append({"type": "assistant_text", "text": text})
                final_message = text

            if response.stop_reason != "tool_use":
                break

            tool_results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                result = dispatch(block.name, block.input, session, http_client)
                trace.append(
                    {"type": "tool_call", "name": block.name, "input": block.input, "result": result}
                )
                tool_results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": str(result)}
                )

            messages.append({"role": "user", "content": tool_results})

            # Terminal states — stop once we've reached a definitive outcome.
            if session.escalated or session.booking is not None:
                # Let the model produce a closing summary on the next turn, then stop.
                continue

        return AgentResult(
            request=req,
            escalated=session.escalated,
            booking=session.booking,
            trace=trace,
            final_message=final_message,
        )
    finally:
        if own_http:
            http_client.close()
