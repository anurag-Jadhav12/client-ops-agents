"""Runs the whole project with one command:

    python main.py

1. Agent 1 analyses every call transcript (follow-up emails are drafts only).
2. Agent 2 sorts every client email (replies are drafts only).
3. Agent 3 rates each client's health and builds outputs/report.html.
4. The evals score everything against the answer key.
5. The report opens in your browser.

Guardrail: this command never changes data/tracker.csv. To add action items to the
tracker, run Agent 1 on a single call and approve with y:
    python agents/call_agent.py data/transcripts/<file>.txt
"""
import webbrowser

import config
from agents import call_agent, health_agent, inbox_agent
from evals import run_all


def main():
    if not config.has_api_key():
        print("No API key found. Add ANTHROPIC_API_KEY to your .env file first.")
        return

    print("\n[1/4] Agent 1 – analysing call transcripts")
    for path in sorted(config.TRANSCRIPTS_DIR.glob("*.txt")):
        print(f"  {path.name}")
        call_agent.analyse_call(path)

    print("\n[2/4] Agent 2 – sorting the inbox")
    inbox_agent.main()

    print("\n[3/4] Agent 3 – checking account health")
    health_agent.main()

    print("\n[4/4] Scoring against the answer key")
    run_all.main()

    report = config.OUTPUTS_DIR / "report.html"
    if report.exists():
        print(f"\nOpening {report.relative_to(config.ROOT)} ...")
        webbrowser.open(report.resolve().as_uri())


if __name__ == "__main__":
    main()
