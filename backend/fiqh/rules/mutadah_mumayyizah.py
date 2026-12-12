"""Pernah haid, darah lewat 15 hari, ada tamyiz: tamyiz didahulukan atas kebiasaan."""
from ..tamyiz import cari_tamyiz
from ..types import Profil, Segmen, Siklus
from . import MENUNGGU_USTADZAH, lewat_15_hari, menurut_tamyiz, mughni

ID = "mutadah_mumayyizah"


class MutadahMumayyizah:
    id = ID
    rujukan = (mughni("1/288", 204),)
    penjelasan = (
        "Perempuan yang sudah punya kebiasaan haid dan darahnya lewat 15 hari, tetapi bisa "
        "membedakan darah kuat dan lemah: yang dipakai tamyiz, bukan kebiasaan. Darah kuat "
        "haid, darah lemah istihadhah." + MENUNGGU_USTADZAH
    )

    def berlaku(self, s: Siklus, p: Profil) -> bool:
        return lewat_15_hari(s) and p.pernah_haid and cari_tamyiz(s) is not None

    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]:
        return menurut_tamyiz(s, cari_tamyiz(s), ID)


ATURAN = MutadahMumayyizah()
