"""Daftar aturan, ditulis tersurat. Tepat satu aturan harus berlaku untuk setiap siklus."""
from typing import Protocol

from .rules import (
    haid_biasa,
    mubtadaah_ghairu_mumayyizah,
    mubtadaah_mumayyizah,
    mutadah_ghairu_mumayyizah,
    mutadah_mumayyizah,
    nifas,
    nifas_lewat_60,
    usia_haid,
)
from .types import Profil, Rujukan, Segmen, Siklus


class Aturan(Protocol):
    id: str
    rujukan: tuple[Rujukan, ...]
    penjelasan: str

    def berlaku(self, s: Siklus, p: Profil) -> bool: ...

    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]: ...


ATURAN: tuple[Aturan, ...] = (
    usia_haid.ATURAN,
    haid_biasa.ATURAN,
    nifas.ATURAN,
    nifas_lewat_60.ATURAN,
    mubtadaah_mumayyizah.ATURAN,
    mubtadaah_ghairu_mumayyizah.ATURAN,
    mutadah_mumayyizah.ATURAN,
    mutadah_ghairu_mumayyizah.ATURAN,
)


def pilih(s: Siklus, p: Profil) -> Aturan:
    cocok = [a for a in ATURAN if a.berlaku(s, p)]
    if len(cocok) != 1:
        raise LookupError(f"{len(cocok)} aturan berlaku untuk siklus {s.start.isoformat()}: {[a.id for a in cocok]}")
    return cocok[0]
