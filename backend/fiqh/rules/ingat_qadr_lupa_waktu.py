"""Pernah haid, darah lewat 15 hari, tanpa tamyiz, ingat lama haid tetapi lupa waktunya."""
from .. import ihtiyath
from ..tamyiz import cari_tamyiz
from ..types import Profil, Segmen, Siklus
from . import MENUNGGU_USTADZAH, lewat_15_hari, mughni

ID = "ingat_qadr_lupa_waktu"


class IngatQadrLupaWaktu:
    id = ID
    rujukan = (mughni("1/292", 208), mughni("1/293", 209))
    penjelasan = (
        "Perempuan yang darahnya lewat 15 hari dan tidak bisa dibedakan kuat-lemahnya, yang ingat "
        "lama haidnya serta panjang dan awal daurnya, tetapi lupa di hari ke berapa haidnya mulai: "
        "yang yakin haid dihukumi haid dan yang yakin suci dihukumi suci (darahnya istihadhah). "
        "Hari yang mungkin haid dan mungkin suci adalah hari ragu: seperti haid dalam jima', menyentuh "
        "mushaf, dan membaca Al-Qur'an di luar shalat; seperti suci dalam shalat dan puasa. Pada hari "
        "ragu yang haidnya mungkin sudah berhenti, ia mandi untuk setiap shalat fardhu; selain itu "
        "cukup wudhu. Pada hari pertama yang yakin suci sesudahnya, ia mandi sekali. Di waktu bersih di sela darah ia tidak mandi, kecuali sekali saat bersih dimulai. Haid tidak dihitung sebelum darah keluar: bila darah datang sesudah waktu haid yang mungkin dimulai, haid dihitung dari awal darah. Bila karena itu suci sebelum haid daur berikutnya kurang dari 15 hari, haid ini dipendekkan (tidak kurang dari lama yang mungkin); bila tidak bisa, hari haid daur berikutnya dianggap ragu (usulan, menunggu persetujuan). "
        "Contoh: haid lima hari di sepuluh hari pertama bulan dan hari pertama yakin suci: hari ke-6 "
        "haid yakin, hari ke-2 sampai ke-5 ragu (wudhu), hari ke-7 sampai ke-10 ragu (mandi), "
        "selebihnya suci." + MENUNGGU_USTADZAH
    )

    def berlaku(self, s: Siklus, p: Profil) -> bool:
        return (p.ingatan == "ingat_qadr" and not ihtiyath.kurang(p) and ihtiyath.lupa_adat(s, p)
                and lewat_15_hari(s) and p.pernah_haid and cari_tamyiz(s) is None)

    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]:
        return ihtiyath.menurut_ihtiyath(s, p, ihtiyath.kandidat_qadr(p), ID, ihtiyath.geser_qadr)


ATURAN = IngatQadrLupaWaktu()
