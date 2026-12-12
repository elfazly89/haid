"""Darah setelah melahirkan atau keguguran: nifas sampai 60 hari.

Sementara: darah lewat 60 hari seluruhnya istihadhah. Menurut Raudhah 1/177 darah itu
dipilah dengan tamyiz atau adat seperti haid; Task 9 yang menerapkannya.
"""
from datetime import timedelta

from ..constants import MAX_NIFAS_HARI
from ..types import Profil, Rujukan, Segmen, Siklus, Status
from . import MENUNGGU_USTADZAH, segmen

ID = "nifas"


class Nifas:
    id = ID
    rujukan = (Rujukan("Raudhah ath-Thalibin", "1/177", "https://shamela.ws/book/499/175"),)
    penjelasan = (
        "Darah yang keluar setelah melahirkan atau keguguran adalah nifas, paling lama 60 hari. "
        "Untuk sementara, darah lewat 60 hari dihitung istihadhah; aplikasi belum membedakannya "
        "dengan tamyiz atau kebiasaan nifas." + MENUNGGU_USTADZAH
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
