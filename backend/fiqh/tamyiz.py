"""Tamyiz: membedakan darah kuat dari darah lemah."""
from datetime import datetime, timedelta

from .constants import MAX_HAID_HARI, MAX_NIFAS_HARI, MIN_HAID_JAM, MIN_SUCI_HARI, PERINGKAT_WARNA
from .timeline import KELAHIRAN
from .types import Siklus


def _blok_kuat(s: Siklus) -> list[list] | None:
    """Rentang darah kuat [mulai, akhir, masih_keluar], atau None bila warnanya sama semua.

    Darah kuat = warna berperingkat tertinggi dalam siklus. Catatan kelahiran berdurasi nol
    (melahirkan tanpa darah) bukan darah, jadi warnanya tidak dihitung.
    """
    episodes = [e for e in s.episodes if not (e.event_type in KELAHIRAN and e.end is not None and e.end <= e.start)]
    if not episodes:
        return None
    peringkat = [PERINGKAT_WARNA.get(e.color, 0) for e in episodes]
    tertinggi = max(peringkat)
    if min(peringkat) == tertinggi:
        return None
    blok = []
    disela_lemah = False
    for e, p in zip(episodes, peringkat):
        if p < tertinggi:
            disela_lemah = True
            continue
        akhir = e.end or s.end
        if blok and not disela_lemah:
            blok[-1][1:] = akhir, e.end is None
        else:
            blok.append([e.start, akhir, e.end is None])
        disela_lemah = False
    return blok


def _haid_sah(blok: list[list], i: int, awal_siklus: datetime) -> bool:
    """Syarat haid tamyiz untuk rentang kuat ke-i (Mughni 1/285-286)."""
    mulai, akhir, masih_keluar = blok[i]
    sebelum = blok[i - 1][1] if i else awal_siklus
    jeda = timedelta(days=MIN_SUCI_HARI)
    # Darah kuat yang masih keluar setelah 15 hari lemah belum bisa dinilai batas 24 jamnya.
    cukup = akhir - mulai >= timedelta(hours=MIN_HAID_JAM) or (masih_keluar and mulai - sebelum >= jeda)
    return (
        cukup
        and akhir - mulai <= timedelta(days=MAX_HAID_HARI)
        and (i == 0 or mulai - sebelum >= jeda)
        and (i == len(blok) - 1 or blok[i + 1][0] - akhir >= jeda)
    )


def cari_tamyiz(s: Siklus) -> list[tuple[datetime, datetime]] | None:
    """Rentang tiap haid menurut tamyiz, atau None bila tamyiz tidak sah.

    Syarat dinilai per rentang kuat: 24 jam s.d. 15 hari, dan berjarak minimal 15 hari
    dari darah kuat lain. Rentang pertama gagal: tidak ada tamyiz. Rentang susulan gagal:
    hanya rentang itu yang bukan haid.
    """
    blok = _blok_kuat(s)
    if blok is None:
        return None
    haid = []
    for i, (mulai, akhir, _) in enumerate(blok):
        if _haid_sah(blok, i, s.start):
            haid.append((mulai, akhir))
        elif i == 0:
            return None
    return haid


def cari_tamyiz_nifas(s: Siklus) -> tuple[datetime, list[tuple[datetime, datetime]]] | None:
    """(akhir nifas, rentang haid sesudahnya) menurut tamyiz, atau None bila tidak sah.

    Raudhah 1/178: syarat tamyiz nifas hanya darah kuat tidak lebih dari 60 hari; tidak
    ada batas paling sedikit darah kuat maupun darah lemah. Di sini darah kuat harus mulai
    sejak darah pertama (nifas dimulai saat darah terlihat, Majmu' 2/529); batas 60 hari
    tetap dari kelahiran. Darah kuat susulan dinilai seperti tamyiz haid; yang tidak
    memenuhi syarat istihadhah.
    """
    blok = _blok_kuat(s)
    if blok is None:
        return None
    darah_pertama = min((e.start for e in s.episodes if e.end is None or e.end > e.start), default=s.start)
    mulai, akhir, masih_keluar = blok[0]
    if mulai != darah_pertama or masih_keluar or akhir - s.start > timedelta(days=MAX_NIFAS_HARI):
        return None
    haid = [(a, b) for i, (a, b, _) in enumerate(blok) if i > 0 and _haid_sah(blok, i, s.start)]
    return akhir, haid
