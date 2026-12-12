"""Pernah haid, darah lewat 15 hari, tanpa tamyiz: kembali ke kebiasaan."""
from ..tamyiz import cari_tamyiz
from ..types import Profil, Segmen, Siklus
from . import MENUNGGU_USTADZAH, kembali_ke_hari, lewat_15_hari, mughni

ID = "mutadah_ghairu_mumayyizah"


class MutadahGhairuMumayyizah:
    id = ID
    rujukan = (mughni("1/287", 203),)
    penjelasan = (
        "Perempuan yang sudah punya kebiasaan haid, darahnya lewat 15 hari dan tidak bisa "
        "dibedakan kuat-lemahnya (atau syarat tamyiznya tidak terpenuhi): haidnya sepanjang kebiasaannya dari awal darah, sisanya "
        "istihadhah." + MENUNGGU_USTADZAH
    )

    def berlaku(self, s: Siklus, p: Profil) -> bool:
        return lewat_15_hari(s) and p.pernah_haid and cari_tamyiz(s) is None

    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]:
        return kembali_ke_hari(s, p.adat_haid_hari, "mutadah", ID)


ATURAN = MutadahGhairuMumayyizah()
