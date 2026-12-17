"""Skenario rekaman perilaku engine. `now` selalu tetap agar hasilnya deterministik."""
from datetime import datetime, timedelta, timezone

T0 = datetime(2026, 1, 1, 6, 0, tzinfo=timezone.utc)


def _log(i, mulai_jam, selesai_jam, color="dark_red", event_type="haid"):
    """Jam dihitung dari T0. selesai_jam=None berarti darah masih keluar."""
    return {
        "id": f"log_{i}",
        "start_time": (T0 + timedelta(hours=mulai_jam)).isoformat(),
        "end_time": None if selesai_jam is None else (T0 + timedelta(hours=selesai_jam)).isoformat(),
        "color": color,
        "event_type": event_type,
    }


def _kasus(logs, now_jam, has_history=False, kebiasaan=7, previous_haid_periods=()):
    user = {
        "has_history": has_history,
        "kebiasaan_haid_hari": kebiasaan,
        "previous_haid_periods": [{"start": s, "end": e} for s, e in previous_haid_periods],
    }
    return logs, user, T0 + timedelta(hours=now_jam)


H = 24  # jam per hari

# Sengaja tidak urut: yang terbaru ada di depan.
RIWAYAT = (("2025-12-10", "2025-12-15"), ("2025-11-12", "2025-11-19"))

SKENARIO = {
    "kosong": _kasus([], 0),
    "haid_6_hari": _kasus([_log(1, 0, 6 * H)], 6 * H),
    "10_jam": _kasus([_log(1, 0, 10)], 10),
    "masih_keluar_12_jam": _kasus([_log(1, 0, None)], 12),
    "dua_darah_berjeda_dalam_15_hari": _kasus([_log(1, 0, 3 * H), _log(2, 8 * H, 11 * H)], 11 * H),
    "19_hari_satu_warna_mubtadaah": _kasus([_log(1, 0, 19 * H)], 19 * H),
    "19_hari_satu_warna_mutadah": _kasus([_log(1, 0, 19 * H)], 19 * H, has_history=True),
    "6_hari_merah_tua_lalu_14_hari_flek": _kasus(
        [_log(1, 0, 6 * H), _log(2, 6 * H, 20 * H, color="spotting")], 20 * H
    ),
    "melahirkan_10_hari": _kasus([_log(1, 0, 10 * H, event_type="melahirkan")], 10 * H),
    "nifas_70_hari": _kasus([_log(1, 0, 70 * H, event_type="melahirkan")], 70 * H),
    "dua_siklus_berjeda_20_hari": _kasus([_log(1, 0, 6 * H), _log(2, 26 * H, 31 * H)], 31 * H),
    "kosong_kebiasaan_5": _kasus([], 0, kebiasaan=5),
    "riwayat_tanpa_log": _kasus([], 0, previous_haid_periods=RIWAYAT),
    "riwayat_dengan_log": _kasus([_log(1, 0, 5 * H)], 5 * H, previous_haid_periods=RIWAYAT),
    "keguguran_10_hari": _kasus([_log(1, 0, 10 * H, event_type="keguguran")], 10 * H),
    "haid_lalu_melahirkan": _kasus(
        [_log(1, 0, 3 * H), _log(2, 5 * H, 15 * H, event_type="melahirkan")], 15 * H
    ),
    "haid_lalu_keguguran": _kasus(
        [_log(1, 0, 3 * H), _log(2, 5 * H, 15 * H, event_type="keguguran")], 15 * H
    ),
    "siklus_pendek_lalu_lewat_15_hari_kebiasaan_5": _kasus(
        [_log(1, 0, 6 * H), _log(2, 26 * H, 46 * H)], 46 * H, kebiasaan=5
    ),
    "lewat_15_hari_darah_kuat_23_jam": _kasus(
        [_log(1, 0, 23), _log(2, 23, 20 * H, color="spotting")], 20 * H
    ),
    "lewat_15_hari_darah_kuat_24_jam": _kasus(
        [_log(1, 0, H), _log(2, H, 20 * H, color="spotting")], 20 * H
    ),
    "lewat_15_hari_darah_kuat_15_hari": _kasus(
        [_log(1, 0, 15 * H), _log(2, 15 * H, 20 * H, color="spotting")], 20 * H
    ),
    "lewat_15_hari_darah_kuat_17_hari": _kasus(
        [_log(1, 0, 17 * H), _log(2, 17 * H, 20 * H, color="spotting")], 20 * H
    ),
    "darah_lemah_sebelum_kuat": _kasus(
        [_log(1, 0, 10 * H, color="spotting"), _log(2, 10 * H, 16 * H)], 16 * H
    ),
    "23_jam": _kasus([_log(1, 0, 23)], 23),
    "tepat_24_jam": _kasus([_log(1, 0, H)], H),
    "tepat_15_hari": _kasus([_log(1, 0, 15 * H)], 15 * H),
    "16_hari": _kasus([_log(1, 0, 16 * H)], 16 * H),
    "jeda_tepat_15_hari": _kasus([_log(1, 0, 5 * H), _log(2, 20 * H, 25 * H)], 25 * H),
    "jeda_tepat_14_hari": _kasus([_log(1, 0, 5 * H), _log(2, 19 * H, 24 * H)], 24 * H),
    "now_setelah_periode_terakhir": _kasus([_log(1, 0, 6 * H)], 10 * H),
    "log_tidak_urut": _kasus([_log(2, 26 * H, 31 * H), _log(1, 0, 6 * H)], 31 * H),
    "masih_keluar_20_hari": _kasus([_log(1, 0, None)], 20 * H),
}
