from agent.tools import ToolSession, dispatch


def test_eligibility_active_sets_session_flag(asgi_http_client):
    session = ToolSession()
    result = dispatch(
        "check_insurance_eligibility",
        {"insurance_payer": "Aetna", "insurance_member_id": "A2391847"},
        session,
        asgi_http_client,
    )
    assert result["status"] == "active"
    assert session.eligibility_active is True


def test_booking_blocked_before_eligibility(asgi_http_client):
    session = ToolSession()
    result = dispatch(
        "book_appointment",
        {"slot_id": "slot_abc", "patient_name": "Maria Gomez"},
        session,
        asgi_http_client,
    )
    assert result["error"] == "blocked"
    assert session.booking is None


def test_booking_allowed_after_eligibility(asgi_http_client):
    session = ToolSession()
    dispatch(
        "check_insurance_eligibility",
        {"insurance_payer": "Aetna", "insurance_member_id": "A2391847"},
        session,
        asgi_http_client,
    )
    result = dispatch(
        "book_appointment",
        {"slot_id": "slot_abc", "patient_name": "Maria Gomez"},
        session,
        asgi_http_client,
    )
    assert result["status"] == "booked"
    assert session.booking is not None


def test_escalate_records_reason(asgi_http_client):
    session = ToolSession()
    result = dispatch(
        "escalate_to_human",
        {"reason": "missing info", "summary": "no member id"},
        session,
        asgi_http_client,
    )
    assert result["status"] == "escalated"
    assert session.escalated is True
