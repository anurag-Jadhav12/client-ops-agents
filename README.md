# Client Ops Agents

Three connected AI agents that take care of the admin work client-facing teams lose hours on every week, with every answer **measured against an answer key**.

> **All data in this project is fictional.** "TalentBridge" and its five clients are invented companies, and every person, email and call is made up.

## The problem

People in implementation and customer success spend hours after every call writing notes, follow-ups and tracker updates. Client emails pile up, so urgent ones get missed and the same questions get answered again and again. With 10+ clients, nobody can easily tell which client is *quietly* going wrong.

## The solution

The fictional company **TalentBridge** sells an online recruitment assessment platform to 5 clients. Three agents use Claude (Anthropic's AI model) to help its Customer Success team:

| Agent | What it does |
|---|---|
| **1. After the call** | Reads a call transcript. Returns a summary, decisions, action items (owner and due date), client sentiment and risks. Drafts a follow-up email. Adds action items to the tracker **only after you approve**. |
| **2. Client inbox** | Sorts every email by category, client, priority and risk. For questions, drafts a reply using **only the FAQ**. If the FAQ doesn't cover it, the reply is exactly `NEEDS A HUMAN`. |
| **3. Account health** | Combines each client's calls, emails and overdue tasks. Rates the client green / amber / red with 3 reasons and evidence, suggests a next step, and builds an HTML report. |

```mermaid
flowchart LR
    T[Call transcripts] --> A1[Agent 1<br>After the call]
    E[Client emails] --> A2[Agent 2<br>Client inbox]
    F[FAQ] --> A2
    A1 -- action items,<br>after approval --> TR[Task tracker]
    A1 --> A3[Agent 3<br>Account health]
    A2 --> A3
    TR -- overdue tasks --> A3
    A3 --> R[Weekly health report]
    K[(Answer key)] -.-> EV[Evals: scores]
    A1 -.-> EV
    A2 -.-> EV
    A3 -.-> EV
```

## Demo

> 🎬 *Demo GIF or video coming soon.*
<!-- Replace this line with: ![Demo](docs/demo.gif) or a video link -->

## How to run it

You need Python 3.11+ and an [Anthropic API key](https://console.anthropic.com). Then run these 3 commands:

```bash
pip install -r requirements.txt
cp .env.example .env          # then open .env and paste your API key
python main.py                # runs all 3 agents, scores them, opens the report
```

A full run costs roughly $0.50 and takes a few minutes. I recommend a virtual environment first (`python3.12 -m venv .venv` and `source .venv/bin/activate`).

Other useful commands:

```bash
python agents/call_agent.py data/transcripts/fernway_2026-12-08_quick_sync.txt   # one call, with tracker approval
python evals/run_all.py       # re-score saved results (free, no AI calls)
streamlit run app.py          # optional web app with Calls, Inbox and Health tabs
```

## Results

Scores are the main point of this project: they show the AI's quality is **measured, not trusted**. I wrote an answer key by hand (`evals/answer_key/`) and each eval compares the agents' answers with it. Each time I changed a prompt, I logged the version and new scores in [RESULTS.md](RESULTS.md).

| Agent | Metric | Prompt v1 | Prompt v2 |
|---|---|---|---|
| 1. After the call | Action items found (of 36) | 36 | 36 |
| | Extra items not in the answer key | 3 | **1** |
| | Sentiment correct (of 10) | 8 | **9** |
| 2. Client inbox | Category correct (of 30) | 30 | 29 |
| | Risk flag correct (of 30) | 27 | **29** |
| | FAQ answers correct (of 9) | 9 | 9 |
| | **Invented answers (must be 0)** | **0** | **0** |
| | Correct `NEEDS A HUMAN` (of 5) | 5 | 5 |
| 3. Account health | Correct client status (of 5) | 5 | – |

What changed in v2:
- **Agent 1:** count only firm commitments (no jokes or passing remarks), read past the recap at the end of the call, and clear sentiment rules ("polite but worried" counts as negative).
- **Agent 2:** list the real risk signals: repeated problems, "any update?" chasers, a sharp tone, and supplier or budget reviews.

The v2 Agent 2 prompt caught more unhappy clients but put one email in the wrong category. Fixing one thing can break another, which is why every change is measured. Scores also vary slightly from run to run; see [RESULTS.md](RESULTS.md).

## Guardrails, and why they matter

| Guardrail | Why |
|---|---|
| **Nothing is ever sent.** Follow-up emails and replies are drafts only. | An AI mistake in an email to a client damages trust. A human always reviews first. |
| **The tracker changes only after approval** (`y` in the terminal, or a button in the app). | The tracker is the team's source of truth. Wrong tasks there are worse than no tasks. |
| **Inbox replies use only the FAQ; otherwise `NEEDS A HUMAN`.** | The agent must never invent product facts, prices or contract terms. The eval checks this: invented answers must be 0. |
| **Every AI answer is checked as valid JSON.** If it's invalid, the agent retries once, then logs the error and skips that item. | One broken answer shouldn't crash the run or put bad data into the report. |
| **The API key stays in `.env`**, which is never committed. | Keys on GitHub get stolen and used. |

## What I learned

*(More to add in my own words.)*

- **Defining "correct" was the hardest part.** Writing the answer key meant deciding, for example, whether a polite email asking about a "supplier review" is a risk. The AI can only be measured against decisions a human made clearly.
- **The eval needs testing too.** My first action-item eval gave credit for optional items and showed a score of 108%. I only noticed because the number was impossible.
- **Fixing one thing can break another.** Teaching the inbox agent to spot frustrated clients made it misread one bug report as a question. Without the eval I would not have noticed.
- **The same prompt doesn't give exactly the same answer every time.** Results moved by 1–2 points between runs, so one good run is not proof.
- **Guardrails belong in the design, not just the prompt.** "Drafts only" and "approve before writing" are enforced by how the code works, not by asking the AI nicely.

## Project structure

```
config.py          model name, report date, file paths (one place to change them)
main.py            one command that runs everything
app.py             optional Streamlit web app
prompts/           all instructions for Claude, as readable .md files (old versions in archive/)
agents/            the 3 agents + llm.py (calls Claude and checks the JSON)
data/              fictional clients, tracker, FAQ, 10 call transcripts, 30 emails
evals/             answer key + one eval per agent + run_all.py
outputs/           what the agents produce, including report.html
RESULTS.md         prompt versions and scores over time
```

Built with Python, the [Anthropic SDK](https://github.com/anthropics/anthropic-sdk-python) (Claude Sonnet), pandas and Streamlit.
