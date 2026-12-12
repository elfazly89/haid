"""Pernah haid, darah lewat 15 hari, ada tamyiz: tamyiz didahulukan atas kebiasaan."""
from ..adat import adat_terakhir
from ..tamyiz import cari_tamyiz
from ..types import Profil, Segmen, Siklus
from . import MENUNGGU_USTADZAH, belum_usia, lewat_15_hari, menurut_tamyiz, mughni

ID = "mutadah_mumayyizah"


class MutadahMumayyizah:
    id = ID
    rujukan = (mughni("1/288", 204), mughni("1/289", 205))
    penjelasan = (
        "Perempuan yang sudah punya kebiasaan haid dan darahnya lewat 15 hari, tetapi bisa membedakan darah kuat dan lemah: yang dipakai tamyiz, bukan kebiasaan. "
        "Darah kuat adalah warna terkuat yang keluar dalam siklus itu (hitam, lalu merah tua, "
        "coklat, kuning, flek); warna di bawahnya darah lemah. Tamyiz sah bila darah kuat "
        "minimal 24 jam dan maksimal 15 hari, dan bila darah lemah disusul darah kuat lagi, "
        "darah lemah di antaranya minimal 15 hari berturut-turut. Bila sah, darah kuat haid "
        "dan darah lemah istihadhah; bila tidak, ia dianggap tidak bisa membedakan. Darah kuat "
        "susulan yang tidak memenuhi syarat tidak membatalkan haid sebelumnya: ia istihadhah. "
        "Bila darah lemah mendahului darah kuat dan haid menurut kebiasaannya di awal darah lemah "
        "berakhir minimal 15 hari sebelum darah kuat, haid kebiasaan itu juga haid."
        + MENUNGGU_USTADZAH
    )

    def berlaku(self, s: Siklus, p: Profil) -> bool:
        return lewat_15_hari(s) and not belum_usia(s, p) and p.pernah_haid and cari_tamyiz(s) is not None

    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]:
        return menurut_tamyiz(s, cari_tamyiz(s), ID, adat_terakhir(p, s.start), "mutadah")


ATURAN = MutadahMumayyizah()
