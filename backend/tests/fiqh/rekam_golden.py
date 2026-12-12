"""Rekam ulang golden.json dari engine yang sekarang.

    backend\\.venv\\Scripts\\python backend/tests/fiqh/rekam_golden.py
"""
import json
from pathlib import Path

if __name__ == "__main__":
    import conftest  # noqa: F401  (sys.path dan JWT_SECRET; di bawah pytest sudah dimuat otomatis)
from server import analyze_cycle
from skenario import SKENARIO

GOLDEN_PATH = Path(__file__).with_name("golden.json")


def ringkas(hasil: dict) -> dict:
    # Tanpa next_haid_estimate: bergantung jam sistem.
    return {k: hasil[k] for k in ("current_status", "ibadah", "periods", "stats")}


if __name__ == "__main__":
    golden = {nama: ringkas(analyze_cycle(logs, user, now=now)) for nama, (logs, user, now) in SKENARIO.items()}
    GOLDEN_PATH.write_text(json.dumps(golden, indent=2) + "\n", encoding="utf-8")
