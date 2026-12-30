"""Check local system prerequisites (Python, Node.js, npm, disk, RAM) without admin privileges."""

from __future__ import annotations

import ctypes
import platform
import shutil
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]


def get_ram_gb() -> tuple[float, float]:
    if sys.platform == "win32":
        class M(ctypes.Structure):
            _fields_ = [
                ("len", ctypes.c_ulong),
                ("load", ctypes.c_ulong),
                ("total", ctypes.c_ulonglong),
                ("avail", ctypes.c_ulonglong),
                ("tp", ctypes.c_ulonglong),
                ("ap", ctypes.c_ulonglong),
                ("tv", ctypes.c_ulonglong),
                ("av", ctypes.c_ulonglong),
                ("ae", ctypes.c_ulonglong),
            ]
        m = M()
        m.len = ctypes.sizeof(m)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return round(m.total / 1024**3, 2), round(m.avail / 1024**3, 2)
    return 0.0, 0.0


def main() -> int:
    print(f"OS: {platform.platform()}")
    print(f"Python: {sys.version.split()[0]} ({sys.executable})")
    total_ram, avail_ram = get_ram_gb()
    if total_ram:
        print(f"RAM: {avail_ram} GB free / {total_ram} GB total")
    disk = shutil.disk_usage(BASE_DIR)
    print(f"Disk Free: {round(disk.free / 1e9, 1)} GB / {round(disk.total / 1e9, 1)} GB")

    for tool in ("node", "npm", "git"):
        path = shutil.which(tool)
        print(f"{tool}: {path or 'MISSING'}")

    dist_exists = (BASE_DIR / "frontend" / "dist" / "index.html").exists()
    print(f"Frontend built (frontend/dist/index.html): {'YES' if dist_exists else 'NO'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
