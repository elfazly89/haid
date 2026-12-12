"""Tamyiz: membedakan darah kuat dari darah lemah."""
from datetime import datetime, timedelta

from .constants import MAX_HAID_HARI, MIN_HAID_JAM, MIN_SUCI_HARI, PERINGKAT_WARNA
from .types import Siklus


def cari_tamyiz(s: Siklus) -> list[tuple[datetime, datetime]] | None:
    """Rentang tiap haid menurut tamyiz, atau None bila tamyiz tidak sah.

    Darah kuat = warna berperingkat tertinggi dalam siklus. Syarat (Mughni 1/285-286)
    dinilai per rentang kuat: 24 jam s.d. 15 hari, dan berjarak minimal 15 hari dari
    darah kuat lain. Rentang pertama gagal: tidak ada tamyiz. Rentang susulan gagal:
    hanya rentang itu yang bukan haid.
    """
    peringkat = [PERINGKAT_WARNA.get(e.color, 0) for e in s.episodes]
    tertinggi = max(peringkat)
    if min(peringkat) == tertinggi:
        return None
    blok = []  # [mulai, akhir, masih_keluar]
    disela_lemah = False
    for e, p in zip(s.episodes, peringkat):
        if p < tertinggi:
            disela_lemah = True
            continue
        akhir = e.end or s.end
        if blok and not disela_lemah:
            blok[-1][1:] = akhir, e.end is None
        else:
            blok.append([e.start, akhir, e.end is None])
        disela_lemah = False

    jeda = timedelta(days=MIN_SUCI_HARI)
    haid = []
    for i, (mulai, akhir, masih_keluar) in enumerate(blok):
        sebelum = blok[i - 1][1] if i else s.start
        # Darah kuat yang masih keluar setelah 15 hari lemah belum bisa dinilai batas 24 jamnya.
        cukup = akhir - mulai >= timedelta(hours=MIN_HAID_JAM) or (masih_keluar and mulai - sebelum >= jeda)
        sah = (
            cukup
            and akhir - mulai <= timedelta(days=MAX_HAID_HARI)
            and (i == 0 or mulai - sebelum >= jeda)
            and (i == len(blok) - 1 or blok[i + 1][0] - akhir >= jeda)
        )
        if sah:
            haid.append((mulai, akhir))
        elif i == 0:
            return None
    return haid
