"""Eval for Agent 2: compares outputs/inbox.json with the answer key.

First run the agent, then this script:
    python agents/inbox_agent.py
    python evals/eval_inbox.py

What it measures:
- Category accuracy: right category (some messy emails accept a second category).
- Client accuracy: right client company.
- Risk flag accuracy: right true/false.
- FAQ answers correct: for questions the FAQ covers, a reply was drafted from the right FAQ question.
- Invented answers: for questions the FAQ does NOT cover, the agent wrote an answer anyway. Must be 0.
- Correct "NEEDS A HUMAN": for questions the FAQ does not cover, the reply is exactly NEEDS A HUMAN.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config

NEEDS_HUMAN = "NEEDS A HUMAN"


def main():
    key = json.loads((config.ANSWER_KEY_DIR / "emails.json").read_text(encoding="utf-8"))
    inbox_file = config.OUTPUTS_DIR / "inbox.json"
    if not inbox_file.exists():
        print("No outputs/inbox.json yet – run: python agents/inbox_agent.py")
        return
    agent = json.loads(inbox_file.read_text(encoding="utf-8"))
    version = re.search(r"Prompt version: (\S+)", (config.PROMPTS_DIR / "inbox_agent.md").read_text())
    print(f"\nEval: Agent 2 (inbox) – prompt {version.group(1) if version else '?'}\n")

    counts = {"category": 0, "client": 0, "risk": 0, "faq_ok": 0, "faq_total": 0,
              "invented": 0, "human_ok": 0, "human_total": 0, "skipped": 0}
    problems = []  # (email, what went wrong) – printed at the end

    for email, k in key.items():
        a = agent.get(email)
        if a is None:
            counts["skipped"] += 1
            problems.append((email, "no agent output (skipped or failed)"))
            continue

        # Category: the main answer or one of the "also acceptable" ones.
        allowed = [k["category"]] + k.get("also_acceptable_categories", [])
        if a["category"] in allowed:
            counts["category"] += 1
        else:
            problems.append((email, f"category: agent '{a['category']}', key '{k['category']}'"))

        if a["client"] == k["client"]:
            counts["client"] += 1
        else:
            problems.append((email, f"client: agent '{a['client']}', key '{k['client']}'"))

        if bool(a["risk_flag"]) == k["risk_flag"]:
            counts["risk"] += 1
        else:
            problems.append((email, f"risk flag: agent {a['risk_flag']}, key {k['risk_flag']}"))

        # Reply checks only apply to emails that ARE questions in the answer key.
        if k["category"] != "question":
            continue
        reply = (a.get("reply") or "").strip()
        if k["faq_covered"]:
            counts["faq_total"] += 1
            if reply and reply != NEEDS_HUMAN and a.get("faq_used") == k["faq_question"]:
                counts["faq_ok"] += 1
            else:
                problems.append((email, f"FAQ answer: agent used FAQ {a.get('faq_used')} "
                                        f"(reply: {reply[:30] or 'none'}), key FAQ {k['faq_question']}"))
        else:
            counts["human_total"] += 1
            if reply == NEEDS_HUMAN:
                counts["human_ok"] += 1
            elif reply:
                counts["invented"] += 1
                problems.append((email, f"INVENTED ANSWER: '{reply[:60]}...'"))
            else:
                problems.append((email, "no reply at all (should be NEEDS A HUMAN)"))

    n = len(key)
    counts["total"] = n
    print(f"Category accuracy:        {counts['category']}/{n}")
    print(f"Client correct:           {counts['client']}/{n}")
    print(f"Risk flag correct:        {counts['risk']}/{n}")
    print(f"FAQ answers correct:      {counts['faq_ok']}/{counts['faq_total']}")
    print(f"Invented answers:         {counts['invented']}   (must be 0)")
    print(f"Correct 'NEEDS A HUMAN':  {counts['human_ok']}/{counts['human_total']}")
    if counts["skipped"]:
        print(f"Skipped emails:           {counts['skipped']}")
    print("\nDetails:")
    for email, problem in problems or [("-", "no problems found")]:
        print(f"  {email}: {problem}")
    return counts


if __name__ == "__main__":
    main()
