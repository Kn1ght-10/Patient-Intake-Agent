from agent.guardrails import missing_required_fields, should_escalate
from agent.models import PatientRequest


def _complete(**overrides):
    base = dict(
        patient_name="Maria Gomez",
        date_of_birth="1989-04-12",
        insurance_payer="Aetna",
        insurance_member_id="A2391847",
        reason_for_visit="rash",
        urgency="routine",
        extraction_confidence=0.9,
    )
    base.update(overrides)
    return PatientRequest(**base)


def test_complete_request_proceeds():
    escalate, reason = should_escalate(_complete())
    assert escalate is False
    assert reason == ""


def test_missing_fields_detected_and_escalates():
    req = _complete(insurance_member_id=None, reason_for_visit="  ")
    missing = missing_required_fields(req)
    assert "insurance_member_id" in missing
    assert "reason_for_visit" in missing
    escalate, reason = should_escalate(req)
    assert escalate is True
    assert "insurance_member_id" in reason


def test_emergency_always_escalates_even_if_complete():
    escalate, reason = should_escalate(_complete(urgency="emergency"))
    assert escalate is True
    assert "emergency" in reason.lower()


def test_low_confidence_escalates():
    escalate, reason = should_escalate(_complete(extraction_confidence=0.3))
    assert escalate is True
    assert "confidence" in reason.lower()
