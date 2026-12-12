"""Belum pernah haid, darah lewat 15 hari, tanpa tamyiz: haid sehari semalam tiap 30 hari."""
from ..adat import MUBTADAAH
from ..tamyiz import cari_tamyiz
from ..types import Profil, Segmen, Siklus
from . import MENUNGGU_USTADZAH, belum_usia, lewat_15_hari, menurut_adat, mughni

ID = "mubtadaah_ghairu_mumayyizah"


class MubtadaahGhairuMumayyizah:
    id = ID
    rujukan = (mughni("1/286", 202), mughni("1/289", 205))
    penjelasan = (
        "Perempuan yang baru pertama haid, darahnya lewat 15 hari dan tidak bisa dibedakan "
        "kuat-lemahnya (atau syarat tamyiznya tidak terpenuhi): haidnya sehari semalam dari awal darah, sisanya istihadhah. "
        "Sucinya 29 hari, sehingga bila darah terus keluar, sehari semalam di awal setiap 30 hari haid."
        " Bila di daur berikutnya darah berhenti sebelum lewat 15 hari dari awal daur itu, seluruh darah daur itu haid."
        + MENUNGGU_USTADZAH
    )

    def berlaku(self, s: Siklus, p: Profil) -> bool:
        return lewat_15_hari(s) and not belum_usia(s, p) and not p.pernah_haid and cari_tamyiz(s) is None

    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]:
        return menurut_adat(s, MUBTADAAH, "mubtadaah", ID)


ATURAN = MubtadaahGhairuMumayyizah()
