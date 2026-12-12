"""Tamyiz: membedakan darah kuat dari darah lemah."""
from datetime import datetime, timedelta

from .constants import MAX_HAID_HARI, MIN_HAID_JAM, MIN_SUCI_HARI, PERINGKAT_WARNA
from .types import Siklus


def cari_tamyiz(s: Siklus) -> list[tuple[datetime, datetime]] | None:
    """Rentang tiap haid menurut tamyiz, atau None bila tamyiz tidak sah.

    Darah kuat = warna berperingkat tertinggi dalam siklus. Syarat (Mughni 1/285-286):
    tiap rentang kuat 24 jam s.d. 15 hari; bila darah lemah disusul darah kuat lagi,
    jaraknya minimal 15 hari dan darah kuat itu haid yang lain.
    """
    tertinggi = max(PERINGKAT_WARNA.get(e.color, 0) for e in s.episodes)
    blok = []  # [mulai, akhir, masih_keluar]
    disela_lemah = False
    for e in s.episodes:
        if PERINGKAT_WARNA.get(e.color, 0) < tertinggi:
            disela_lemah = True
            continue
        akhir = e.end or s.end
        if blok and not disela_lemah:
            blok[-1][1:] = akhir, e.end is None
        elif blok and e.start - blok[-1][1] < timedelta(days=MIN_SUCI_HARI):
            return None
        else:
            blok.append([e.start, akhir, e.end is None])
        disela_lemah = False
    if all(PERINGKAT_WARNA.get(e.color, 0) == tertinggi for e in s.episodes):
        return None
    for i, (mulai, akhir, masih_keluar) in enumerate(blok):
        # Haid berikutnya yang masih keluar belum bisa dinilai batas 24 jamnya.
        cukup = akhir - mulai >= timedelta(hours=MIN_HAID_JAM) or (i > 0 and masih_keluar)
        if not cukup or akhir - mulai > timedelta(days=MAX_HAID_HARI):
            return None
    return [(mulai, akhir) for mulai, akhir, _ in blok]
