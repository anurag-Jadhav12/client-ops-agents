"""Eval for Agent 1: compares the agent's action items with the answer key.

First run the agent on all calls, then this script:
    python agents/call_agent.py --all --skip-tracker
    python evals/eval_calls.py

How an agent item is matched to an answer-key item:
- the owner must be the same person, and
- the due date must be the same, OR the task wording must be clearly similar.
Results:
- found      = right owner and right date
- wrong date = right owner and task, but a different date
- missed     = answer-key item the agent did not list
- extra      = agent item that is not in the answer key (made up, or wrong owner)
Items marked "optional" in the answer key are never counted as missed or extra.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config

# Small words that don't help when comparing two task descriptions.
STOP_WORDS = {"the", "and", "for", "with", "send", "from", "into", "all", "any", "that", "this", "their", "its"}
MIN_SIMILARITY = 0.25   # share of words two tasks must have in common to count as "the same task"


def words(text: str) -> set:
    """Lower-case meaningful words of a task, e.g. 'Send the logo files' -> {'logo', 'files'}."""
    return {w for w in re.findall(r"[a-zà-ÿ0-9]+", text.lower()) if len(w) > 2 and w not in STOP_WORDS}


def similarity(task_a: str, task_b: str) -> float:
    """How similar two tasks are: 0 = no words in common, 1 = same words."""
    a, b = words(task_a), words(task_b)
    return len(a & b) / len(a | b) if a and b else 0.0


def same_person(name_a: str, name_b: str) -> bool:
    """'Kenji Mori' matches 'Kenji Mori' or 'Kenji Mori (TalentBridge)'; also matches on last name."""
    a, b = (name_a or "").lower(), (name_b or "").lower()
    return a == b or a in b or b in a or (a.split() and b.split() and a.split()[-1] == b.split()[-1])


def score_call(key_items: list, agent_items: list) -> dict:
    """Match agent items to answer-key items for one call."""
    unused = list(agent_items)
    result = {"found": [], "wrong_date": [], "missed": [], "extra": []}
    # Required items first, so optional ones can't "steal" a match.
    for key in sorted(key_items, key=lambda k: k.get("optional", False)):
        best, best_score = None, 0.0
        for item in unused:
            if not same_person(key["owner"], item.get("owner")):
                continue
            sim = similarity(key["task"], item.get("task", ""))
            date_ok = key["due_date"] == item.get("due_date")
            if date_ok or sim >= MIN_SIMILARITY:
                score = sim + (1 if date_ok else 0)
                if score > best_score:
                    best, best_score = item, score
        if best is None:
            if not key.get("optional"):
                result["missed"].append(key)
            continue
        unused.remove(best)
        if key.get("optional"):
            continue                      # optional item listed: fine, but no extra credit
        if key["due_date"] == best.get("due_date"):
            result["found"].append(key)
        else:
            result["wrong_date"].append((key, best))
    result["extra"] = unused
    return result


def main():
    answer_key = json.loads((config.ANSWER_KEY_DIR / "calls.json").read_text(encoding="utf-8"))
    prompt_version = re.search(r"Prompt version: (\S+)", (config.PROMPTS_DIR / "call_agent.md").read_text())
    print(f"\nEval: Agent 1 (calls) – prompt {prompt_version.group(1) if prompt_version else '?'}\n")

    totals = {"required": 0, "found": 0, "wrong_date": 0, "missed": 0, "extra": 0}
    sentiment_right, calls_scored = 0, 0
    print(f"{'Transcript':42} {'Found':>6} {'WrongDate':>10} {'Missed':>7} {'Extra':>6}  Sentiment")
    for transcript, key in answer_key.items():
        output_file = config.CALL_OUTPUTS_DIR / transcript.replace(".txt", ".json")
        if not output_file.exists():
            print(f"{transcript:42} (no agent output – run the agent first)")
            continue
        agent = json.loads(output_file.read_text(encoding="utf-8"))
        r = score_call(key["action_items"], agent.get("action_items", []))
        required = sum(not k.get("optional") for k in key["action_items"])
        sentiment_ok = agent.get("sentiment") == key["sentiment"]
        calls_scored += 1
        sentiment_right += sentiment_ok
        totals["required"] += required
        for name in ("found", "wrong_date", "missed", "extra"):
            totals[name] += len(r[name])
        print(f"{transcript:42} {len(r['found']):>3}/{required:<2} {len(r['wrong_date']):>10} {len(r['missed']):>7} "
              f"{len(r['extra']):>6}  {'ok' if sentiment_ok else 'WRONG (' + str(agent.get('sentiment')) + ')'}")
        # Details, so you can see exactly what went wrong.
        for k in r["missed"]:
            print(f"      missed:     {k['owner']} – {k['task']} ({k['due_date']})")
        for k, a in r["wrong_date"]:
            print(f"      wrong date: {k['owner']} – {k['task']} (key {k['due_date']}, agent {a.get('due_date')})")
        for a in r["extra"]:
            print(f"      extra:      {a.get('owner')} – {a.get('task')} ({a.get('due_date')})")

    if calls_scored == 0:
        return
    found_pct = 100 * totals["found"] / totals["required"]
    print("\n--- Summary ---")
    print(f"Action items found:   {totals['found']}/{totals['required']}  ({found_pct:.0f}%)")
    print(f"Wrong due date:       {totals['wrong_date']}")
    print(f"Missed:               {totals['missed']}")
    print(f"Extra (not in key):   {totals['extra']}")
    print(f"Sentiment correct:    {sentiment_right}/{calls_scored}")
    return totals, sentiment_right, calls_scored


if __name__ == "__main__":
    main()
