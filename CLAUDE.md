# Project: Client Ops Agents

## Who I am and why this project exists
I am Anurag, an Implementation Intern at an HR-tech SaaS company, looking for junior roles in implementation, customer success, business analysis or operations. I am not a software engineer. I want a public GitHub project that shows I can use AI agents to solve a problem every client-facing team has, and that I can explain in job interviews.

**How to work with me**
- Explain each step in plain English before you do it. Keep explanations short.
- Build one part at a time. When a part works, stop, show me how to run it, and wait for my "ok" before you move on.
- Keep the code simple and readable. Add short comments. Avoid clever tricks.
- If something is unclear, ask me. Do not guess.
- After each finished part, suggest a short git commit message and remind me to push.

## The problem
People in client-facing roles lose hours each week on admin work:
1. After every client call: writing notes, listing next steps, sending a follow-up email, updating the tracker, remembering promises.
2. Client emails piling up: urgent ones get missed and the same questions are answered again and again.
3. With 10+ clients, nobody can easily tell which client is quietly going wrong.

## The solution: 3 connected agents
All three use the same fake company and fake clients. Agent 3 uses what Agents 1 and 2 produce.

### Agent 1: After the call (`agents/call_agent.py`)
- Input: one call transcript (.txt).
- Claude returns JSON: `summary` (max 5 lines), `decisions`, `action_items` (task, owner, due_date), `sentiment` (positive / neutral / negative), `risks`.
- Then drafts a short, friendly follow-up email to the client from that JSON.
- Shows me the new action items and adds them to `data/tracker.csv` **only after I type `y`**.
- Saves the output to `outputs/calls/<transcript_name>.json`.

### Agent 2: Client inbox (`agents/inbox_agent.py`)
- Input: the emails in `data/emails/`.
- Claude returns JSON for each email: `category` (urgent / question / bug / request / other), `client`, `priority` (1-3), `reason` (one line), `risk_flag` (true if angry or cancellation-type).
- For questions: drafts a reply using **only** `data/faq.md`. If the answer is not in the FAQ, the reply must be exactly `NEEDS A HUMAN`. It must never invent an answer.
- Saves the output to `outputs/inbox.json`.

### Agent 3: Account health (`agents/health_agent.py`)
- For each client, collects: its call outputs (Agent 1), its emails (Agent 2) and its overdue tasks (`tracker.csv`).
- Claude returns JSON for each client: `status` (green / amber / red), `reasons` (top 3, each with evidence), `next_step` (one suggestion).
- Builds `outputs/report.html`: one card per client, red first, clean and simple design.

## Fake data (build this first)
Fake company: **TalentBridge**, an online recruitment assessment platform. Companies use it to send online tests and video assessments to job candidates. On the TalentBridge side, each client has an **Implementation Manager** (sets up the platform until go-live) and a **Customer Success Manager** (looks after the client after go-live).

**The 5 fake clients** (all names invented):
- A luxury fashion house: hires in 5 countries, needs everything in many languages, very strict about branding.
- A retail chain: hires lots of store staff, needs speed and a simple candidate experience.
- A consulting firm: graduate and intern hiring, rollout done in waves (wave 1, wave 2...).
- A call-centre company: very high-volume hiring, French and Spanish candidates.
- A pharma company: hiring for IT and clinical roles, careful about data and compliance.

**People on the client side:** Talent Acquisition Manager, HR Director, HRIS/IT contact, recruiters.

**Typical client requests** (use in emails and calls): translate candidate emails and messages into 4-5 languages; change the logo, colours or text on the candidate page; add, remove or edit assessment questions; candidates can't open their test link or the link has expired; results not syncing to the client's ATS (their hiring software); move the go-live date; training for recruiters; export data or reports; set up the next wave; invoice and contract questions.

**Typical problems** (include): client slow to send content (logos, translations, questions); a stakeholder changes their mind late; go-live date at risk; unhappy HR director; missing translation found at the last minute; too many candidates complaining about the same issue.

**Style:**
- Mostly English, with about 5 emails in French.
- Write like real busy people: short emails, some vague requests, some typos, some frustration, some follow-ups ("any update on this?").
- Calls sound natural: small talk, interruptions, decisions made and unclear points.
- The 2 unhappy clients and the 1 at-risk client show it through small signals (delays, tone, repeated complaints), not obvious statements.

**Strict rules:** all company and person names are invented and must not resemble any real company or brand. No real brands, products or people. All data is fictional and will be published on public GitHub.

Create:
- `data/clients.csv`: name, plan, go_live_date, main_contact
- `data/tracker.csv`: client, task, owner, due_date, status (some overdue)
- `data/faq.md`: 15 common client questions with answers (candidate links, translations, branding, ATS sync, billing, training, data export...)
- `data/transcripts/`: 10 realistic call transcripts, 1-3 per client, 2-4 minutes of conversation each
- `data/emails/`: 30 client emails as .txt files (include a few questions not covered by the FAQ)
- Make 2 clients clearly unhappy, 1 at risk, and 2 healthy, but keep the signals realistic, not obvious.

Before creating everything, show 2 sample emails and 1 short sample transcript and wait for feedback.

Also create the **answer key** in `evals/answer_key/`:
- `calls.json`: the correct action items for each transcript
- `emails.json`: the correct category, and whether the FAQ covers it, for each email
- `health.json`: the correct status for each client

Show me the answer key so I can check it and correct it myself.

## Evaluation (very important)
Scores are the main point of this project. They show that I measure AI quality and don't just trust it.
- `evals/eval_calls.py`: action items found / missed / wrong compared with the answer key
- `evals/eval_inbox.py`: category accuracy, FAQ answers correct, invented answers (should be 0), correct "NEEDS A HUMAN" replies
- `evals/eval_health.py`: how many clients got the right status
- `evals/run_all.py`: runs all three and prints one simple results table
- Keep a `RESULTS.md` log: each time I change a prompt, record the version, what changed and the new scores.

## Guardrails
- Nothing is ever sent automatically. Emails are drafts only.
- Every tracker change needs my approval (`y`/`n`).
- Inbox replies use only the FAQ. Otherwise `NEEDS A HUMAN`.
- Always ask Claude for JSON and check that it is valid. If it isn't, retry once, then log an error and skip that item.

## Tech
- Python 3.11+, `anthropic` SDK, `python-dotenv`, `pandas`. Use `streamlit` only for the optional UI.
- Use the current Claude Sonnet model. Keep the model name in one place, in `config.py`.
- Keep all prompts in `prompts/` as .md files, not hidden inside the code, so they are easy to read and improve.
- The API key is read from `.env` (`ANTHROPIC_API_KEY=...`). Create `.env.example` and `.gitignore` (which includes `.env`) at the very start. **Never print or commit the key.**
- `requirements.txt` lists all packages.

## Folder structure
```
client-ops-agents/
  CLAUDE.md
  README.md
  RESULTS.md
  requirements.txt
  .env.example
  .gitignore
  config.py
  main.py
  app.py            (optional Streamlit UI)
  prompts/
  agents/
  data/
  evals/
  outputs/
```

## Build order (stop after each step and wait for my "ok")
1. Setup: folders, `.gitignore`, `.env.example`, `requirements.txt`, `config.py`. Show me how to install and add my key.
2. Fake data + answer key. I review it.
3. Agent 1, then its eval. Run it, show the score, then help me improve the prompt once and log both scores.
4. Agent 2, then its eval. Same process.
5. Agent 3, then its eval and the HTML report.
6. `main.py`: one command that runs everything and opens the report.
7. Optional: `app.py` Streamlit UI with 3 tabs (Calls, Inbox, Health).
8. README (see below).

## README (write it at the end, in plain English)
- The problem, in 2-3 lines
- A simple diagram (Mermaid): calls + emails + tracker → 3 agents → weekly report
- How to run it in 3 commands
- A results table: each agent's score, before and after improving the prompts
- Guardrails, and why they matter
- "What I learned": 3-5 honest bullets (I will add my own too)
- Placeholder for a demo GIF or video link
- Note that all data is fake
