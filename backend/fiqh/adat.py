"""Adat (kebiasaan) haid dan suci, serta haid tiap daur selama darah terus keluar.

Mughni al-Muhtaj 1/287-288: mu'tadah dikembalikan ke haid dan sucinya "qadran wa
waqtan", dan adat tetap dengan sekali haid. Muhadzdzab 1/81: adat terbentuk oleh darah
yang berhenti atau oleh tamyiz.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta

from .constants import MAX_HAID_HARI, MIN_HAID_JAM, MIN_SUCI_HARI
from .types import Profil

HARI = timedelta(days=1)
DAUR_CADANGAN_HARI = 30


@dataclass(frozen=True)
class Adat:
    haid_hari: float
    suci_hari: float
    # Awal haid terakhir, hanya bila suci_hari diketahui dari dua haid (bukan cadangan).
    mulai: datetime | None


MUBTADAAH = Adat(1, DAUR_CADANGAN_HARI - 1, None)  # Mughni 1/286: sehari semalam, suci 29


def _cadangan(haid_hari: float) -> Adat:
    return Adat(haid_hari, DAUR_CADANGAN_HARI - haid_hari, None)


def adat_terakhir(profil: Profil, sebelum: datetime | None = None) -> Adat:
    """Haid terakhir di `profil.riwayat` (log dan isian manual), lalu `adat_haid_hari`.

    `suci_hari` = jarak dua haid terakhir bila minimal 15 hari. Dengan satu haid saja:
    jarak teramati dari haid itu sampai `sebelum` (awal darah) bila minimal 15 hari
    (Mughni 1/287; Majmu' 2/426), selain itu 30 - haid. Riwayat yang kurang 24 jam, lewat
    15 hari, atau belum berakhir pada `sebelum` diabaikan. Riwayat yang tumpang tindih
    dianggap satu haid; yang ditambahkan belakangan (haid dari log) yang dipakai.

    Lama haid hanya dari `riwayat` (haid yang terlihat). Jarak suci dan waktu adat dari
    `riwayat` bersama `haid_radd`: haid pengembalian juga hari haid (Mughni 1/287-289).
    """
    def sah(daftar) -> list[tuple[datetime, datetime]]:
        hasil: list[tuple[datetime, datetime]] = []
        for a, b in daftar:
            if timedelta(hours=MIN_HAID_JAM) <= b - a <= timedelta(days=MAX_HAID_HARI) and (
                sebelum is None or b <= sebelum
            ):
                hasil = [(x, y) for x, y in hasil if y <= a or b <= x] + [(a, b)]
        return sorted(hasil)

    terlihat = sah(profil.riwayat)
    haid_hari = (terlihat[-1][1] - terlihat[-1][0]) / HARI if terlihat else profil.adat_haid_hari
    semua = sah(profil.riwayat + profil.haid_radd)
    if not semua:
        return _cadangan(haid_hari)
    mulai, akhir = semua[-1]
    min_suci = timedelta(days=MIN_SUCI_HARI)
    if len(semua) >= 2 and mulai - semua[-2][1] >= min_suci:
        return Adat(haid_hari, (mulai - semua[-2][1]) / HARI, mulai)
    if len(semua) == 1 and sebelum is not None and sebelum - akhir >= min_suci:
        return Adat(haid_hari, (sebelum - akhir) / HARI, mulai)
    return _cadangan(haid_hari)


def haid_tiap_daur(
    adat: Adat, mulai: datetime, akhir: datetime, berhenti: bool = False
) -> list[tuple[datetime, datetime]]:
    """Rentang haid di dalam darah [mulai, akhir) menurut adat, berulang tiap daur.

    Darah yang datang sebelum waktu adat berikutnya: haid pada waktu adat (Majmu' 2/427).
    Selain itu haid dari awal darah. Rentang yang terpotong akhir darah dan kurang dari
    24 jam bukan haid. Bila darah sudah `berhenti` di daur sesudah yang pertama sebelum
    lewat 15 hari dari awal daur itu, seluruh darah daur itu haid (Mughni 1/289).
    """
    lama = adat.haid_hari * HARI
    daur = lama + adat.suci_hari * HARI
    t = mulai
    if adat.mulai is not None and adat.mulai + daur > mulai:
        t = adat.mulai + daur
    hasil = []
    daur_ke = 0  # urutan daur dalam darah ini
    while t < akhir:
        b = min(t + lama, akhir)
        if berhenti and daur_ke > 0 and akhir - t <= timedelta(days=MAX_HAID_HARI):
            b = akhir
        daur_ke += 1
        if b - t >= timedelta(hours=MIN_HAID_JAM):
            hasil.append((t, b))
        t += daur
    return hasil
