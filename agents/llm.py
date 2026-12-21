"""Small helper used by every agent to talk to Claude.

It does three things:
1. Sends a prompt to Claude and returns the text of the answer.
2. For JSON answers: checks the JSON is valid and has the fields we expect.
3. If the JSON is broken, retries once. If it is still broken, it writes the
   problem to outputs/errors.log and returns None, so the agent can skip that item.
"""
import json
from datetime import datetime

import anthropic

import config

client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment (.env)


def load_prompt(name: str) -> str:
    """Read a prompt file from the prompts/ folder, e.g. load_prompt("call_agent")."""
    return (config.PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8")


def ask_claude(system_prompt: str, user_text: str) -> str:
    """Send one message to Claude and return its text answer."""
    response = client.beta.messages.create(
        model=config.MODEL,
        max_tokens=16000,
        system=system_prompt,
        messages=[{"role": "user", "content": user_text}],
        # If Claude's safety check declines a request, try again on a backup model.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude declined this request.")
    # The answer can contain several blocks (e.g. thinking); keep only the text.
    return "".join(block.text for block in response.content if block.type == "text").strip()


def _parse_json(text: str):
    """Turn Claude's text into Python data. Removes ```json fences if present."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1]        # drop the first line (```json)
        text = text.rsplit("```", 1)[0]      # drop the closing ```
    return json.loads(text)


def log_error(where: str, message: str) -> None:
    """Append an error line to outputs/errors.log."""
    config.OUTPUTS_DIR.mkdir(exist_ok=True)
    with open(config.OUTPUTS_DIR / "errors.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M} | {where} | {message}\n")


def ask_claude_json(system_prompt: str, user_text: str, required_keys: list, where: str):
    """Ask Claude for JSON. Retry once if it's invalid; otherwise log and return None."""
    for attempt in (1, 2):
        try:
            data = _parse_json(ask_claude(system_prompt, user_text))
            missing = [key for key in required_keys if key not in data]
            if not missing:
                return data
            problem = f"missing fields: {missing}"
        except (json.JSONDecodeError, RuntimeError) as error:
            problem = str(error)
        print(f"  ! Attempt {attempt}: answer was not valid ({problem})")
    log_error(where, problem)
    return None
