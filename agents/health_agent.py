"""Agent 3: Account health.

For each client it collects:
- its call analyses   (outputs/calls/*.json, made by Agent 1)
- its emails          (outputs/inbox.json, made by Agent 2, plus the email text)
- its overdue tasks   (data/tracker.csv: open tasks due before the report date)
Then it asks Claude for a status (green / amber / red), the top 3 reasons with
evidence, and one next step. Finally it builds outputs/report.html.

How to run (after Agents 1 and 2):
    python agents/health_agent.py
"""
import html
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from agents import llm

REQUIRED_FIELDS = ["status", "reasons", "next_step"]
STATUS_ORDER = {"red": 0, "amber": 1, "green": 2}   # red first in the report


def collect_client_data(client: dict, calls: list, inbox: dict, tracker: pd.DataFrame) -> dict:
    """Gather everything we know about one client into one dictionary."""
    name = client["name"]

    client_calls = [
        {key: call.get(key) for key in ("call_date", "summary", "sentiment", "decisions", "risks")}
        for call in calls if call.get("client") == name
    ]

    client_emails = []
    for file_name, info in inbox.items():
        if info.get("client") == name:
            text = (config.EMAILS_DIR / file_name).read_text(encoding="utf-8")
            client_emails.append({"file": file_name, "category": info["category"],
                                  "risk_flag": info["risk_flag"], "email": text})

    # Overdue = still open, has a due date, and that date is before the report date.
    overdue = tracker[(tracker["client"] == name) & (tracker["status"] == "open")
                      & (tracker["due_date"] != "") & (tracker["due_date"] < config.REPORT_DATE)]

    return {
        "client": client,
        "report_date": config.REPORT_DATE,
        "calls": sorted(client_calls, key=lambda c: c["call_date"] or ""),
        "emails": client_emails,
        "overdue_tasks": overdue[["task", "owner", "due_date"]].to_dict("records"),
    }


def build_report(results: list) -> str:
    """Make a simple HTML page: one card per client, red first."""
    colours = {"red": "#d64545", "amber": "#e0a100", "green": "#2e9d5b"}
    counts = {s: sum(r["status"] == s for r in results) for s in colours}
    cards = []
    for r in sorted(results, key=lambda r: STATUS_ORDER.get(r["status"], 3)):
        c, e = r["client"], html.escape    # e() makes text safe to put inside HTML
        reasons = "".join(
            f"<li><b>{e(x['reason'])}</b><br><span class='evidence'>{e(x['evidence'])}</span></li>"
            for x in r["reasons"][:3]
        )
        cards.append(f"""
        <div class="card" style="border-top: 6px solid {colours.get(r['status'], '#999')}">
          <div class="card-head">
            <h2>{e(c['name'])}</h2>
            <span class="pill" style="background:{colours.get(r['status'], '#999')}">{e(r['status'].upper())}</span>
          </div>
          <p class="meta">{e(c['plan'])} plan · go-live {e(c['go_live_date'])} · contact {e(c['main_contact'])}<br>
             CSM {e(c['customer_success_manager'])} · Implementation {e(c['implementation_manager'])}</p>
          <p class="stats">{r['counts']['calls']} calls · {r['counts']['emails']} emails
             ({r['counts']['risk_emails']} flagged as risk) · {r['counts']['overdue']} overdue tasks</p>
          <ol>{reasons}</ol>
          <p class="next"><b>Next step:</b> {e(r['next_step'])}</p>
        </div>""")

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>TalentBridge – Account health report</title>
<style>
  body {{ font-family: -apple-system, Segoe UI, Helvetica, Arial, sans-serif; background:#f5f6f8; color:#222; margin:0; padding:32px; }}
  header {{ max-width:900px; margin:0 auto 24px; }}
  h1 {{ margin:0 0 4px; font-size:26px; }}
  .sub {{ color:#666; margin:0 0 12px; }}
  .summary span {{ display:inline-block; margin-right:16px; font-weight:600; }}
  .card {{ background:#fff; max-width:900px; margin:0 auto 20px; padding:20px 24px; border-radius:10px; box-shadow:0 1px 3px rgba(0,0,0,.08); }}
  .card-head {{ display:flex; justify-content:space-between; align-items:center; }}
  h2 {{ margin:0; font-size:20px; }}
  .pill {{ color:#fff; padding:4px 12px; border-radius:999px; font-size:13px; font-weight:700; }}
  .meta, .stats {{ color:#666; font-size:14px; margin:6px 0; }}
  ol {{ padding-left:20px; }} li {{ margin-bottom:10px; }}
  .evidence {{ color:#555; font-size:14px; }}
  .next {{ background:#f0f4ff; padding:10px 12px; border-radius:6px; }}
  footer {{ max-width:900px; margin:24px auto 0; color:#888; font-size:13px; }}
</style></head>
<body>
<header>
  <h1>Account health report</h1>
  <p class="sub">TalentBridge Customer Success · report date {config.REPORT_DATE}</p>
  <div class="summary">
    <span style="color:{colours['red']}">● {counts['red']} red</span>
    <span style="color:{colours['amber']}">● {counts['amber']} amber</span>
    <span style="color:{colours['green']}">● {counts['green']} green</span>
  </div>
</header>
{''.join(cards)}
<footer>Generated by AI agents from calls, emails and the task tracker. All data is fictional. Always check before acting.</footer>
</body></html>"""


def main():
    clients = pd.read_csv(config.CLIENTS_CSV).to_dict("records")
    tracker = pd.read_csv(config.TRACKER_CSV, dtype=str).fillna("")
    calls = [json.loads(p.read_text(encoding="utf-8")) for p in config.CALL_OUTPUTS_DIR.glob("*.json")]
    inbox_file = config.OUTPUTS_DIR / "inbox.json"
    inbox = json.loads(inbox_file.read_text(encoding="utf-8")) if inbox_file.exists() else {}
    if not calls or not inbox:
        print("Run Agent 1 (--all) and Agent 2 first, so there is data to look at.")
        return

    system_prompt = llm.load_prompt("health_agent")
    results = []
    for client in clients:
        print(f"Checking {client['name']} ...")
        data = collect_client_data(client, calls, inbox, tracker)
        answer = llm.ask_claude_json(system_prompt, json.dumps(data, indent=2, ensure_ascii=False),
                                     REQUIRED_FIELDS, where=f"health: {client['name']}")
        if answer is None:
            continue
        answer["client"] = client
        answer["counts"] = {
            "calls": len(data["calls"]),
            "emails": len(data["emails"]),
            "risk_emails": sum(e["risk_flag"] for e in data["emails"]),
            "overdue": len(data["overdue_tasks"]),
        }
        results.append(answer)
        print(f"  -> {answer['status'].upper()}")

    health = {r["client"]["name"]: r for r in results}
    (config.OUTPUTS_DIR / "health.json").write_text(json.dumps(health, indent=2, ensure_ascii=False), encoding="utf-8")
    report = config.OUTPUTS_DIR / "report.html"
    report.write_text(build_report(results), encoding="utf-8")
    print(f"\nSaved outputs/health.json and {report.relative_to(config.ROOT)}")


if __name__ == "__main__":
    main()
