"""Central configuration for the Patient Intake Agent.

Everything tunable lives here so the agent's behavior is auditable in one place.
"""
import os

# Claude model that runs the agent loop and the structured extraction.
# Defaults to Anthropic's most capable model; override with AGENT_MODEL.
AGENT_MODEL = os.getenv("AGENT_MODEL", "claude-opus-4-8")

# Base URL of the mock healthcare REST services (eligibility / scheduling / notify).
MOCK_API_BASE_URL = os.getenv("MOCK_API_BASE_URL", "http://localhost:8000")

# Guardrail: below this extraction confidence we do not act autonomously — we escalate.
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.6"))

# Critical fields that must be present before the agent is allowed to book anything.
REQUIRED_FIELDS = [
    "patient_name",
    "date_of_birth",
    "insurance_payer",
    "insurance_member_id",
    "reason_for_visit",
]

# Max agent <-> tool round-trips before we force a stop (prevents runaway loops).
MAX_AGENT_STEPS = int(os.getenv("MAX_AGENT_STEPS", "12"))

# How many times a single REST call is retried on a transient (5xx / network) error.
HTTP_MAX_RETRIES = int(os.getenv("HTTP_MAX_RETRIES", "2"))
HTTP_TIMEOUT_SECONDS = float(os.getenv("HTTP_TIMEOUT_SECONDS", "10"))
