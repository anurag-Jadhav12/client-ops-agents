"""Settings shared by every part of the project.

Change the model name here and every agent picks it up.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

# Load ANTHROPIC_API_KEY from the .env file (the key itself is never printed).
load_dotenv()

# The Claude model all agents use (current Claude Sonnet).
MODEL = "claude-sonnet-5-5"

# "Today" for the report. The fake data is set around this date, so we fix it here
# to get the same overdue tasks every time. Change it to date.today() for real data.
REPORT_DATE = "2026-12-21"

# Folder paths, so no other file has to hard-code them.
ROOT = Path(__file__).parent
PROMPTS_DIR = ROOT / "prompts"
DATA_DIR = ROOT / "data"
TRANSCRIPTS_DIR = DATA_DIR / "transcripts"
EMAILS_DIR = DATA_DIR / "emails"
TRACKER_CSV = DATA_DIR / "tracker.csv"
CLIENTS_CSV = DATA_DIR / "clients.csv"
FAQ_FILE = DATA_DIR / "faq.md"
ANSWER_KEY_DIR = ROOT / "evals" / "answer_key"
OUTPUTS_DIR = ROOT / "outputs"
CALL_OUTPUTS_DIR = OUTPUTS_DIR / "calls"


def has_api_key() -> bool:
    """True if a key is set. We only check that it exists; we never print it."""
    key = os.getenv("ANTHROPIC_API_KEY", "")
    return key != "" and key != "your-key-here"


if __name__ == "__main__":
    # Quick self-check: run `python config.py`
    print(f"Model: {MODEL}")
    print(f"API key found: {'yes' if has_api_key() else 'NO - add it to .env'}")
