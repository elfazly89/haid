"""Belum pernah haid, darah lewat 15 hari, ada tamyiz: darah kuat haid."""
from ..tamyiz import cari_tamyiz
from ..types import Profil, Segmen, Siklus
from . import MENUNGGU_USTADZAH, lewat_15_hari, menurut_tamyiz, mughni

ID = "mubtadaah_mumayyizah"


class MubtadaahMumayyizah:
    id = ID
    rujukan = (mughni("1/285", 201),)
    penjelasan = (
        "Perempuan yang baru pertama haid dan darahnya lewat 15 hari, tetapi bisa membedakan darah kuat dan lemah. "
        "Darah kuat adalah warna terkuat yang keluar dalam siklus itu (hitam, lalu merah tua, "
        "coklat, kuning, flek); warna di bawahnya darah lemah. Tamyiz sah bila darah kuat "
        "minimal 24 jam dan maksimal 15 hari, dan bila darah lemah disusul darah kuat lagi, "
        "darah lemah di antaranya minimal 15 hari berturut-turut. Bila sah, darah kuat haid "
        "dan darah lemah istihadhah; bila tidak, ia dianggap tidak bisa membedakan. Darah kuat "
        "susulan yang tidak memenuhi syarat tidak membatalkan haid sebelumnya: ia istihadhah."
        + MENUNGGU_USTADZAH
    )

    def berlaku(self, s: Siklus, p: Profil) -> bool:
        return lewat_15_hari(s) and not p.pernah_haid and cari_tamyiz(s) is not None

    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]:
        return menurut_tamyiz(s, cari_tamyiz(s), ID)


ATURAN = MubtadaahMumayyizah()
