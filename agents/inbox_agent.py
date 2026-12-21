"""Agent 2: Client inbox.

Reads every email in data/emails/, asks Claude to sort it (category, client,
priority, risk flag) and, for questions, to draft a reply using ONLY the FAQ.
If the FAQ doesn't answer the question, the reply must be exactly "NEEDS A HUMAN".
Replies are drafts only: nothing is ever sent.

How to run (from the project folder):
    python agents/inbox_agent.py
Output: outputs/inbox.json
"""
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from agents import llm

REQUIRED_FIELDS = ["category", "client", "priority", "reason", "risk_flag", "faq_used", "reply"]
EMAILS_AT_ONCE = 5   # how many emails we send to Claude at the same time (saves waiting)


def build_message(email_text: str, client_names: list, faq: str) -> str:
    """Put the client list, the FAQ and the email together into one message for Claude."""
    return (
        "CLIENT LIST:\n" + "\n".join(f"- {name}" for name in client_names)
        + f"\n\nFAQ:\n{faq}\n\nEMAIL:\n{email_text}"
    )


def sort_email(path: Path, system_prompt: str, client_names: list, faq: str):
    """Ask Claude about one email. Returns the result, or None if it failed."""
    message = build_message(path.read_text(encoding="utf-8"), client_names, faq)
    result = llm.ask_claude_json(system_prompt, message, REQUIRED_FIELDS, where=path.name)
    print(f"  {'done   ' if result else 'SKIPPED'} {path.name}")
    return result


def main():
    system_prompt = llm.load_prompt("inbox_agent")
    faq = config.FAQ_FILE.read_text(encoding="utf-8")
    with open(config.CLIENTS_CSV, encoding="utf-8") as f:
        client_names = [row["name"] for row in csv.DictReader(f)]
    paths = sorted(config.EMAILS_DIR.glob("*.txt"))

    print(f"Sorting {len(paths)} emails ...")
    with ThreadPoolExecutor(max_workers=EMAILS_AT_ONCE) as pool:
        results = list(pool.map(lambda p: sort_email(p, system_prompt, client_names, faq), paths))

    # Keep only the emails that worked, keyed by file name.
    inbox = {path.name: result for path, result in zip(paths, results) if result is not None}
    config.OUTPUTS_DIR.mkdir(exist_ok=True)
    out_file = config.OUTPUTS_DIR / "inbox.json"
    out_file.write_text(json.dumps(inbox, indent=2, ensure_ascii=False), encoding="utf-8")

    # Print the inbox, most important first.
    print(f"\n{'Email':14} {'Pri':>3}  {'Category':9} {'Risk':5} {'Client':20} Reason")
    for name, r in sorted(inbox.items(), key=lambda item: (item[1]["priority"], item[0])):
        risk = "YES" if r["risk_flag"] else ""
        print(f"{name:14} {r['priority']:>3}  {r['category']:9} {risk:5} {r['client'][:20]:20} {r['reason']}")
    needs_human = [n for n, r in inbox.items() if r["reply"] == "NEEDS A HUMAN"]
    drafted = [n for n, r in inbox.items() if r["reply"] and r["reply"] != "NEEDS A HUMAN"]
    print(f"\nReplies drafted from the FAQ: {len(drafted)}   |   NEEDS A HUMAN: {len(needs_human)} {needs_human}")
    print(f"Saved {out_file.relative_to(config.ROOT)}  (replies are drafts only – nothing was sent)")


if __name__ == "__main__":
    main()
