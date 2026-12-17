"""Segmen berhukum menjadi satu status per tanggal di zona waktu pengguna."""
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from .types import Bersuci, Segmen, Status

# Bila satu tanggal kena beberapa segmen (sebagian hari, atau siklus tumpang tindih).
PRIORITAS = (Status.NIFAS, Status.HAID, Status.RAGU, Status.ISTIHADHAH, Status.SUCI)


@dataclass(frozen=True)
class Hari:
    tanggal: date
    status: Status
    bersuci: Bersuci
    rule_id: str  # "" untuk tanggal di sela segmen


def ke_harian(segmen: list[Segmen], tz_offset_menit: int) -> list[Hari]:
    """Satu baris per tanggal dari segmen pertama sampai terakhir; celah = SUCI.

    Segmen [start, end): tanggal terakhirnya adalah tanggal sesaat sebelum `end`.
    """
    tz = timezone(timedelta(minutes=tz_offset_menit))

    def tgl(t: datetime) -> date:
        return t.astimezone(tz).date()

    terbaik: dict[date, Segmen] = {}
    for s in sorted((s for s in segmen if s.end > s.start), key=lambda s: s.start):
        t, akhir = tgl(s.start), tgl(s.end - timedelta(microseconds=1))
        while t <= akhir:
            lama = terbaik.get(t)
            # Status sama: mandi didahulukan, agar kewajiban mandi tidak tertutup wudhu.
            if lama is None or PRIORITAS.index(s.status) < PRIORITAS.index(lama.status) or (
                s.status == lama.status and s.bersuci == Bersuci.MANDI != lama.bersuci
            ):
                terbaik[t] = s
            t += timedelta(days=1)
    if not terbaik:
        return []
    hasil = []
    t, akhir = min(terbaik), max(terbaik)
    while t <= akhir:
        s = terbaik.get(t)
        hasil.append(Hari(t, s.status, s.bersuci, s.rule_id) if s else Hari(t, Status.SUCI, Bersuci.WUDHU, ""))
        t += timedelta(days=1)
    return hasil
