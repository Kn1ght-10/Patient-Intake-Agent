# Patient Intake & Scheduling Agent

An autonomous, tool-using AI agent that takes a free-text patient message and drives the
full intake workflow end to end: it **extracts** structured data, runs a **guardrail
check**, then **orchestrates** insurance eligibility → scheduling → confirmation — or
**escalates to a human** when it shouldn't act alone.

Built AI-native (with Claude Code) on the Anthropic Claude API. This is a *prototype that
shows the shape of production*, not a toy chatbot — the difference is the guardrails,
the deterministic ordering rules, and the tests.

```
free-text message
      │
      ▼  prompt-as-program (structured outputs)
  PatientRequest  ──►  guardrail check (confidence / required fields / emergency)
      │                       │ escalate?
      ▼  agentic tool loop    └──────────────► escalate_to_human
  check_eligibility ──► find_slots ──► book_appointment ──► send_confirmation
      (REST)              (REST)          (REST, gated)         (REST)
```

## Why an agent, not a chatbot

A chatbot answers. This **acts**: it makes autonomous decisions, calls REST APIs, manages
state across steps, and knows when to stop and hand off. The model reasons; the code
enforces the rules that matter (you cannot book before eligibility is verified — that
guardrail lives in `tools.py`, not in a prompt that can be talked around).

## How it maps to the role

| What the JD asks for | Where it lives |
| --- | --- |
| Agentic software — multi-step AI workflows that orchestrate APIs, decide, manage state | `agent/agent.py` (manual tool loop) |
| Structured prompts as deterministic programs — branching, guardrails, error handling | `agent/extraction.py` (structured outputs) + `agent/guardrails.py` |
| Orchestrate REST APIs, manage configuration state, wire up integrations | `agent/tools.py` → `services/mock_apis.py` (httpx, retries, 4xx/5xx handling) |
| **Voice / conversational AI** (voice-first intake) | `web/index.html` (browser Web Speech API) → `services/agent_api.py` (`POST /intake`) |
| **Full-stack** — backend + frontend | FastAPI agent API + JS/HTML voice UI |
| Engineering depth (Python, REST, JSON, architecture) | typed models, separated layers, bounded retry loop |
| Ships in the direction of scale/reliability | guardrails, retries, tests, Docker, CI — prototypes that aren't throwaway |

## Run it

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...      # Windows: set ANTHROPIC_API_KEY=...

# Terminal 1 — mock healthcare services
python run_api.py

# Terminal 2 — voice-first web app (speak or type a patient request)
python run_agent_api.py          # open http://localhost:8500

# (or) the Streamlit demo
streamlit run app/streamlit_app.py
```

The voice UI uses the browser's built-in Web Speech API (Chrome/Edge) — click **🎤 Speak**,
describe the patient request out loud, and the agent runs the full intake.

Or with Docker:

```bash
ANTHROPIC_API_KEY=sk-ant-... docker compose up
# Voice app at http://localhost:8500  ·  Streamlit at http://localhost:8501
```

## Test it

The full pipeline is tested **without an API key and without a live server** — the Claude
client is scripted and the REST calls are served by the FastAPI app in-process:

```bash
pytest -q
```

Covered: guardrail logic, eligibility/slot/booking rules, the booking-ordering guardrail,
and two end-to-end agent runs (happy-path booking + emergency escalation).

## Design notes

- **Two LLM roles, clearly separated.** Extraction is constrained to a schema (no free
  text); the agent loop is where tool orchestration happens. Each is independently
  testable.
- **Guardrails are code, not vibes.** `should_escalate()` and the dispatcher's
  eligibility gate are deterministic and unit-tested. The prompt *describes* the rules;
  the code *enforces* them.
- **Mock services are real HTTP.** Tools call a FastAPI service over httpx with bounded
  retries, so the orchestration path is the same one you'd use against real payer and
  scheduling APIs — swap the base URL.

## Project layout

```
agent/        extraction · guardrails · tools · agent loop · config · models
services/     mock REST services (eligibility / scheduling / notify)
app/          Streamlit demo UI
tests/        pytest suite (no API key / no server needed)
```

> Healthcare note: this is a demonstration prototype with mock data. It is not a medical
> device and makes no clinical decisions — emergencies and anything uncertain are routed
> to humans by design.
