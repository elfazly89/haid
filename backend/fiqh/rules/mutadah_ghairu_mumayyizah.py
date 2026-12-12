"""Pernah haid, darah lewat 15 hari, tanpa tamyiz: kembali ke adat tiap daur."""
from ..adat import adat_terakhir
from ..ihtiyath import lupa_adat
from ..tamyiz import cari_tamyiz
from ..types import Profil, Segmen, Siklus
from . import MENUNGGU_USTADZAH, lewat_15_hari, menurut_adat, mughni

ID = "mutadah_ghairu_mumayyizah"


class MutadahGhairuMumayyizah:
    id = ID
    rujukan = (mughni("1/287", 203), mughni("1/288", 204), mughni("1/289", 205))
    penjelasan = (
        "Perempuan yang sudah punya kebiasaan haid, darahnya lewat 15 hari dan tidak bisa "
        "dibedakan kuat-lemahnya (atau syarat tamyiznya tidak terpenuhi): dikembalikan ke kebiasaannya, lama dan waktunya. "
        "Kebiasaan diambil dari haid terakhirnya (cukup sekali); sucinya dari jarak dua haid terakhir, "
        "bila tidak diketahui 30 hari dikurangi lama haid. Haid dihitung dari awal darah, atau dari waktu "
        "kebiasaannya bila darah datang lebih awal, lalu berulang setiap daur selama darah terus keluar; "
        "selebihnya istihadhah."
        " Bila di daur berikutnya darah berhenti sebelum lewat 15 hari dari awal daur itu, seluruh darah daur itu haid." + MENUNGGU_USTADZAH
    )

    def berlaku(self, s: Siklus, p: Profil) -> bool:
        return not lupa_adat(s, p) and lewat_15_hari(s) and p.pernah_haid and cari_tamyiz(s) is None

    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]:
        return menurut_adat(s, adat_terakhir(p, s.start), "mutadah", ID)


ATURAN = MutadahGhairuMumayyizah()
