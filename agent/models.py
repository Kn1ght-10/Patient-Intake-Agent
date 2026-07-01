"""Typed data models shared across the agent.

`PatientRequest` is the structured shape the extraction step produces from a free-text
patient message. Keeping it a Pydantic model gives us validation for free and lets the
extraction step use Claude structured outputs.
"""
from typing import Literal, Optional
from pydantic import BaseModel, Field

Urgency = Literal["routine", "urgent", "emergency"]
Channel = Literal["sms", "email", "phone"]


class PatientRequest(BaseModel):
    """Structured representation of an inbound patient intake request."""

    patient_name: Optional[str] = Field(None, description="Full name of the patient")
    date_of_birth: Optional[str] = Field(
        None, description="Date of birth in ISO format YYYY-MM-DD if determinable"
    )
    contact_phone: Optional[str] = Field(None, description="Phone number, digits only if possible")
    contact_email: Optional[str] = Field(None, description="Email address")
    insurance_payer: Optional[str] = Field(
        None, description="Insurance company / payer name, e.g. 'Aetna', 'UnitedHealthcare'"
    )
    insurance_member_id: Optional[str] = Field(None, description="Insurance member / subscriber ID")
    reason_for_visit: Optional[str] = Field(
        None, description="Short summary of why the patient wants an appointment"
    )
    urgency: Optional[Urgency] = Field(
        None, description="How urgent the request is: routine, urgent, or emergency"
    )
    preferred_provider_type: Optional[str] = Field(
        None, description="Type of provider requested, e.g. 'primary care', 'dermatology'"
    )
    preferred_channel: Optional[Channel] = Field(
        None, description="How the patient wants to be contacted back"
    )
    extraction_confidence: float = Field(
        0.0,
        description=(
            "Your confidence from 0.0 to 1.0 that the structured fields above faithfully "
            "represent the message. Lower it when the message is vague, ambiguous, or "
            "internally contradictory."
        ),
    )
    missing_critical_fields: list[str] = Field(
        default_factory=list,
        description="Names of important fields the message did not provide.",
    )
