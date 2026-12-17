"""Rekam ulang golden.json dari engine yang sekarang.

    backend\\.venv\\Scripts\\python backend/tests/fiqh/rekam_golden.py

Setelah engine dipindah, JANGAN merekam ulang hanya supaya tes yang gagal jadi lulus:
kegagalan itu berarti perilaku engine berubah.
"""
import json
from pathlib import Path

if __name__ == "__main__":
    import conftest  # noqa: F401  (sys.path dan JWT_SECRET; di bawah pytest sudah dimuat otomatis)
from server import analyze_cycle
from skenario import SKENARIO

GOLDEN_PATH = Path(__file__).with_name("golden.json")


def ringkas(hasil: dict) -> dict:
    ringkasan = {
        k: hasil[k]
        for k in ("current_status", "current_event_id", "ibadah", "instruksi", "periods", "stats")
    }
    # next_haid_estimate hanya deterministik tanpa log; dengan log ia memakai jam sistem.
    if not hasil["periods"]:
        ringkasan["next_haid_estimate"] = hasil["next_haid_estimate"]
    return ringkasan


if __name__ == "__main__":
    golden = {nama: ringkas(analyze_cycle(logs, user, now=now)) for nama, (logs, user, now) in SKENARIO.items()}
    GOLDEN_PATH.write_text(json.dumps(golden, indent=2) + "\n", encoding="utf-8")
