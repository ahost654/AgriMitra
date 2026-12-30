"""Create a consistent local backup archive of AgriMitra AI (excludes .env secrets)."""

from __future__ import annotations

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from backend.app.config import get_settings
from backend.app.services.backup_service import create_backup


def main() -> None:
    label = sys.argv[1] if len(sys.argv) > 1 else "cli"
    info = create_backup(get_settings(), label=label)
    print(f"Backup created: {info['filename']} ({info['size_bytes']} bytes)")
    print(f"Location: {info['path']}")
    print("Note: .env API secrets are intentionally NOT included.")


if __name__ == "__main__":
    main()
