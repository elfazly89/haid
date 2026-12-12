"""Darah setelah melahirkan atau keguguran yang tidak lewat 60 hari: seluruhnya nifas."""
from ..types import Profil, Rujukan, Segmen, Siklus, Status
from . import MENUNGGU_USTADZAH, akhir_darah, lewat_60_hari, segmen

ID = "nifas"
RAUDHAH_1_177 = Rujukan("Raudhah ath-Thalibin", "1/177", "https://shamela.ws/book/499/175")
RAUDHAH_1_178 = Rujukan("Raudhah ath-Thalibin", "1/178", "https://shamela.ws/book/499/176")
MAJMU_2_386 = Rujukan("al-Majmu' Syarh al-Muhadzdzab", "2/386", "https://shamela.ws/book/2186/914")


class Nifas:
    id = ID
    rujukan = (RAUDHAH_1_178, MAJMU_2_386)
    penjelasan = (
        "Darah yang keluar setelah melahirkan atau keguguran adalah nifas, paling lama 60 hari "
        "sejak melahirkan. Bila darah berhenti lalu keluar lagi sebelum suci 15 hari, dan darah "
        "itu mulai dalam 60 hari, darah itu dan hari bersih di antaranya tetap nifas. Bila darah "
        "keluar lagi setelah suci 15 hari atau lebih, atau mulai setelah 60 hari, darah itu "
        "dinilai sebagai haid." + MENUNGGU_USTADZAH
    )

    def berlaku(self, s: Siklus, p: Profil) -> bool:
        return s.jenis == "nifas" and not lewat_60_hari(s)

    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]:
        return [segmen(s.start, akhir_darah(s), Status.NIFAS, s.episodes[0].event_type, ID, s)]


ATURAN = Nifas()
