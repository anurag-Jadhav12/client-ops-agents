# Results log

Every time a prompt changes, record the version, what changed and the new scores.
Scores come from the eval scripts in `evals/`, compared with the answer key in `evals/answer_key/`.

## Agent 1 – After the call (`prompts/call_agent.md`)

| Version | Date | What changed | Action items found | Wrong date | Missed | Extra | Sentiment correct |
|---|---|---|---|---|---|---|---|
| v1 | 2026-12-21 | First version: simple instructions and JSON fields | 36/36 (100%) | 0 | 0 | 3 | 8/10 |
| v2 | 2026-12-21 | Added rules: firm commitments only (no jokes/remarks), read past the recap, date conversion; clear sentiment rules (polite but worried = negative) | 36/36 (100%) | 0 | 0 | 1 | 9/10 |

Notes on v1:
- Found every required action item, including the 2 "hidden" ones that were not in the call recap.
- 3 extra items: one was a joke ("I'll tell the product team"); two were small implied tasks.
- Sentiment wrong on 2 calls: Davrel Oct 28 (said positive, key says neutral) and Parlina Dec 11 (said neutral, key says negative; a polite but worried HR director).

Notes on v2:
- Extras went down from 3 to 1. The joke is gone. The one extra left (Kenji checking the sync log) is a real promise on the call, so the answer key could arguably include it as "optional".
- Sentiment improved to 9/10: Parlina Dec 11 is now correctly negative. Davrel Oct 28 is still "positive" (key: neutral), which is a borderline call.
- Caveat: each version was run once. Claude's answers vary a little from run to run, so a 1-point change is not proof on its own.
- v1 is saved in `prompts/archive/call_agent_v1.md`.

## Agent 2 – Client inbox (`prompts/inbox_agent.md`)

| Version | Date | What changed | Category | Client | Risk flag | FAQ answers correct | Invented answers | Correct NEEDS A HUMAN |
|---|---|---|---|---|---|---|---|---|
| v1 | 2026-12-21 | First version: categories, priority, risk flag, FAQ-only replies | 30/30 | 30/30 | 27/30 | 9/9 | 0 | 5/5 |
| v2 | 2026-12-21 | Listed risk signals (repeated problem, chasing, sharp tone, supplier/budget review); reason max 15 words | 29/30 | 30/30 | 29/30 | 9/9 | 0 | 5/5 |

Notes on v1:
- Never invented an answer: all 5 questions outside the FAQ got exactly "NEEDS A HUMAN".
- Missed 3 risk flags (#06, #11, #13): frustrated follow-ups ("any update?", "3 times this month") were not seen as risk. The prompt only mentions "angry" or "cancelling".
- The "reason" is often 2-3 sentences instead of one line (not scored, but makes the inbox harder to scan).

Notes on v2:
- Risk flags improved from 27/30 to 29/30. All 3 frustrated follow-ups are now caught.
- New false alarm: #21 (Hannah: "any update on the spam emails?") was flagged as a risk. It's borderline, since she is chasing, but the fix was not overdue yet.
- New mistake: #13 (French, "links expired again, 3 times this month") was classed as a question instead of a bug. Its reply only used FAQ facts (5-day links, change to 7 days), so it is not invented. But it misses the real problem: the links expire before 5 days. A human should check it before sending.
- Reasons are now short (about 13 words on average instead of 2-3 sentences).
- Overall: better at the thing that matters most (spotting unhappy clients), with one small new error. Idea for a future v3: "an email that reports something broken is a bug, even if it also asks a question."

## Agent 3 – Account health (`prompts/health_agent.md`)

| Version | Date | What changed | Correct status |
|---|---|---|---|
| v1 | 2026-12-21 | First version: green/amber/red definitions, top 3 reasons with evidence, one next step | 5/5 |

Notes on v1:
- All 5 clients got the right status, including Quillmont as amber (at risk, but still positive).
- Uses the v2 outputs of Agents 1 and 2. Report date fixed at 2026-12-21 in `config.py`.
- To improve later: the evidence and next steps are long, and one next step said "today (17 Dec)" although the report date is 21 Dec. A future version could ask for shorter text and remind Claude of the report date.
