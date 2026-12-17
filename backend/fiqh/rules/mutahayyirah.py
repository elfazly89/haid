"""Mutahayyirah: pernah haid, darah lewat 15 hari, tanpa tamyiz, lupa lama dan waktu adatnya."""
from .. import ihtiyath
from ..tamyiz import cari_tamyiz
from ..types import Profil, Segmen, Siklus
from . import MENUNGGU_USTADZAH, lewat_15_hari, mughni

ID = "mutahayyirah"


class Mutahayyirah:
    id = ID
    rujukan = (mughni("1/289", 205), mughni("1/290", 206), mughni("1/291", 207), mughni("1/293", 209))
    penjelasan = (
        "Perempuan yang sudah pernah haid, darahnya lewat 15 hari dan tidak bisa dibedakan "
        "kuat-lemahnya, tetapi lupa lama dan waktu kebiasaannya (mutahayyirah): menurut pendapat "
        "masyhur ia wajib berhati-hati (ihtiyath), karena setiap waktu mungkin haid dan mungkin suci. "
        "Seperti orang haid, ia dilarang jima' dan bersenang-senang antara pusar dan lutut, "
        "menyentuh dan membawa mushaf, membaca Al-Qur'an di luar shalat, dan berdiam di masjid. "
        "Seperti orang suci, ia tetap shalat fardhu (juga sunnah menurut pendapat ashah) dan puasa "
        "Ramadhan, dan mandi untuk setiap shalat fardhu sesudah masuk waktunya bila tidak tahu kapan "
        "darahnya biasa berhenti; bila darahnya terputus-putus, di waktu bersih ia tidak mandi kecuali sekali saat bersih dimulai. Puasanya perlu diqadha dengan cara tertentu; tanyakan kepada guru. "
        "Tentang qadha shalat ada khilaf: Imam an-Nawawi dalam al-Majmu' menukil nash asy-Syafi'i dan "
        "jumhur bahwa tidak wajib, sedangkan ar-Rafi'i dan an-Nawawi di kitab lain menguatkan wajib. "
        "Ingat lama haid saja, atau awalnya saja, tanpa tahu panjang dan awal daurnya, tidak berguna: "
        "hukumnya seperti lupa semuanya. Bila haidnya yang lalu tercatat, ia tidak lagi dianggap lupa: "
        "dikembalikan ke kebiasaan itu." + MENUNGGU_USTADZAH
    )

    def berlaku(self, s: Siklus, p: Profil) -> bool:
        lupa = p.ingatan == "lupa_semua" or (
            p.ingatan in ("ingat_qadr", "ingat_waktu") and bool(ihtiyath.kurang(p)))
        return lupa and ihtiyath.lupa_adat(s, p) and lewat_15_hari(s) and p.pernah_haid and cari_tamyiz(s) is None

    def kurang(self, s: Siklus, p: Profil) -> list[str]:
        return ihtiyath.kurang(p)

    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]:
        return ihtiyath.menurut_ihtiyath(s, p, None, ID)


ATURAN = Mutahayyirah()
