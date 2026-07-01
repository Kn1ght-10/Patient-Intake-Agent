"""Tests for the voice intake HTTP API — no API key needed (run_intake is stubbed)."""
from fastapi.testclient import TestClient

import services.agent_api as agent_api
from agent.agent import AgentResult
from agent.models import PatientRequest

client = TestClient(agent_api.app)


def test_index_serves_voice_ui():
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Voice Patient Intake Agent" in resp.text


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_intake_returns_outcome(monkeypatch):
    fake = AgentResult(
        request=PatientRequest(patient_name="Maria Gomez", extraction_confidence=0.9),
        escalated=False,
        booking={"status": "booked", "confirmation_id": "CONF-TEST01"},
        trace=[
            {"type": "guardrail", "escalate": False, "reason": ""},
            {"type": "tool_call", "name": "book_appointment", "input": {}, "result": {"status": "booked"}},
        ],
        final_message="Booked a dermatology visit.",
    )
    monkeypatch.setattr(agent_api, "run_intake", lambda msg: fake)

    resp = client.post("/intake", json={"message": "book me in"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["escalated"] is False
    assert data["booking"]["confirmation_id"] == "CONF-TEST01"
    assert data["summary"] == "Booked a dermatology visit."
    assert any(ev["type"] == "tool_call" for ev in data["trace"])
