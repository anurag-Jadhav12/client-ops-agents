"""Eval for Agent 3: did each client get the right status (green / amber / red)?

First run the agent, then this script:
    python agents/health_agent.py
    python evals/eval_health.py
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config


def main():
    key = json.loads((config.ANSWER_KEY_DIR / "health.json").read_text(encoding="utf-8"))
    health_file = config.OUTPUTS_DIR / "health.json"
    if not health_file.exists():
        print("No outputs/health.json yet – run: python agents/health_agent.py")
        return
    agent = json.loads(health_file.read_text(encoding="utf-8"))
    version = re.search(r"Prompt version: (\S+)", (config.PROMPTS_DIR / "health_agent.md").read_text())
    print(f"\nEval: Agent 3 (health) – prompt {version.group(1) if version else '?'}\n")

    right = 0
    print(f"{'Client':22} {'Answer key':11} {'Agent':8} Result")
    for client, k in key.items():
        status = agent.get(client, {}).get("status", "missing")
        ok = status == k["status"]
        right += ok
        print(f"{client:22} {k['status']:11} {status:8} {'ok' if ok else 'WRONG'}")
    print(f"\nCorrect status: {right}/{len(key)}")
    return right, len(key)


if __name__ == "__main__":
    main()
