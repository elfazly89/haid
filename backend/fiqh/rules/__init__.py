"""Satu aturan per berkas. Bantuan bersama ada di sini."""
from dataclasses import replace
from datetime import datetime, timedelta

from ..adat import Adat, haid_tiap_daur
from ..constants import MAX_HAID_HARI, MAX_NIFAS_HARI, MIN_SUCI_HARI
from ..types import Bersuci, Rujukan, Segmen, Siklus, Status

MUGHNI = "Mughni al-Muhtaj"
MENUNGGU_USTADZAH = " (Teks menunggu persetujuan ustadz/ustadzah.)"


def mughni(halaman: str, page: int) -> Rujukan:
    return Rujukan(MUGHNI, halaman, f"https://shamela.ws/book/11444/{page}")


def segmen(start: datetime, end: datetime, status: Status, type: str, rule_id: str, s: Siklus) -> Segmen:
    bersuci = Bersuci.WUDHU if status == Status.ISTIHADHAH else Bersuci.TIDAK_SHALAT
    return Segmen(start, end, status, type, rule_id, bersuci, s.episodes[0].id)


def akhir_darah(s: Siklus) -> datetime:
    return max(s.start, s.end)


def potong_siklus(s: Siklus, batas: datetime) -> tuple[datetime, Siklus | None]:
    """Belah siklus di `batas` (s.start < batas): (akhir darah sebelum batas, siklus baru yang
    mulai pada darah pertama sesudahnya, atau None bila habis)."""
    akhir = akhir_darah(s)
    akhir_sebelum = max(min(e.end or akhir, batas) for e in s.episodes if e.start < batas)
    sisa = tuple(
        replace(e, start=max(e.start, batas)) for e in s.episodes if (e.end or akhir) > batas
    )
    if not sisa or akhir <= batas:
        return akhir_sebelum, None
    return akhir_sebelum, replace(s, episodes=sisa, start=min(e.start for e in sisa))


def lewat_15_hari(s: Siklus) -> bool:
    return s.jenis == "haid" and akhir_darah(s) - s.start > timedelta(days=MAX_HAID_HARI)


def awal_darah(s: Siklus) -> datetime:
    """Awal darah pertama yang benar-benar keluar; catatan berdurasi nol (misalnya kelahiran
    tanpa darah) dilewati. Majmu' 2/529: nifas dimulai sejak darah terlihat."""
    keluar = [e.start for e in s.episodes if e.end is None or e.end > e.start]
    return min(keluar) if keluar else s.start


def lewat_60_hari(s: Siklus) -> bool:
    return s.jenis == "nifas" and akhir_darah(s) - s.start > timedelta(days=MAX_NIFAS_HARI)


def menurut_adat(
    s: Siklus, adat: Adat, type: str, rule_id: str,
    dari: datetime | None = None, type_istihadhah: str = "lewat_15hari",
) -> list[Segmen]:
    """Haid menurut adat di setiap daur dalam darah [dari, akhir); darah di luarnya
    istihadhah, urut waktu. `dari` bawaan awal siklus.

    Daur sesudah yang pertama yang darahnya berhenti dalam 15 hari bertipe daur_sembuh:
    haid yang terlihat, bukan pengembalian ke adat.
    """
    hasil = []
    awal = s.start if dari is None else dari
    akhir = akhir_darah(s)
    for i, (a, b) in enumerate(haid_tiap_daur(adat, awal, akhir, berhenti=not s.masih_keluar)):
        if awal < a:
            hasil.append(segmen(awal, a, Status.ISTIHADHAH, type_istihadhah, rule_id, s))
        selesai = i > 0 and b == akhir and not s.masih_keluar
        hasil.append(segmen(a, b, Status.HAID, "daur_sembuh" if selesai else type, rule_id, s))
        awal = b
    if awal < akhir:
        hasil.append(segmen(awal, akhir, Status.ISTIHADHAH, type_istihadhah, rule_id, s))
    return hasil


def menurut_tamyiz(
    s: Siklus, kuat: list[tuple[datetime, datetime]], rule_id: str, adat: Adat, type_adat: str
) -> list[Segmen]:
    """Tiap rentang darah kuat haid; darah lemah di luarnya istihadhah.

    Darah lemah sebelum darah kuat pertama dikembalikan ke adat bila haid adat itu
    berakhir minimal 15 hari sebelum darah kuat (Mughni 1/289; at-Tahdzib 1/449).
    Darah lemah sesudah darah kuat tidak diulang tiap daur (Majmu' 2/414).
    """
    batas = kuat[0][0] - timedelta(days=MIN_SUCI_HARI)
    lebih_dulu = [(a, b) for a, b in haid_tiap_daur(adat, s.start, kuat[0][0]) if b <= batas]
    hasil = [segmen(a, b, Status.HAID, type_adat, rule_id, s) for a, b in lebih_dulu]
    hasil += [segmen(a, b, Status.HAID, "mumayyizah_haid", rule_id, s) for a, b in kuat]
    awal = s.start
    for mulai, akhir in [*lebih_dulu, *kuat, (akhir_darah(s), akhir_darah(s))]:
        if awal < mulai:
            hasil.append(segmen(awal, mulai, Status.ISTIHADHAH, "darah_lemah", rule_id, s))
        awal = akhir
    return hasil
