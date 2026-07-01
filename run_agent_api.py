"""Launch the voice intake web app + agent API.

Prereqs:
    - ANTHROPIC_API_KEY set
    - mock services running in another terminal:  python run_api.py
Run:
    python run_agent_api.py
Then open http://localhost:8500
"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run("services.agent_api:app", host="0.0.0.0", port=8500, reload=False)
