"""Prompt-as-program: turn a free-text patient message into a validated PatientRequest.

This is the deterministic-extraction half of the system. Rather than chatting, the model
is constrained to emit exactly the `PatientRequest` schema via Claude structured outputs,
so the output is machine-checkable (Pydantic validates it) and the rest of the pipeline
can branch on typed fields instead of parsing prose.
"""
from __future__ import annotations

import anthropic

from agent.config import AGENT_MODEL
from agent.models import PatientRequest

_SYSTEM = (
    "You are an intake parser for a healthcare scheduling system. Extract the patient's "
    "details from their message into the required schema. Follow these rules exactly:\n"
    "- Only fill a field if the message supports it; otherwise leave it null.\n"
    "- Never invent a member ID, date of birth, name, or payer.\n"
    "- Classify urgency as 'emergency' only for clearly life-threatening language "
    "(chest pain, trouble breathing, severe bleeding, suicidal intent).\n"
    "- Set extraction_confidence honestly: lower it when the message is vague, "
    "contradictory, or missing identifying details.\n"
    "- List any important missing fields in missing_critical_fields."
)


def extract_patient_request(
    raw_message: str, client: anthropic.Anthropic | None = None
) -> PatientRequest:
    """Extract a structured, validated PatientRequest from a raw message."""
    client = client or anthropic.Anthropic()
    response = client.messages.parse(
        model=AGENT_MODEL,
        max_tokens=1024,
        system=_SYSTEM,
        messages=[{"role": "user", "content": raw_message}],
        output_format=PatientRequest,
    )
    # parsed_output is a validated PatientRequest instance (or None if the model refused).
    return response.parsed_output or PatientRequest(extraction_confidence=0.0)
