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


def _kasus(logs, now_jam, has_history=False):
    user = {"has_history": has_history, "kebiasaan_haid_hari": 7}
    return logs, user, T0 + timedelta(hours=now_jam)


H = 24  # jam per hari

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
}
