"""Satu aturan per berkas. Bantuan bersama ada di sini."""
from datetime import datetime, timedelta

from ..constants import MAX_HAID_HARI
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


def lewat_15_hari(s: Siklus) -> bool:
    return s.jenis == "haid" and akhir_darah(s) - s.start > timedelta(days=MAX_HAID_HARI)


def kembali_ke_hari(s: Siklus, hari: int, type: str, rule_id: str) -> list[Segmen]:
    """Haid `hari` pertama, sisanya istihadhah sampai darah berakhir."""
    akhir_haid = s.start + timedelta(days=hari)
    hasil = [segmen(s.start, akhir_haid, Status.HAID, type, rule_id, s)]
    if akhir_haid < akhir_darah(s):
        hasil.append(segmen(akhir_haid, akhir_darah(s), Status.ISTIHADHAH, "lewat_15hari", rule_id, s))
    return hasil


def menurut_tamyiz(s: Siklus, kuat: tuple[datetime, datetime], rule_id: str) -> list[Segmen]:
    """Darah kuat haid; darah lemah sebelum dan sesudahnya istihadhah."""
    mulai, akhir = kuat
    hasil = [segmen(mulai, akhir, Status.HAID, "mumayyizah_haid", rule_id, s)]
    if s.start < mulai:
        hasil.append(segmen(s.start, mulai, Status.ISTIHADHAH, "darah_lemah", rule_id, s))
    if akhir < akhir_darah(s):
        hasil.append(segmen(akhir, akhir_darah(s), Status.ISTIHADHAH, "darah_lemah", rule_id, s))
    return hasil
