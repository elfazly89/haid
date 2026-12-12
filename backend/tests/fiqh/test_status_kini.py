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


# --- Suci sesudah haid atau nifas: ingatkan mandi wajib bila belum ---

def test_suci_sesudah_haid_mengingatkan_mandi_wajib():
    r = analyze_cycle([log("A", 10, 6)], USER, now=NOW)
    assert r["current_status"] == "SUCI" and r["ibadah"] == {"shalat": "wajib", "puasa": "wajib"}
    assert "belum mandi" in r["instruksi"] and "mandi wajib" in r["instruksi"] and "haid" in r["instruksi"]
    assert "seperti biasa" not in r["instruksi"]


def test_suci_sesudah_nifas_mengingatkan_mandi_wajib():
    nifas = {**log("A", 12, 10), "event_type": "melahirkan"}
    r = analyze_cycle([nifas], USER, now=NOW)
    assert r["current_status"] == "SUCI"
    assert "mandi wajib" in r["instruksi"] and "nifas" in r["instruksi"]


def test_lewat_15_hari_sesudah_haid_tidak_lagi_mengingatkan():
    r = analyze_cycle([log("A", 25, 6)], USER, now=NOW)
    assert r["current_status"] == "SUCI" and "mandi wajib" not in r["instruksi"]


def test_hanya_segmen_terakhir_yang_menentukan():
    # Haid 6 hari berakhir 13 hari lalu, lalu darah 10 jam di masa suci (istihadhah):
    # segmen terakhir bukan haid, walaupun haidnya belum lewat 15 hari.
    sela = {**log("B", 2), "end_time": (NOW - timedelta(days=2) + timedelta(hours=10)).isoformat()}
    r = analyze_cycle([log("A", 19, 6), sela], USER, now=NOW)
    terakhir = max(r["periods"], key=lambda p: p["end"])
    assert terakhir["classification"] == "ISTIHADHOH" and terakhir["event_id"] == "B"
    assert r["current_status"] == "SUCI" and "mandi wajib" not in r["instruksi"]
