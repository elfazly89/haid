"""Darah setelah melahirkan atau keguguran yang tidak lewat 60 hari: seluruhnya nifas."""
from ..types import Profil, Rujukan, Segmen, Siklus, Status
from . import MENUNGGU_USTADZAH, akhir_darah, awal_darah, lewat_60_hari, segmen

ID = "nifas"
RAUDHAH_1_177 = Rujukan("Raudhah ath-Thalibin", "1/177", "https://shamela.ws/book/499/175")
RAUDHAH_1_178 = Rujukan("Raudhah ath-Thalibin", "1/178", "https://shamela.ws/book/499/176")
RAUDHAH_1_179 = Rujukan("Raudhah ath-Thalibin", "1/179", "https://shamela.ws/book/499/177")
MAJMU_2_529 = Rujukan("al-Majmu' Syarh al-Muhadzdzab", "2/529", "https://shamela.ws/book/2186/1057")
MAJMU_2_386 =Rujukan("al-Majmu' Syarh al-Muhadzdzab", "2/386", "https://shamela.ws/book/2186/914")


class Nifas:
    id = ID
    rujukan = (RAUDHAH_1_178, MAJMU_2_386, MAJMU_2_529)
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
        # Nifas dimulai saat darah terlihat (Majmu' 2/529); batas 60 hari dari kelahiran.
        return [segmen(awal_darah(s), akhir_darah(s), Status.NIFAS, s.episodes[0].event_type, ID, s)]


ATURAN = Nifas()
