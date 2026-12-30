"""Validate and restore an AgriMitra AI backup archive with explicit confirmation."""

from __future__ import annotations

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from backend.app.config import get_settings
from backend.app.services.backup_service import list_backups, restore_backup, validate_backup_archive


def main() -> int:
    s = get_settings()
    backups = list_backups(s)
    if not backups:
        print("No backup archives found in data/backups/.")
        return 1

    print("Available backups:")
    for idx, b in enumerate(backups, start=1):
        print(f"  [{idx}] {b['filename']} ({b['size_bytes']} bytes)")

    choice = sys.argv[1] if len(sys.argv) > 1 else input("\nEnter backup number or filename: ").strip()
    if choice.isdigit():
        idx = int(choice) - 1
        if idx < 0 or idx >= len(backups):
            print("Invalid selection.")
            return 1
        filename = backups[idx]["filename"]
    else:
        filename = choice

    path = s.backup_directory / filename
    val = validate_backup_archive(path)
    print(f"Validated {filename}: SQLite integrity OK ({val['entry_count']} entries).")

    confirm = input(f"Replace current local database/uploads with '{filename}'? [yes/no]: ").strip().lower()
    if confirm != "yes":
        print("Restore cancelled.")
        return 0

    res = restore_backup(filename, s, confirmed=True)
    print(f"Restored from {res['restored_from']}. Pre-restore safety snapshot: {res['safety_backup']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
