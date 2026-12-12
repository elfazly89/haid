"""Siklus haid yang mulai sebelum usia minimal haid: seluruhnya darah penyakit."""
from ..types import Profil, Segmen, Siklus, Status
from . import MENUNGGU_USTADZAH, akhir_darah, belum_usia, mughni, segmen

ID = "usia_haid"


class UsiaHaid:
    id = ID
    rujukan = (mughni("1/278", 194),)
    penjelasan = (
        "Usia paling muda untuk haid adalah 9 tahun Hijriyah, kurang tidak sampai 16 hari. Darah "
        "yang mulai keluar sebelum itu bukan haid melainkan istihadhah (darah penyakit), tidak "
        "dihitung sebagai haid dan tidak membentuk kebiasaan." + MENUNGGU_USTADZAH
    )

    def berlaku(self, s: Siklus, p: Profil) -> bool:
        return belum_usia(s, p)

    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]:
        return [segmen(s.start, akhir_darah(s), Status.ISTIHADHAH, "belum_usia", ID, s)]


ATURAN = UsiaHaid()
