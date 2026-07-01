from fastapi.testclient import TestClient

from services.mock_apis import app, book_appointment, check_eligibility, find_slots

client = TestClient(app)


def test_eligibility_active():
    assert check_eligibility("Aetna", "A2391847")["status"] == "active"


def test_eligibility_inactive_when_member_ends_zero():
    assert check_eligibility("UnitedHealthcare", "U5550")["status"] == "inactive"


def test_eligibility_needs_review_for_unknown_payer():
    assert check_eligibility("MysteryHealth", "X12")["status"] == "needs_review"


def test_find_slots_returns_options_and_urgent_is_sooner():
    routine = find_slots("dermatology", "routine")["slots"]
    urgent = find_slots("dermatology", "urgent")["slots"]
    assert len(routine) == 6
    assert urgent[0]["start"] < routine[0]["start"]


def test_book_is_deterministic():
    a = book_appointment("slot_abc", "Maria Gomez")
    b = book_appointment("slot_abc", "Maria Gomez")
    assert a["confirmation_id"] == b["confirmation_id"]
    assert a["status"] == "booked"


def test_eligibility_endpoint():
    resp = client.post("/eligibility", json={"insurance_payer": "Cigna", "insurance_member_id": "C8821"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "active"
