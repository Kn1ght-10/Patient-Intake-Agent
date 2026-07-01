"""Headless end-to-end demo — run the live agent on the sample messages and print the trace.

Prereqs:
    - ANTHROPIC_API_KEY set
    - mock services running:  python run_api.py
Run:
    python demo.py
    python demo.py 0      # run only sample #0
"""
import sys

from agent.agent import run_intake
from sample_messages import SAMPLES


def main() -> None:
    items = list(SAMPLES.items())
    if len(sys.argv) > 1:
        items = [items[int(sys.argv[1])]]

    for label, message in items:
        print("\n" + "=" * 78)
        print(f"SCENARIO: {label}")
        print(f"MESSAGE : {message}")
        print("-" * 78)
        result = run_intake(message)

        for ev in result.trace:
            if ev["type"] == "extraction":
                r = ev["request"]
                print(f"  extracted: name={r['patient_name']!r} payer={r['insurance_payer']!r} "
                      f"urgency={r['urgency']!r} confidence={r['extraction_confidence']}")
            elif ev["type"] == "guardrail":
                verdict = "ESCALATE" if ev["escalate"] else "proceed"
                print(f"  guardrail: {verdict} — {ev['reason'] or 'all checks passed'}")
            elif ev["type"] == "tool_call":
                print(f"  tool: {ev['name']}({ev['input']}) -> {ev['result']}")
            elif ev["type"] == "assistant_text":
                print(f"  agent: {ev['text']}")

        outcome = "ESCALATED" if result.escalated else (
            f"BOOKED {result.booking['confirmation_id']}" if result.booking else "no booking"
        )
        print(f"  OUTCOME : {outcome}")


if __name__ == "__main__":
    main()
