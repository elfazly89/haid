"""Darah berhenti dalam 15 hari: seluruhnya haid bila mencapai 24 jam."""
from ..constants import MIN_HAID_JAM
from ..timeline import jam_keluar
from ..types import Profil, Segmen, Siklus, Status
from . import MENUNGGU_USTADZAH, akhir_darah, belum_usia, lewat_15_hari, mughni, segmen

ID = "haid_biasa"


class HaidBiasa:
    id = ID
    rujukan = (mughni("1/289", 205),)
    penjelasan = (
        "Darah yang berhenti dalam 15 hari dan mencapai 24 jam seluruhnya haid, termasuk "
        "jeda bersih di antaranya. Kurang dari 24 jam bukan haid." + MENUNGGU_USTADZAH
    )

    def berlaku(self, s: Siklus, p: Profil) -> bool:
        return s.jenis == "haid" and not lewat_15_hari(s) and not belum_usia(s, p)

    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]:
        if s.masih_keluar:
            return [segmen(s.start, s.end, Status.HAID, "haid_aktif", ID, s)]
        if jam_keluar(s) < MIN_HAID_JAM:
            return [segmen(s.start, akhir_darah(s), Status.ISTIHADHAH, "kurang_24jam", ID, s)]
        return [segmen(s.start, akhir_darah(s), Status.HAID, "haid_selesai", ID, s)]


ATURAN = HaidBiasa()
