"""Tool definitions and the dispatcher that executes them.

The agent reasons; this module *acts*. Each tool is a typed function the model can call;
the dispatcher wires those calls to the mock REST services with retries and error
handling, and enforces the hard guardrail that nothing gets booked until eligibility has
been verified **in this session**. The model cannot talk its way around that — the rule
lives in code, not the prompt.
"""
from __future__ import annotations

import time
from typing import Any

import httpx

from agent.config import HTTP_MAX_RETRIES, HTTP_TIMEOUT_SECONDS, MOCK_API_BASE_URL

# --- Tool schemas exposed to the model (strict for guaranteed-valid inputs) --------

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "check_insurance_eligibility",
        "description": (
            "Verify a patient's insurance is active. MUST be called and return 'active' "
            "before booking. Returns active | inactive | needs_review."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "insurance_payer": {"type": "string", "description": "Payer / insurer name"},
                "insurance_member_id": {"type": "string", "description": "Member or subscriber ID"},
            },
            "required": ["insurance_payer", "insurance_member_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "find_available_slots",
        "description": "List open appointment slots for a provider type and urgency level.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "provider_type": {"type": "string", "description": "e.g. 'primary care', 'dermatology'"},
                "urgency": {"type": "string", "enum": ["routine", "urgent"]},
            },
            "required": ["provider_type", "urgency"],
            "additionalProperties": False,
        },
    },
    {
        "name": "book_appointment",
        "description": (
            "Book a specific slot. Only call after eligibility returned 'active' and a "
            "slot_id was obtained from find_available_slots."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "slot_id": {"type": "string"},
                "patient_name": {"type": "string"},
            },
            "required": ["slot_id", "patient_name"],
            "additionalProperties": False,
        },
    },
    {
        "name": "send_confirmation",
        "description": "Send the patient a confirmation message after a successful booking.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "channel": {"type": "string", "enum": ["sms", "email", "phone"]},
                "to": {"type": "string", "description": "Phone number or email to contact"},
                "message": {"type": "string"},
            },
            "required": ["channel", "to", "message"],
            "additionalProperties": False,
        },
    },
    {
        "name": "escalate_to_human",
        "description": (
            "Hand the request to clinical staff. Call this when information is missing, "
            "eligibility is not active, confidence is low, or the situation is an emergency."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "reason": {"type": "string", "description": "Why this needs a human"},
                "summary": {"type": "string", "description": "Short summary of the request so far"},
            },
            "required": ["reason", "summary"],
            "additionalProperties": False,
        },
    },
]


# --- HTTP helper with bounded retries ---------------------------------------------

def _post(path: str, payload: dict, http_client: httpx.Client) -> dict:
    """POST with retry on transient (5xx / network) errors. 4xx is returned as an error."""
    last_exc: Exception | None = None
    for attempt in range(HTTP_MAX_RETRIES + 1):
        try:
            resp = http_client.post(f"{MOCK_API_BASE_URL}{path}", json=payload)
            if resp.status_code >= 500:
                last_exc = RuntimeError(f"server error {resp.status_code}")
                time.sleep(0.2 * (attempt + 1))
                continue
            if resp.status_code >= 400:
                return {"error": f"request rejected ({resp.status_code})", "detail": resp.text}
            return resp.json()
        except (httpx.ConnectError, httpx.ReadTimeout, httpx.RemoteProtocolError) as exc:
            last_exc = exc
            time.sleep(0.2 * (attempt + 1))
    return {"error": "service unavailable", "detail": str(last_exc)}


# --- Session state used to enforce ordering guardrails -----------------------------

class ToolSession:
    """Tracks what has happened so the dispatcher can enforce ordering rules."""

    def __init__(self) -> None:
        self.eligibility_active = False
        self.escalated = False
        self.escalation: dict | None = None
        self.booking: dict | None = None


def dispatch(
    name: str, tool_input: dict, session: ToolSession, http_client: httpx.Client
) -> dict:
    """Execute a tool call. Returns a JSON-serializable result for the model."""
    if name == "check_insurance_eligibility":
        result = _post("/eligibility", tool_input, http_client)
        session.eligibility_active = result.get("status") == "active"
        return result

    if name == "find_available_slots":
        return _post("/slots", tool_input, http_client)

    if name == "book_appointment":
        # Hard guardrail: refuse to book unless eligibility was verified active this session.
        if not session.eligibility_active:
            return {
                "error": "blocked",
                "detail": "Cannot book before insurance eligibility is verified active.",
            }
        result = _post("/book", tool_input, http_client)
        if result.get("status") == "booked":
            session.booking = result
        return result

    if name == "send_confirmation":
        return _post("/notify", tool_input, http_client)

    if name == "escalate_to_human":
        session.escalated = True
        session.escalation = tool_input
        return {"status": "escalated", **tool_input}

    return {"error": "unknown tool", "detail": name}
