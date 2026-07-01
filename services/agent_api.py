"""HTTP API + web front-end for the Patient Intake Agent.

Serves the voice intake UI at `/` and exposes `POST /intake`, which runs the full
agent pipeline on a (typed or spoken) message and returns a JSON outcome. This turns
the agent into a deployable service with a real frontend — the voice layer lives in
web/index.html via the browser's Web Speech API.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from agent.agent import run_intake

WEB_DIR = Path(__file__).resolve().parent.parent / "web"

app = FastAPI(title="Voice Patient Intake Agent", version="1.0.0")


class IntakeRequest(BaseModel):
    message: str


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (WEB_DIR / "index.html").read_text(encoding="utf-8")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/intake")
def intake(req: IntakeRequest) -> dict:
    """Run the agent on one message and return a UI-friendly JSON outcome."""
    result = run_intake(req.message)
    return {
        "escalated": result.escalated,
        "booking": result.booking,
        "summary": result.final_message,
        "request": result.request.model_dump(),
        # Only the steps the UI renders, to keep the payload lean.
        "trace": [
            ev for ev in result.trace
            if ev.get("type") in ("guardrail", "assistant_text", "tool_call")
        ],
    }
