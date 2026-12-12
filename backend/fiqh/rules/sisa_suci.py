"""Darah yang datang sebelum suci 15 hari sempurna sejak haid sebelumnya.

Bukan aturan registry: engine memotong awal siklus dengan ini, lalu sisanya dinilai
aturan registry seperti siklus biasa.
"""
from dataclasses import replace
from datetime import datetime

from ..types import Bersuci, Rujukan, Segmen, Siklus, Status
from . import MENUNGGU_USTADZAH, akhir_darah

ID = "sisa_suci"


class SisaSuci:
    id = ID
    rujukan = (
        Rujukan("al-Majmu' Syarh al-Muhadzdzab", "2/426", "https://shamela.ws/book/2186/954"),
        Rujukan("Mukhtashar Tuhfah al-Muhtaj", "1/138", "https://shamela.ws/book/20/127"),
    )
    penjelasan = (
        "Suci di antara dua haid paling sedikit 15 hari. Darah yang datang sebelum 15 hari itu "
        "sempurna sejak haid sebelumnya berhenti adalah istihadhah sampai suci 15 hari genap; "
        "darah sesudahnya dinilai sebagai darah baru." + MENUNGGU_USTADZAH
    )

    def potong(self, s: Siklus, suci_sampai: datetime) -> tuple[list[Segmen], Siklus | None]:
        """Istihadhah [awal siklus, suci_sampai); sisanya siklus baru, atau None bila habis."""
        akhir = akhir_darah(s)
        seg = [Segmen(s.start, min(suci_sampai, akhir), Status.ISTIHADHAH, "sisa_suci", ID,
                      Bersuci.WUDHU, s.episodes[0].id)]
        sisa = tuple(
            replace(e, start=max(e.start, suci_sampai))
            for e in s.episodes
            if e.end is None or e.end > suci_sampai
        )
        if not sisa or akhir <= suci_sampai:
            return seg, None
        return seg, replace(s, episodes=sisa, start=suci_sampai)


ATURAN = SisaSuci()
