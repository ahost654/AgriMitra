"""Quick CLI health check for configured external AI & open data providers."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from backend.app.api.settings_api import check_providers


async def main() -> None:
    res = await check_providers()
    for name, info in res["providers"].items():
        model = f" | model={info['selected_model']}" if info.get("selected_model") else ""
        print(f"- {name:16s} [{info['status']:12s}] {info['message']}{model}")


if __name__ == "__main__":
    asyncio.run(main())
