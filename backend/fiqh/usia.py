"""Batas minimal usia haid: 9 tahun Hijriyah taqriban, kurang dari 16 hari tidak mengapa."""
from datetime import date, timedelta

from hijridate import Gregorian, Hijri

# Menunggu ustadzah: "kurang dari 16 hari" dibaca paling banyak 15 hari.
TOLERANSI_HARI = 15


def tanggal_genap_9_hijriyah(lahir: date) -> date:
    """OverflowError bila di luar rentang hijridate (1924 s/d 2077)."""
    h = Gregorian.fromdate(lahir).to_hijri()
    akhir_bulan = Hijri(h.year + 9, h.month, 1).month_length()
    return date(*Hijri(h.year + 9, h.month, min(h.day, akhir_bulan)).to_gregorian().datetuple())


def tanggal_boleh_haid(lahir: date) -> date:
    return tanggal_genap_9_hijriyah(lahir) - timedelta(days=TOLERANSI_HARI)


def sebelum_usia_haid(lahir: date | None, tanggal: date) -> bool:
    """False bila tanggal lahir tidak diisi atau di luar rentang kalender."""
    if lahir is None:
        return False
    try:
        return tanggal < tanggal_boleh_haid(lahir)
    except OverflowError:
        return False
