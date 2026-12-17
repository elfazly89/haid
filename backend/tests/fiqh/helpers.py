"""Pembuat data tes: hari ke-n dihitung dari 1 Januari 2026 UTC."""
from datetime import datetime, timedelta, timezone

from fiqh.types import Episode


def d(n, jam=0):
    return datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(days=n - 1, hours=jam)


def darah(dari, sampai, warna="dark_red", jenis="haid"):
    """Darah hari `dari..sampai` inklusif; sampai=None berarti masih keluar."""
    end = None if sampai is None else d(sampai + 1)
    return Episode(id=f"{jenis}_{dari}_{warna}", start=d(dari), end=end, color=warna, event_type=jenis)
