"""Tamyiz: membedakan darah kuat dari darah lemah."""
from datetime import datetime, timedelta

from .constants import MAX_HAID_HARI, MIN_HAID_JAM, WARNA_KUAT
from .types import Siklus


def cari_tamyiz(s: Siklus) -> tuple[datetime, datetime] | None:
    """Rentang darah kuat bila ada darah kuat dan lemah, dan kuatnya 24 jam s.d. 15 hari."""
    kuat = [e for e in s.episodes if e.color in WARNA_KUAT]
    if not kuat or len(kuat) == len(s.episodes):
        return None
    mulai = min(e.start for e in kuat)
    akhir = max(e.end or s.end for e in kuat)
    if timedelta(hours=MIN_HAID_JAM) <= akhir - mulai <= timedelta(days=MAX_HAID_HARI):
        return mulai, akhir
    return None
