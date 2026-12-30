"""Interactive local setup & credential configuration wizard for AgriMitra AI.

Never asks for server IPs, VPS creds, SSH keys, cookies, or passwords.
Writes credentials directly into the local gitignored `.env` file.
"""

from __future__ import annotations

import secrets
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from backend.app.config import ENV_EXAMPLE_PATH, ENV_PATH, get_settings, update_env_values
from backend.app.database import run_migrations


def main() -> None:
    print("=" * 62)
    print("  AgriMitra AI — Lightweight Local Setup Wizard")
    print("=" * 62)

    if not ENV_PATH.exists() and ENV_EXAMPLE_PATH.exists():
        content = ENV_EXAMPLE_PATH.read_text(encoding="utf-8")
        content = content.replace("APP_SECRET=\n", f"APP_SECRET={secrets.token_urlsafe(32)}\n")
        ENV_PATH.write_text(content, encoding="utf-8")
        print(f"Created {ENV_PATH} from .env.example (with secure APP_SECRET).")

    s = get_settings()
    s.ensure_directories()
    applied = run_migrations(s.database_path)
    print(f"SQLite initialized at {s.database_path} (migrations applied: {applied or 'already up to date'}).")

    if "--non-interactive" in sys.argv:
        print("Non-interactive mode: skipping credential prompts.")
        return

    print("\nEnter API keys to store locally in .env (press Enter to skip/keep existing).")
    print("Keys are OPTIONAL now; you can also configure them anytime inside Settings.\n")
    updates: dict[str, str] = {}

    lang = input(f"Default language [en/te/hi] (current: {s.default_language}): ").strip().lower()
    if lang in {"en", "te", "hi", "ta", "kn", "ml", "mr", "bn", "gu", "pa", "or"}:
        updates["DEFAULT_LANGUAGE"] = lang

    gemini = input("Gemini API Key (https://aistudio.google.com/apikey): ").strip()
    if gemini:
        updates["GEMINI_API_KEY"] = gemini

    groq = input("Groq API Key (https://console.groq.com/keys): ").strip()
    if groq:
        updates["GROQ_API_KEY"] = groq

    datagov = input("data.gov.in API Key (optional, https://www.data.gov.in/): ").strip()
    if datagov:
        updates["DATA_GOV_IN_API_KEY"] = datagov

    hf = input("Hugging Face Token (optional, https://huggingface.co/settings/tokens): ").strip()
    if hf:
        updates["HF_TOKEN"] = hf

    if updates:
        update_env_values(updates)
        print("\nSaved configuration locally to .env (gitignored).")
    else:
        print("\nKeeping existing configuration.")


if __name__ == "__main__":
    main()
