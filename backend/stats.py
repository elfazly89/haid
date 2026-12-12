"""Statistik dan perkiraan dari segmen berhukum. Bukan hukum fikih.

`riwayat` = pasangan (awal, akhir) haid yang diisi manual, datetime ber-zona waktu,
akhirnya inklusif (tanggal terakhir masih haid).
"""
from datetime import datetime, timedelta

from fiqh.types import Segmen, Status

SIKLUS_HARI = 28


def _haid_tetap(segmen: list[Segmen]) -> list[Segmen]:
    """Haid yang sudah tetap, bukan yang masih berjalan."""
    # Haid yakin dari ihtiyath bukan haid yang diketahui lama dan waktunya.
    return [s for s in segmen if s.status == Status.HAID and s.type != "haid_aktif"
            and not s.type.startswith("ihtiyath_")]


def perkiraan_haid_berikutnya(segmen: list[Segmen], riwayat, now: datetime) -> datetime | None:
    """28 hari setelah awal haid terakhir; riwayat manual jadi cadangan. None bila sudah lewat."""
    haid = _haid_tetap(segmen)
    awal = ([haid[-1].start] if haid else []) + ([max(s for s, _ in riwayat)] if riwayat else [])
    for mulai in awal:
        kandidat = mulai + timedelta(days=SIKLUS_HARI)
        if kandidat >= now:
            return kandidat
    return None


def rata_lama_haid(segmen: list[Segmen], riwayat, cadangan: int) -> tuple[float, int]:
    """(rata-rata hari, jumlah haid); `cadangan` dipakai bila belum ada datanya."""
    lama = [(s.end - s.start).total_seconds() / 86400 for s in _haid_tetap(segmen)]
    lama_riwayat = [(e - s).total_seconds() / 86400 + 1 for s, e in riwayat]
    lama += [x for x in lama_riwayat if x > 0]
    return (sum(lama) / len(lama) if lama else cadangan), len(lama)
