"""Deterministic guardrails — the rules that decide when the agent may act on its own
and when it must hand off to a human.

These are plain, side-effect-free functions so they are trivially testable and so the
escalation logic is not buried inside an LLM prompt. The agent prompt references the
same rules, but enforcement lives here.
"""
from agent.config import CONFIDENCE_THRESHOLD, REQUIRED_FIELDS
from agent.models import PatientRequest


def missing_required_fields(req: PatientRequest) -> list[str]:
    """Return the required fields that are absent or blank on the request."""
    missing = []
    for field in REQUIRED_FIELDS:
        value = getattr(req, field, None)
        if value is None or (isinstance(value, str) and not value.strip()):
            missing.append(field)
    return missing


def should_escalate(req: PatientRequest, threshold: float = CONFIDENCE_THRESHOLD) -> tuple[bool, str]:
    """Decide whether this request must go to a human before any booking.

    Returns (escalate, reason). The reason is human-readable and safe to surface.
    """
    if req.urgency == "emergency":
        return True, (
            "Request was classified as an emergency. Automated scheduling is not "
            "appropriate; route to clinical staff and advise the patient to call 911 "
            "if this is life-threatening."
        )

    missing = missing_required_fields(req)
    if missing:
        return True, f"Missing required intake information: {', '.join(missing)}."

    if req.extraction_confidence < threshold:
        return True, (
            f"Low confidence in the parsed request "
            f"({req.extraction_confidence:.2f} < {threshold:.2f}); a human should confirm "
            f"the details before booking."
        )

    return False, ""
