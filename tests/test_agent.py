"""End-to-end agent-loop tests with a scripted Anthropic client (no real API calls)."""
from agent.agent import run_intake
from agent.models import PatientRequest
from tests.conftest import FakeAnthropic, FakeResponse, TextBlock, ToolUseBlock


def test_happy_path_books(asgi_http_client):
    parsed = PatientRequest(
        patient_name="Maria Gomez",
        date_of_birth="1989-04-12",
        insurance_payer="Aetna",
        insurance_member_id="A2391847",
        reason_for_visit="rash",
        urgency="routine",
        preferred_provider_type="dermatology",
        preferred_channel="sms",
        contact_phone="2015550148",
        extraction_confidence=0.95,
    )
    script = [
        FakeResponse([ToolUseBlock("check_insurance_eligibility",
                                   {"insurance_payer": "Aetna", "insurance_member_id": "A2391847"})],
                     stop_reason="tool_use"),
        FakeResponse([ToolUseBlock("find_available_slots",
                                   {"provider_type": "dermatology", "urgency": "routine"})],
                     stop_reason="tool_use"),
        FakeResponse([ToolUseBlock("book_appointment",
                                   {"slot_id": "slot_abc", "patient_name": "Maria Gomez"})],
                     stop_reason="tool_use"),
        FakeResponse([ToolUseBlock("send_confirmation",
                                   {"channel": "sms", "to": "2015550148", "message": "You're booked!"})],
                     stop_reason="tool_use"),
        FakeResponse([TextBlock("Booked a dermatology visit and texted a confirmation.")],
                     stop_reason="end_turn"),
    ]
    client = FakeAnthropic(parse_output=parsed, create_script=script)

    result = run_intake("…", client=client, http_client=asgi_http_client)

    assert result.escalated is False
    assert result.booking is not None
    assert result.booking["status"] == "booked"
    assert "Booked" in result.final_message


def test_emergency_escalates(asgi_http_client):
    parsed = PatientRequest(
        patient_name="Dan Wills",
        insurance_payer="Cigna",
        insurance_member_id="C8821",
        reason_for_visit="chest pain",
        urgency="emergency",
        extraction_confidence=0.9,
    )
    script = [
        FakeResponse([ToolUseBlock("escalate_to_human",
                                   {"reason": "emergency", "summary": "chest pain"})],
                     stop_reason="tool_use"),
        FakeResponse([TextBlock("Escalated to clinical staff.")], stop_reason="end_turn"),
    ]
    client = FakeAnthropic(parse_output=parsed, create_script=script)

    result = run_intake("…", client=client, http_client=asgi_http_client)

    assert result.escalated is True
    assert result.booking is None
