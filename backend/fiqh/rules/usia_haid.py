"""Darah haid sebelum usia minimal adalah darah penyakit; bagian sesudah batas dinilai biasa.

Mughni al-Muhtaj 1/278: bila sebagian hari darah sebelum waktu yang mungkin dan sebagian di
dalamnya, yang di dalamnya dijadikan haid bila syaratnya terpenuhi. Bukan aturan registry:
darah dibelah di batas sebelum dikelompokkan (timeline.py), lalu siklus sebelum batas
dihukumi di sini.
"""
from datetime import date, datetime, timedelta, timezone

from ..types import Profil, Segmen, Siklus, Status
from ..usia import sebelum_usia_haid, tanggal_boleh_haid
from . import MENUNGGU_USTADZAH, akhir_darah, mughni, segmen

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

    def batas(self, p: Profil) -> datetime | None:
        """Pukul 00.00 waktu pengguna pada tanggal boleh haid; None bila tidak dibatasi."""
        tz = timezone(timedelta(minutes=p.tz_offset_menit))
        # date.min sebelum batas apa pun; False hanya bila kalendernya di luar rentang.
        if p.birth_date is None or not sebelum_usia_haid(p.birth_date, date.min):
            return None
        return datetime.combine(tanggal_boleh_haid(p.birth_date), datetime.min.time(), tz)

    def berlaku(self, s: Siklus, p: Profil) -> bool:
        batas = self.batas(p)
        return s.jenis == "haid" and batas is not None and s.start < batas

    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]:
        return [segmen(s.start, akhir_darah(s), Status.ISTIHADHAH, "belum_usia", ID, s)]


ATURAN = UsiaHaid()
