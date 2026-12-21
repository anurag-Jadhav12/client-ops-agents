"""Optional web interface for the project, with 3 tabs: Calls, Inbox, Health.

How to run (from the project folder, with the venv on):
    streamlit run app.py
It opens in your browser. Buttons marked "uses Claude" make API calls (they cost a few cents).

Demo mode: if no API key is found (e.g. on a public website), the app only shows saved
results. Buttons that call Claude or change the tracker are hidden, so visitors can't
spend money or change data.
"""
import json

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import config
from agents import call_agent, health_agent, inbox_agent
from evals import eval_calls, eval_health, eval_inbox
from evals.run_all import quietly

st.set_page_config(page_title="Client Ops Agents", layout="wide")
st.title("Client Ops Agents")
st.caption("TalentBridge (fictional) · AI agents for client-facing admin work · "
           "All data is fictional · Emails are drafts only, nothing is ever sent")

# No API key = public demo: show saved results only.
DEMO_MODE = not config.has_api_key()
if DEMO_MODE:
    st.info("**Demo mode:** showing saved results from the last run. "
            "AI buttons are turned off here. Run the project locally to use them.")

# Remember which calls were added to the tracker during this session (avoids adding twice).
if "added_to_tracker" not in st.session_state:
    st.session_state.added_to_tracker = set()


# ---------- Sidebar: settings and scores ----------
with st.sidebar:
    st.subheader("Settings")
    st.write(f"Model: `{config.MODEL}`")
    st.write(f"Report date: {config.REPORT_DATE}")
    st.subheader("Scores vs answer key")
    calls_score = quietly(eval_calls.main)
    inbox_score = quietly(eval_inbox.main)
    health_score = quietly(eval_health.main)
    if calls_score:
        totals, sentiment_right, n = calls_score
        st.metric("Calls: action items found", f"{totals['found']}/{totals['required']}")
    if inbox_score:
        st.metric("Inbox: invented answers", inbox_score["invented"], help="Must be 0")
        st.metric("Inbox: category correct", f"{inbox_score['category']}/{inbox_score['total']}")
    if health_score:
        st.metric("Health: correct status", f"{health_score[0]}/{health_score[1]}")


tab_calls, tab_inbox, tab_health = st.tabs(["📞 Calls", "📥 Inbox", "🩺 Health"])

# ---------- Tab 1: Calls (Agent 1) ----------
with tab_calls:
    transcripts = sorted(config.TRANSCRIPTS_DIR.glob("*.txt"))
    path = st.selectbox("Choose a call", transcripts, format_func=lambda p: p.name)
    saved_file = config.CALL_OUTPUTS_DIR / f"{path.stem}.json"

    left, right = st.columns(2)
    with left:
        st.subheader("Transcript")
        st.text_area("Transcript", path.read_text(encoding="utf-8"), height=500, label_visibility="collapsed")
    with right:
        st.subheader("Agent 1 analysis")
        if not DEMO_MODE and st.button("Analyse this call (uses Claude)"):
            with st.spinner("Asking Claude..."):
                call_agent.analyse_call(path)
        if not saved_file.exists():
            st.info("Not analysed yet." + ("" if DEMO_MODE else " Click the button above."))
        else:
            result = json.loads(saved_file.read_text(encoding="utf-8"))
            mood = {"positive": "🟢", "neutral": "🟡", "negative": "🔴"}.get(result["sentiment"], "")
            st.write(f"**Sentiment:** {mood} {result['sentiment']}")
            st.write(f"**Summary:** {result['summary']}")
            st.write("**Risks:**")
            for risk in result["risks"] or ["(none)"]:
                st.write(f"- {risk}")
            st.write("**Action items:**")
            st.dataframe(pd.DataFrame(result["action_items"]), hide_index=True, use_container_width=True)
            st.text_area("Follow-up email (DRAFT – not sent)", result["followup_email_draft"], height=220)

            # Guardrail: the tracker changes only after you click the approval button.
            if DEMO_MODE:
                st.caption("In the full version, an approval button adds these items to the tracker.")
            elif path.name in st.session_state.added_to_tracker:
                st.success("These action items were added to the tracker.")
            elif st.button(f"✅ Approve: add {len(result['action_items'])} items to the tracker"):
                call_agent.append_to_tracker(result)
                st.session_state.added_to_tracker.add(path.name)
                st.rerun()

    with st.expander("Current tracker (data/tracker.csv)"):
        st.dataframe(pd.read_csv(config.TRACKER_CSV), hide_index=True, use_container_width=True)

# ---------- Tab 2: Inbox (Agent 2) ----------
with tab_inbox:
    if not DEMO_MODE and st.button("Sort the inbox again (uses Claude)"):
        with st.spinner("Sorting 30 emails..."):
            inbox_agent.main()
    inbox_file = config.OUTPUTS_DIR / "inbox.json"
    if not inbox_file.exists():
        st.info("The inbox has not been sorted yet. Click the button above.")
    else:
        inbox = json.loads(inbox_file.read_text(encoding="utf-8"))
        table = pd.DataFrame([
            {"email": name, "priority": r["priority"], "category": r["category"],
             "risk": "⚠️" if r["risk_flag"] else "", "client": r["client"], "reason": r["reason"]}
            for name, r in inbox.items()
        ]).sort_values(["priority", "email"])

        col1, col2 = st.columns([3, 1])
        categories = col1.multiselect("Category", sorted(table["category"].unique()), default=sorted(table["category"].unique()))
        risk_only = col2.checkbox("Only risk emails")
        shown = table[table["category"].isin(categories)]
        if risk_only:
            shown = shown[shown["risk"] != ""]
        st.dataframe(shown, hide_index=True, use_container_width=True)

        st.subheader("Read an email")
        chosen = st.selectbox("Email", list(shown["email"]))
        if chosen:
            left, right = st.columns(2)
            left.text_area("Original email", (config.EMAILS_DIR / chosen).read_text(encoding="utf-8"), height=300)
            reply = inbox[chosen]["reply"]
            with right:
                if reply == "NEEDS A HUMAN":
                    st.error("NEEDS A HUMAN – the FAQ doesn't answer this question.")
                elif reply:
                    st.text_area(f"Draft reply from FAQ #{inbox[chosen]['faq_used']} (DRAFT – check before sending)", reply, height=300)
                else:
                    st.info("Not a question, so no reply is drafted.")

# ---------- Tab 3: Health (Agent 3) ----------
with tab_health:
    if not DEMO_MODE and st.button("Rebuild the health report (uses Claude)"):
        with st.spinner("Checking 5 clients..."):
            health_agent.main()
    report = config.OUTPUTS_DIR / "report.html"
    if report.exists():
        components.html(report.read_text(encoding="utf-8"), height=1400, scrolling=True)
    else:
        st.info("No report yet. Click the button above (run Calls and Inbox first).")
