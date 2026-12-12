"""Belum pernah haid, darah lewat 15 hari, ada tamyiz: darah kuat haid."""
from ..tamyiz import cari_tamyiz
from ..types import Profil, Segmen, Siklus
from . import MENUNGGU_USTADZAH, lewat_15_hari, menurut_tamyiz, mughni

ID = "mubtadaah_mumayyizah"


class MubtadaahMumayyizah:
    id = ID
    rujukan = (mughni("1/285", 201),)
    penjelasan = (
        "Perempuan yang baru pertama haid dan darahnya lewat 15 hari, tetapi bisa membedakan "
        "darah kuat dan lemah: darah kuat (24 jam s.d. 15 hari) haid, darah lemah istihadhah."
        + MENUNGGU_USTADZAH
    )

    def berlaku(self, s: Siklus, p: Profil) -> bool:
        return lewat_15_hari(s) and not p.pernah_haid and cari_tamyiz(s) is not None

    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]:
        return menurut_tamyiz(s, cari_tamyiz(s), ID)


ATURAN = MubtadaahMumayyizah()
