"""Darah haid sebelum usia minimal adalah darah penyakit; bagian sesudah batas dinilai biasa.

Mughni al-Muhtaj 1/278: bila sebagian hari darah sebelum waktu yang mungkin dan sebagian di
dalamnya, yang di dalamnya dijadikan haid bila syaratnya terpenuhi. Bukan aturan registry:
engine memotong awal siklus dengan ini, lalu sisanya dinilai aturan registry.
"""
from datetime import datetime, timedelta, timezone

from ..types import Profil, Segmen, Siklus, Status
from ..usia import sebelum_usia_haid, tanggal_boleh_haid
from . import MENUNGGU_USTADZAH, mughni, potong_siklus, segmen

ID = "usia_haid"


class UsiaHaid:
    id = ID
    rujukan = (mughni("1/278", 194),)
    penjelasan = (
        "Usia paling muda untuk haid adalah 9 tahun Hijriyah, kurang tidak sampai 16 hari. Darah "
        "sebelum itu bukan haid melainkan istihadhah (darah penyakit), tidak dihitung sebagai haid "
        "dan tidak membentuk kebiasaan. Bila darah berlanjut sampai melewati batas usia itu, darah "
        "sesudah batas dinilai tersendiri: haid bila memenuhi syarat haid." + MENUNGGU_USTADZAH
    )

    def berlaku(self, s: Siklus, p: Profil) -> bool:
        """Siklus haid yang mulai sebelum usia minimal; tanggal menurut zona pengguna."""
        tz = timezone(timedelta(minutes=p.tz_offset_menit))
        return s.jenis == "haid" and sebelum_usia_haid(p.birth_date, s.start.astimezone(tz).date())

    def potong(self, s: Siklus, p: Profil) -> tuple[list[Segmen], Siklus | None]:
        """Batasnya pukul 00.00 waktu pengguna pada tanggal boleh haid."""
        tz = timezone(timedelta(minutes=p.tz_offset_menit))
        batas = datetime.combine(tanggal_boleh_haid(p.birth_date), datetime.min.time(), tz)
        akhir_sebelum, sisa = potong_siklus(s, batas)
        return [segmen(s.start, akhir_sebelum, Status.ISTIHADHAH, "belum_usia", ID, s)], sisa


ATURAN = UsiaHaid()
