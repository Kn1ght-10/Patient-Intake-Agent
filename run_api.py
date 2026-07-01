"""Launch the mock healthcare REST services on http://localhost:8000.

    python run_api.py

Run this in one terminal, then run the Streamlit demo or the agent in another.
"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run("services.mock_apis:app", host="127.0.0.1", port=8000, reload=False)
