"""Statistik dan perkiraan dari segmen berhukum. Bukan hukum fikih.

`riwayat` = pasangan (awal, akhir) haid yang diisi manual, datetime ber-zona waktu,
akhirnya inklusif (tanggal terakhir masih haid).
"""
from datetime import datetime, timedelta, timezone

from fiqh.engine import MEMBENTUK_ADAT
from fiqh.types import Segmen, Status

SIKLUS_HARI = 28


def haid_terlihat(classification: str, type: str) -> bool:
    """Haid yang benar-benar terlihat (berhenti sendiri atau tamyiz), sama dengan yang membentuk
    adat di engine. Bukan haid yang masih berjalan, haid yakin ihtiyath, atau pengembalian
    ke adat/sehari semalam pada darah yang lewat 15 hari."""
    return classification == Status.HAID.value and type in MEMBENTUK_ADAT


def _haid_tetap(segmen: list[Segmen]) -> list[Segmen]:
    return [s for s in segmen if haid_terlihat(s.status.value, s.type)]


def perkiraan_haid_berikutnya(segmen: list[Segmen], riwayat, now: datetime) -> datetime | None:
    """28 hari setelah awal haid terakhir; riwayat manual jadi cadangan. None bila sudah lewat."""
    haid = _haid_tetap(segmen)
    awal = ([haid[-1].start] if haid else []) + ([max(s for s, _ in riwayat)] if riwayat else [])
    for mulai in awal:
        kandidat = mulai + timedelta(days=SIKLUS_HARI)
        if kandidat >= now:
            return kandidat
    return None


def rata_lama_haid(periods: list[dict], previous: list[dict], cadangan: int) -> tuple[float, int]:
    """(rata-rata hari, jumlah haid) untuk Beranda, dari hitungan yang sama dengan layar
    Statistik (ringkas_siklus); `cadangan` dipakai bila belum ada datanya."""
    s = ringkas_siklus(periods, previous)
    return (s["avg_haid_days"] if s["cycle_count"] else cadangan), s["cycle_count"]


JARAK_MAKS_HARI = 90  # lebih dari ini dianggap ada haid yang tidak tercatat


def _rata(nilai: list[float]) -> float | None:
    return round(sum(nilai) / len(nilai), 1) if nilai else None


def _waktu(s: str) -> datetime:
    """ISO tanggal atau waktu; tanpa zona dianggap UTC."""
    t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def ringkas_siklus(periods: list[dict], previous: list[dict], tz_offset_menit: int = 0) -> dict:
    """Riwayat dan rata-rata haid untuk layar Statistik. Bukan hukum fikih.

    `periods` = field `periods` dari analyze_cycle; `previous` = riwayat manual
    {"start", "end"} bertanggal, tanggal akhir masih haid.
    """
    haid: list[list] = []  # [awal, akhir] dari log, segmen bersambung digabung
    for p in sorted(periods, key=lambda p: _waktu(p["start"])):
        if not haid_terlihat(p["classification"], p["type"]):
            continue
        a, b = _waktu(p["start"]), _waktu(p["end"])
        if haid and a <= haid[-1][1]:
            haid[-1][1] = max(haid[-1][1], b)
        else:
            haid.append([a, b])
    entri = [{"awal": a, "akhir": b, "start": a.isoformat(), "end": b.isoformat(),
              "lama": (b - a).total_seconds() / 86400, "source": "log"} for a, b in haid]

    for p in previous:
        try:
            a, b = _waktu(p["start"]), _waktu(p["end"])
        except (KeyError, TypeError, ValueError):
            continue
        sampai = b + timedelta(days=1)  # akhir manual inklusif
        if sampai <= a or any(a < y and x < sampai for x, y in haid):
            continue
        entri.append({"awal": a, "akhir": sampai, "start": p["start"], "end": p["end"],
                      "lama": (sampai - a).days, "source": "manual"})
    entri.sort(key=lambda e: e["awal"])

    nifas = [_waktu(p["start"]) for p in periods if p["classification"] == "NIFAS"]
    def tanggal(e):
        # isian manual sudah berupa tanggal pengguna; log disimpan sebagai waktu UTC
        geser = tz_offset_menit if e["source"] == "log" else 0
        return (e["awal"] + timedelta(minutes=geser)).date()

    jarak, suci = [], []
    for ini, berikut in zip(entri, entri[1:]):
        hari = (tanggal(berikut) - tanggal(ini)).days
        if hari > JARAK_MAKS_HARI or any(ini["awal"] < n < berikut["awal"] for n in nifas):
            continue
        ini["cycle_days"] = hari
        jarak.append(hari)
        suci.append((berikut["awal"] - ini["akhir"]).total_seconds() / 86400)

    return {
        "history": [{"start": e["start"], "end": e["end"], "haid_days": round(float(e["lama"]), 1),
                     "cycle_days": e.get("cycle_days"), "source": e["source"]} for e in reversed(entri)],
        "avg_haid_days": _rata([e["lama"] for e in entri]),
        "avg_cycle_days": _rata(jarak),
        "avg_suci_days": _rata(suci),
        "cycle_count": len(entri),
    }
