"""Runs all three evals and prints one simple results table.

It scores the outputs that are already saved (it does not call Claude, so it's free).
    python evals/run_all.py
"""
import contextlib
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from evals import eval_calls, eval_health, eval_inbox


def quietly(function):
    """Run an eval without printing its detailed output; just return its numbers."""
    with contextlib.redirect_stdout(io.StringIO()):
        return function()


def main():
    calls = quietly(eval_calls.main)
    inbox = quietly(eval_inbox.main)
    health = quietly(eval_health.main)

    rows = []
    if calls:
        totals, sentiment_right, n_calls = calls
        rows += [
            ("Agent 1 – Calls", "Action items found", f"{totals['found']}/{totals['required']}"),
            ("", "Wrong date / missed / extra", f"{totals['wrong_date']} / {totals['missed']} / {totals['extra']}"),
            ("", "Sentiment correct", f"{sentiment_right}/{n_calls}"),
        ]
    if inbox:
        rows += [
            ("Agent 2 – Inbox", "Category correct", f"{inbox['category']}/{inbox['total']}"),
            ("", "Risk flag correct", f"{inbox['risk']}/{inbox['total']}"),
            ("", "FAQ answers correct", f"{inbox['faq_ok']}/{inbox['faq_total']}"),
            ("", "Invented answers (must be 0)", f"{inbox['invented']}"),
            ("", "Correct NEEDS A HUMAN", f"{inbox['human_ok']}/{inbox['human_total']}"),
        ]
    if health:
        right, total = health
        rows.append(("Agent 3 – Health", "Correct client status", f"{right}/{total}"))

    if not rows:
        print("No outputs to score yet. Run: python main.py")
        return
    print("\n=== Results (compared with the answer key) ===\n")
    print(f"{'Agent':18} {'Metric':30} Score")
    print("-" * 58)
    for agent, metric, score in rows:
        print(f"{agent:18} {metric:30} {score}")
    print("\nFor details, run each eval on its own, e.g. python evals/eval_inbox.py")


if __name__ == "__main__":
    main()
