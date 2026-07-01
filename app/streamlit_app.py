"""Interactive demo for the Patient Intake Agent.

Paste a patient message, watch the agent extract structured data, run its guardrail
check, then orchestrate tools to either book the appointment or escalate to a human.

Prereqs:
    - ANTHROPIC_API_KEY set in the environment
    - the mock services running:  python run_api.py
Run:
    streamlit run app/streamlit_app.py
"""
import os

import streamlit as st

from agent.agent import run_intake
from sample_messages import SAMPLES

st.set_page_config(page_title="Patient Intake Agent", page_icon="🩺", layout="centered")

st.title("🩺 Patient Intake & Scheduling Agent")
st.caption(
    "An autonomous, tool-using agent: it parses a free-text patient message, runs a "
    "guardrail check, then orchestrates eligibility → scheduling → confirmation, or "
    "escalates to a human."
)

if not os.getenv("ANTHROPIC_API_KEY"):
    st.warning("Set ANTHROPIC_API_KEY in your environment before running.", icon="⚠️")

choice = st.selectbox("Try a sample message", ["— custom —", *SAMPLES.keys()])
default_text = SAMPLES.get(choice, "")
message = st.text_area("Inbound patient message", value=default_text, height=140)

if st.button("Run intake", type="primary", disabled=not message.strip()):
    with st.spinner("Agent working…"):
        result = run_intake(message)

    # Outcome banner.
    if result.escalated:
        st.error("Escalated to a human.", icon="🙋")
    elif result.booking:
        st.success(
            f"Booked — confirmation {result.booking['confirmation_id']}", icon="✅"
        )
    else:
        st.info("Finished without a booking.", icon="ℹ️")

    if result.final_message:
        st.markdown(f"**Agent summary:** {result.final_message}")

    # Extracted structured request.
    with st.expander("1 · Extracted request (prompt-as-program)", expanded=True):
        st.json(result.request.model_dump())

    # Step-by-step trace.
    st.subheader("Agent trace")
    for event in result.trace:
        if event["type"] == "guardrail":
            verdict = "escalate" if event["escalate"] else "proceed"
            st.markdown(f"**Guardrail → {verdict}.** {event['reason'] or 'All checks passed.'}")
        elif event["type"] == "assistant_text":
            st.markdown(f"💬 {event['text']}")
        elif event["type"] == "tool_call":
            st.markdown(f"🔧 **{event['name']}**")
            cols = st.columns(2)
            cols[0].caption("input")
            cols[0].json(event["input"])
            cols[1].caption("result")
            cols[1].json(event["result"])
