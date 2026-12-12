"""Menyusun catatan darah menjadi siklus."""
from dataclasses import replace
from datetime import datetime, timedelta

from .constants import MIN_SUCI_HARI
from .types import Episode, Siklus

KELAHIRAN = ("melahirkan", "keguguran")


def susun_siklus(episodes: list[Episode], now: datetime) -> list[Siklus]:
    """Siklus baru bila suci >= 15 hari; kelahiran selalu berdiri sendiri."""
    grup: list[list[Episode]] = []
    for ep in _rapikan(episodes):
        lama = grup[-1] if grup else None
        if (
            lama is None
            or ep.event_type in KELAHIRAN
            or lama[0].event_type in KELAHIRAN
            or ep.start - max(_akhir(e, now) for e in lama) >= timedelta(days=MIN_SUCI_HARI)
        ):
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
    """Total jam darah keluar; catatan terbuka dihitung sampai akhir siklus."""
    return sum(((e.end or s.end) - e.start).total_seconds() for e in s.episodes) / 3600


def _akhir(ep: Episode, now: datetime) -> datetime:
    return ep.end or max(now, ep.start)


def _rapikan(episodes: list[Episode]) -> list[Episode]:
    """Urutkan dan hilangkan tumpang tindih. Catatan kelahiran tidak diubah.

    Catatan terbuka ditutup di awal catatan berikutnya. Tumpang tindih warna sama
    digabung; warna berbeda memotong catatan yang lebih awal.
    """
    hasil: list[Episode] = []
    for ep in sorted(episodes, key=lambda e: e.start):
        asli = lama = hasil[-1] if hasil else None
        if lama and lama.event_type not in KELAHIRAN:
            if lama.end is None:
                hasil[-1] = lama = replace(lama, end=ep.start)
            if ep.start < lama.end:
                if ep.color == lama.color and ep.event_type not in KELAHIRAN:
                    akhir = None if ep.end is None else max(lama.end, ep.end)
                    hasil[-1] = replace(lama, end=akhir)
                    continue
                hasil[-1] = replace(lama, end=ep.start)
            if hasil[-1] is not asli and hasil[-1].end <= hasil[-1].start:
                hasil.pop()  # dipotong sampai habis
        hasil.append(ep)
    return hasil
