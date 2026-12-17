"""Pernah haid, darah lewat 15 hari, tanpa tamyiz, ingat awal haid tetapi lupa lamanya."""
from .. import ihtiyath
from ..tamyiz import cari_tamyiz
from ..types import Profil, Segmen, Siklus
from . import MENUNGGU_USTADZAH, lewat_15_hari, mughni

ID = "ingat_waktu_lupa_qadr"


class IngatWaktuLupaQadr:
    id = ID
    rujukan = (mughni("1/292", 208), mughni("1/293", 209))
    penjelasan = (
        "Perempuan yang darahnya lewat 15 hari dan tidak bisa dibedakan kuat-lemahnya, yang ingat "
        "hari mulai haidnya serta panjang dan awal daurnya, tetapi lupa lamanya: sehari semalam dari "
        "awal itu haid yakin, karena itu paling sedikit haid; sesudah 15 hari darinya suci yakin "
        "(darahnya istihadhah), karena itu paling lama haid. Di antaranya hari ragu: mungkin haid, "
        "suci, atau berhenti, sehingga ia seperti haid dalam jima', menyentuh mushaf, dan membaca "
        "Al-Qur'an di luar shalat, seperti suci dalam shalat dan puasa, dan mandi untuk setiap "
        "shalat fardhu. Pada hari pertama yang yakin suci sesudahnya, ia mandi sekali. Di waktu bersih di sela darah ia tidak mandi, kecuali sekali saat bersih dimulai. Haid tidak dihitung sebelum darah keluar: bila darah datang sesudah waktu haid yang mungkin dimulai, haid dihitung dari awal darah. Bila karena itu suci sebelum haid daur berikutnya kurang dari 15 hari, haid ini dipendekkan (tidak kurang dari lama yang mungkin); bila tidak bisa, hari haid daur berikutnya dianggap ragu (usulan, menunggu persetujuan). Bila daurnya "
        "kurang dari 30 hari, haid paling lama dikurangi agar suci tetap 15 hari." + MENUNGGU_USTADZAH
    )

    def berlaku(self, s: Siklus, p: Profil) -> bool:
        return (p.ingatan == "ingat_waktu" and not ihtiyath.kurang(p) and ihtiyath.lupa_adat(s, p)
                and lewat_15_hari(s) and p.pernah_haid and cari_tamyiz(s) is None)

    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]:
        return ihtiyath.menurut_ihtiyath(s, p, ihtiyath.kandidat_waktu(p), ID, ihtiyath.geser_waktu)


ATURAN = IngatWaktuLupaQadr()
