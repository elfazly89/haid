"""Status saat ini di /analyze: sama dengan `days` hari ini, dan instruksi sesudah darah."""
from datetime import datetime, timedelta, timezone

from server import analyze_cycle

NOW = datetime(2026, 3, 1, 12, tzinfo=timezone.utc)
USER = {"birth_date": "2000-01-01", "kebiasaan_haid_hari": 7, "has_history": False, "previous_haid_periods": []}


def log(id, mulai_hari_lalu, lama_hari=None):
    mulai = NOW - timedelta(days=mulai_hari_lalu)
    return {"id": id, "start_time": mulai.isoformat(), "color": "dark_red", "event_type": "haid",
            "end_time": (mulai + timedelta(days=lama_hari)).isoformat() if lama_hari is not None else None}


def test_status_kini_mengikuti_prioritas_hari_bukan_urutan_segmen():
    # Catatan A tidak pernah dihentikan; catatan B 20 hari kemudian sedang haid.
    r = analyze_cycle([log("A", 22), log("B", 2)], USER, now=NOW)
    assert r["days"][-1]["status"] == "HAID"
    assert r["current_status"] == "HAID" and r["current_event_id"] == "B"
    assert r["ibadah"]["shalat"] == "haram"
    assert "catatan_tidak_ditutup" in r["data_kurang"]
