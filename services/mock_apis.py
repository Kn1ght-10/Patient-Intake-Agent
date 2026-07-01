"""Mock healthcare back-end services exposed as a small REST API.

In production these would be real payer eligibility APIs, a scheduling system, and a
notification gateway. Here they are deterministic stand-ins so the agent can orchestrate
real HTTP calls end-to-end without any external dependency.

The pure functions (``check_eligibility`` etc.) hold the logic and are unit-tested
directly; the FastAPI app is a thin HTTP wrapper over them.
"""
from __future__ import annotations

import hashlib
from datetime import date, datetime, timedelta

from fastapi import FastAPI
from pydantic import BaseModel

# --- Deterministic reference data -------------------------------------------------

KNOWN_PAYERS = {"aetna", "unitedhealthcare", "uhc", "cigna", "bluecross", "blue cross", "humana"}

PROVIDER_LEAD_DAYS = {
    "primary care": 2,
    "dermatology": 9,
    "cardiology": 14,
    "pediatrics": 3,
}


# --- Request/response schemas -----------------------------------------------------

class EligibilityRequest(BaseModel):
    insurance_payer: str
    insurance_member_id: str


class SlotsRequest(BaseModel):
    provider_type: str
    urgency: str = "routine"


class BookRequest(BaseModel):
    slot_id: str
    patient_name: str


class NotifyRequest(BaseModel):
    channel: str
    to: str
    message: str


# --- Pure business logic ----------------------------------------------------------

def check_eligibility(payer: str, member_id: str) -> dict:
    """Deterministic eligibility decision.

    - Unknown payer        -> needs_review
    - Member IDs ending 0  -> inactive (simulates a terminated policy)
    - Otherwise            -> active
    """
    payer_norm = (payer or "").strip().lower()
    member = (member_id or "").strip()

    if payer_norm not in KNOWN_PAYERS:
        return {"status": "needs_review", "payer": payer, "reason": "Unrecognized payer"}
    if not member:
        return {"status": "needs_review", "payer": payer, "reason": "Missing member id"}
    if member[-1] == "0":
        return {"status": "inactive", "payer": payer, "reason": "Policy not active"}
    return {"status": "active", "payer": payer, "member_id": member}


def find_slots(provider_type: str, urgency: str = "routine") -> dict:
    """Return a deterministic set of open slots for a provider type."""
    provider_norm = (provider_type or "primary care").strip().lower()
    lead = PROVIDER_LEAD_DAYS.get(provider_norm, 5)
    if urgency == "urgent":
        lead = max(1, lead // 3)  # urgent requests get pulled forward

    start = date.today() + timedelta(days=lead)
    slots = []
    for i in range(3):
        day = start + timedelta(days=i * 2)
        for hour in (9, 14):
            slot_day = f"{day.isoformat()}T{hour:02d}:00"
            slot_id = "slot_" + hashlib.sha1(
                f"{provider_norm}{slot_day}".encode()
            ).hexdigest()[:10]
            slots.append({"slot_id": slot_id, "provider_type": provider_norm, "start": slot_day})
    return {"provider_type": provider_norm, "slots": slots}


def book_appointment(slot_id: str, patient_name: str) -> dict:
    """Confirm a booking deterministically from the slot id."""
    confirmation = "CONF-" + hashlib.sha1(
        f"{slot_id}{patient_name}".encode()
    ).hexdigest()[:8].upper()
    return {
        "status": "booked",
        "confirmation_id": confirmation,
        "slot_id": slot_id,
        "patient_name": patient_name,
        "booked_at": datetime.now().isoformat(timespec="seconds"),
    }


def send_notification(channel: str, to: str, message: str) -> dict:
    return {"status": "sent", "channel": channel, "to": to, "chars": len(message or "")}


# --- FastAPI wrapper --------------------------------------------------------------

app = FastAPI(title="Mock Healthcare Services", version="1.0.0")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/eligibility")
def eligibility_endpoint(req: EligibilityRequest) -> dict:
    return check_eligibility(req.insurance_payer, req.insurance_member_id)


@app.post("/slots")
def slots_endpoint(req: SlotsRequest) -> dict:
    return find_slots(req.provider_type, req.urgency)


@app.post("/book")
def book_endpoint(req: BookRequest) -> dict:
    return book_appointment(req.slot_id, req.patient_name)


@app.post("/notify")
def notify_endpoint(req: NotifyRequest) -> dict:
    return send_notification(req.channel, req.to, req.message)
