"""Agent 1: After the call.

Reads a call transcript, asks Claude for a structured analysis (JSON),
drafts a follow-up email, and adds action items to the tracker only if you type y.

How to run (from the project folder):
    python agents/call_agent.py data/transcripts/fernway_2026-12-08_quick_sync.txt
    python agents/call_agent.py --all --skip-tracker     (all calls, no tracker questions; used by the eval)
"""
import csv
import json
import sys
from pathlib import Path

# Let this script find config.py in the project folder.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from agents import llm

REQUIRED_FIELDS = ["summary", "decisions", "action_items", "sentiment", "risks"]


def read_header(text: str) -> dict:
    """Read the 'Call:', 'Date:' and 'Attendees:' lines at the top of a transcript."""
    header = {}
    for line in text.splitlines():
        if not line.strip():          # the header ends at the first empty line
            break
        key, _, value = line.partition(":")
        header[key.strip()] = value.strip()
    return header


def analyse_call(path: Path):
    """Analyse one transcript and save the result. Returns the result, or None on error."""
    text = path.read_text(encoding="utf-8")
    header = read_header(text)

    # 1. Ask Claude for the analysis as JSON.
    result = llm.ask_claude_json(llm.load_prompt("call_agent"), text, REQUIRED_FIELDS, where=path.name)
    if result is None:
        print(f"  Skipped {path.name} (see outputs/errors.log)")
        return None

    # Add facts we know from the file itself.
    result["client"] = header.get("Call", "").split(" – ")[0]   # "Maison Davrel – Status review" -> "Maison Davrel"
    result["call_date"] = header.get("Date")
    result["transcript"] = path.name

    # 2. Ask Claude to draft the follow-up email (a draft only: it is never sent).
    call_details = "\n".join(f"{key}: {value}" for key, value in header.items())
    analysis = json.dumps({k: result[k] for k in REQUIRED_FIELDS}, indent=2)
    result["followup_email_draft"] = llm.ask_claude(
        llm.load_prompt("followup_email"), f"{call_details}\n\nAnalysis:\n{analysis}"
    )

    # 3. Save everything to outputs/calls/<transcript name>.json
    config.CALL_OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    out_file = config.CALL_OUTPUTS_DIR / f"{path.stem}.json"
    out_file.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  Saved {out_file.relative_to(config.ROOT)}")
    return result


def show_result(result: dict) -> None:
    """Print the analysis in a readable way."""
    print(f"\n=== {result['client']} ({result['call_date']}) – sentiment: {result['sentiment']} ===")
    print(f"\nSummary:\n{result['summary']}")
    print("\nDecisions:")
    for decision in result["decisions"]:
        print(f"  - {decision}")
    print("\nRisks:")
    for risk in result["risks"] or ["(none)"]:
        print(f"  - {risk}")
    print("\nAction items:")
    for item in result["action_items"]:
        print(f"  - {item['task']}  |  {item['owner']}  |  due {item['due_date'] or 'no date'}")
    print(f"\n--- Follow-up email (DRAFT, not sent) ---\n{result['followup_email_draft']}\n")


def add_to_tracker(result: dict) -> None:
    """Ask for approval, then append the action items to data/tracker.csv."""
    items = result["action_items"]
    if not items:
        return
    answer = input(f"Add these {len(items)} action items to the tracker? (y/n): ").strip().lower()
    if answer != "y":
        print("  Tracker not changed.")
        return
    append_to_tracker(result)
    print(f"  Added {len(items)} items to data/tracker.csv")


def append_to_tracker(result: dict) -> None:
    """Write the action items to data/tracker.csv. Only call this after the user approved."""
    with open(config.TRACKER_CSV, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        for item in result["action_items"]:
            writer.writerow([result["client"], item["task"], item["owner"], item["due_date"] or "", "open"])


def main():
    args = sys.argv[1:]
    skip_tracker = "--skip-tracker" in args
    if "--all" in args:
        paths = sorted(config.TRANSCRIPTS_DIR.glob("*.txt"))
    else:
        paths = [Path(a) for a in args if not a.startswith("--")]
    if not paths:
        print(__doc__)
        return

    for path in paths:
        print(f"\nAnalysing {path.name} ...")
        result = analyse_call(path)
        if result is None:
            continue
        show_result(result)
        if not skip_tracker:
            add_to_tracker(result)


if __name__ == "__main__":
    main()
