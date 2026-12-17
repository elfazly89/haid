"""Menyusun catatan darah menjadi siklus."""
from bisect import insort_left
from dataclasses import replace
from datetime import datetime, timedelta

from .constants import MAX_HAID_HARI, MAX_NIFAS_HARI, MIN_SUCI_HARI, PERINGKAT_WARNA
from .types import Episode, Siklus

KELAHIRAN = ("melahirkan", "keguguran")


def susun_siklus(episodes: list[Episode], now: datetime, batas: datetime | None = None) -> list[Siklus]:
    """Siklus baru bila suci >= 15 hari; kelahiran selalu membuka siklus nifas baru.

    Juga siklus baru bila darah sebelumnya berhenti dalam 15 hari sejak awalnya dan darah
    berikutnya baru datang sesudah 15 hari itu: keduanya tidak mungkin satu haid. Suci
    yang kurang dari 15 hari di antaranya disempurnakan engine (rules/sisa_suci.py).

    Catatan haid sesudah kelahiran masuk siklus nifasnya bila mulai dalam 60 hari sejak
    kelahiran dan jedanya dari darah sebelumnya kurang dari 15 hari (Raudhah 1/178), atau
    bila bersambung dengan darah sebelumnya (darah yang sama lewat 60 hari).

    `batas` (usia minimal haid): darah haid dibelah di sana sebelum dikelompokkan, sehingga
    siklus sesudahnya dihitung dari darah pertamanya sendiri. Siklus nifas tidak dibelah.
    """
    grup: list[list[Episode]] = []
    batas_haid = timedelta(days=MAX_HAID_HARI)
    antrean = _rapikan(episodes)
    while antrean:
        ep = antrean.pop(0)
        lama = grup[-1] if grup else None
        akhir_lama = max(e.end or e.start for e in lama) if lama else None
        if lama is not None and lama[0].event_type in KELAHIRAN:
            baru = not (
                ep.event_type not in KELAHIRAN
                and (
                    ep.start <= akhir_lama
                    or (
                        ep.start - lama[0].start < timedelta(days=MAX_NIFAS_HARI)
                        and ep.start - akhir_lama < timedelta(days=MIN_SUCI_HARI)
                    )
                )
            )
        else:
            baru = (
                lama is None
                or ep.event_type in KELAHIRAN
                or (batas is not None and lama[0].start < batas <= ep.start)
                or ep.start - akhir_lama >= timedelta(days=MIN_SUCI_HARI)
                or (
                    akhir_lama - lama[0].start <= batas_haid
                    and ep.start - lama[0].start >= batas_haid
                    and ep.start > akhir_lama  # darah bersambung tetap satu siklus
                )
            )
        masuk_nifas = not baru and lama[0].event_type in KELAHIRAN
        if (batas is not None and not masuk_nifas and ep.event_type not in KELAHIRAN
                and ep.start < batas < _akhir(ep, now)):
            insort_left(antrean, replace(ep, start=batas), key=lambda e: e.start)
            ep = replace(ep, end=batas)
        if baru:
            grup.append([ep])
        else:
            lama.append(ep)
    return [
        Siklus(
            episodes=tuple(g),
            start=g[0].start,
            end=max(_akhir(e, now) for e in g),
            masih_keluar=any(e.end is None for e in g),
            jenis="nifas" if g[0].event_type in KELAHIRAN else "haid",
        )
        for g in grup
    ]


def jam_keluar(s: Siklus) -> float:
    """Total jam darah keluar; catatan terbuka dihitung sampai akhir siklus.

    Catatan yang berakhir sebelum mulainya dihitung nol, bukan negatif.
    """
    return sum(max(0.0, ((e.end or s.end) - e.start).total_seconds()) for e in s.episodes) / 3600


def _akhir(ep: Episode, now: datetime) -> datetime:
    return ep.end or max(now, ep.start)


def _urutan(ep: Episode) -> tuple:
    """Kunci urut yang tidak bergantung pada urutan masukan.

    Awal sama: tertutup terpanjang dulu, terbuka terakhir. Rentang sama: yang belakangan
    menang, yaitu kelahiran lalu warna terkuat.
    """
    return (
        ep.start,
        ep.end is None,
        timedelta(0) if ep.end is None else ep.start - ep.end,
        ep.event_type in KELAHIRAN,
        PERINGKAT_WARNA.get(ep.color, 0),
        ep.event_type,
        ep.id,
    )


def _rapikan(episodes: list[Episode]) -> list[Episode]:
    """Urutkan dan hilangkan tumpang tindih. Catatan kelahiran tidak diubah.

    Catatan terbuka ditutup di awal catatan berikutnya bila jaraknya < 15 hari dari
    awal catatan terbuka itu; selebihnya tetap terbuka. Tumpang tindih warna sama
    digabung. Warna berbeda: catatan lebih awal dipotong di awal catatan berikutnya,
    atau dibelah bila catatan berikutnya berada di dalamnya.
    """
    antrean = sorted(episodes, key=_urutan)
    hasil: list[Episode] = []
    terbuka_sejak = None  # awal catatan terbuka terakhir, juga setelah digabung
    tertutup_sampai = None  # akhir pasti yang sudah digabung ke catatan terbuka
    while antrean:
        ep = antrean.pop(0)
        asli = lama = hasil[-1] if hasil else None
        if lama and lama.event_type not in KELAHIRAN:
            if lama.end is None and ep.start - terbuka_sejak < timedelta(days=MIN_SUCI_HARI):
                akhir = max(ep.start, tertutup_sampai or ep.start)
                hasil[-1] = lama = replace(lama, end=akhir)
            if lama.end is not None and ep.start < lama.end:
                if ep.event_type not in KELAHIRAN and ep.color == lama.color:
                    akhir = None if ep.end is None else max(lama.end, ep.end)
                    hasil[-1] = replace(lama, end=akhir)
                    if ep.end is None:
                        terbuka_sejak, tertutup_sampai = ep.start, lama.end
                    continue
                if ep.end is not None and ep.end < lama.end:
                    # sisa catatan lama diproses lagi setelah catatan di dalamnya; sesudah
                    # kelahiran, sisa itu darah sesudah melahirkan (masuk siklus nifas)
                    insort_left(antrean, replace(lama, start=ep.end), key=lambda e: e.start)
                hasil[-1] = replace(lama, end=ep.start)
            if hasil[-1] is not asli and hasil[-1].end is not None and hasil[-1].end <= hasil[-1].start:
                hasil.pop()  # dipotong sampai habis
        if ep.end is None:
            terbuka_sejak = ep.start
        tertutup_sampai = None
        hasil.append(ep)
    return hasil
