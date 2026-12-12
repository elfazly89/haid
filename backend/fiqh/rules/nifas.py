"""Darah setelah melahirkan atau keguguran: nifas sampai 60 hari."""
from datetime import timedelta

from ..constants import MAX_NIFAS_HARI
from ..types import Profil, Rujukan, Segmen, Siklus, Status
from . import MENUNGGU_USTADZAH, segmen

ID = "nifas"


class Nifas:
    id = ID
    # Belum dibaca ulang; halaman ini yang ditunjuk rencana Task 9.
    rujukan = (Rujukan("Raudhah ath-Thalibin", "1/178", "https://shamela.ws/book/499/176"),)
    penjelasan = (
        "Darah yang keluar setelah melahirkan atau keguguran adalah nifas, paling lama 60 hari. "
        "Lewat 60 hari dihukumi istihadhah." + MENUNGGU_USTADZAH
    )

    def berlaku(self, s: Siklus, p: Profil) -> bool:
        return s.jenis == "nifas"

    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]:
        lahir = s.episodes[0]
        batas = s.start + timedelta(days=MAX_NIFAS_HARI)
        hasil = [segmen(s.start, min(s.end, batas), Status.NIFAS, lahir.event_type, ID, s)]
        if s.end > batas:
            hasil.append(segmen(batas, s.end, Status.ISTIHADHAH, "nifas_lewat", ID, s))
        return hasil


ATURAN = Nifas()
