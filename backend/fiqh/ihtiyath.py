"""Ihtiyath (kehati-hatian) bagi mustahadhah tanpa tamyiz yang lupa adatnya (Mughni 1/289-293).

Setiap kemungkinan letak haid di dalam daur adalah satu kandidat (hari_awal, hari_akhir),
inklusif, berbasis 1. Hari yang masuk semua kandidat haid yakin; yang tidak masuk satu
pun suci yakin; selainnya ragu: seperti haid dalam jima' dan semacamnya, seperti suci
dalam ibadah (Mughni 1/292). Hari ragu yang bisa menjadi saat berhentinya haid (sesudah
akhir salah satu kandidat) mewajibkan mandi tiap shalat fardhu; selain itu wudhu.

Hafal sebagian hanya bermanfaat bila panjang daur dan awalnya diketahui; selain itu ia
seperti lupa semuanya (Mughni 1/293, tanbih).
"""
from datetime import datetime, time, timedelta, timezone

from .constants import MAX_HAID_HARI, MIN_SUCI_HARI
from .types import Bersuci, Profil, Segmen, Siklus, Status

INGATAN = ("ingat_semua", "lupa_semua", "ingat_qadr", "ingat_waktu")
MIN_DAUR_HARI = 1 + MIN_SUCI_HARI  # sehari semalam haid + 15 hari suci


def klasifikasi(kandidat: list[tuple[int, int]], daur: int) -> list[tuple[Status, Bersuci]]:
    """Status dan cara bersuci tiap hari daur (indeks 0 = hari ke-1).

    Kandidat yang melewati akhir daur berlanjut ke awal daur (haid di daur berikutnya).
    Tanpa kandidat: semua hari ragu dan mandi (lupa semuanya). Hari suci yakin sesudah
    akhir kandidat juga `MANDI`: sekali mandi, karena haid mungkin baru berhenti.
    """
    if not kandidat:
        return [(Status.RAGU, Bersuci.MANDI)] * daur

    def pos(h: int) -> int:
        return (h - 1) % daur + 1

    isi = [{pos(h) for h in range(a, b + 1)} for a, b in kandidat]
    akhir = {pos(b) for _, b in kandidat}
    hasil = []
    for hari in range(1, daur + 1):
        ada = sum(hari in x for x in isi)
        bersuci = Bersuci.MANDI if pos(hari - 1) in akhir else Bersuci.WUDHU
        if ada == len(isi):
            hasil.append((Status.HAID, Bersuci.TIDAK_SHALAT))
        elif ada == 0:
            hasil.append((Status.SUCI, bersuci))
        else:
            hasil.append((Status.RAGU, bersuci))
    return hasil


def _daur_kurang(p: Profil) -> list[str]:
    if p.daur_mulai is None or p.daur_hari is None or p.daur_hari < MIN_DAUR_HARI:
        return ["daur"]
    return []


def kurang(p: Profil) -> list[str]:
    """Data ingatan yang kurang atau tidak sah; kosong bila ingatannya bisa dipakai."""
    if p.ingatan == "ingat_qadr":
        hasil = _daur_kurang(p)
        q = p.qadr_hari
        if q is None or not 1 <= q <= MAX_HAID_HARI or (not hasil and q + MIN_SUCI_HARI > p.daur_hari):
            hasil.append("qadr_hari")
        if p.jendela is not None and not hasil:
            a, b = p.jendela
            if not (1 <= a and b <= p.daur_hari and b - a + 1 >= q):
                hasil.append("jendela")
        return hasil
    if p.ingatan == "ingat_waktu":
        hasil = _daur_kurang(p)
        if p.hari_mulai is None or (not hasil and not 1 <= p.hari_mulai <= p.daur_hari):
            hasil.append("hari_mulai")
        return hasil
    return []


def kandidat_qadr(p: Profil) -> list[tuple[int, int]]:
    """Ingat lama haid: setiap letak lama itu di dalam jendela (bawaan seluruh daur)."""
    a0, a1 = p.jendela or (1, p.daur_hari)
    return [(a, a + p.qadr_hari - 1) for a in range(a0, a1 - p.qadr_hari + 2)]


def kandidat_waktu(p: Profil) -> list[tuple[int, int]]:
    """Ingat awal haid: setiap lama dari sehari semalam sampai 15 hari, asal suci tetap 15 hari."""
    paling_lama = min(MAX_HAID_HARI, p.daur_hari - MIN_SUCI_HARI)
    return [(p.hari_mulai, p.hari_mulai + n - 1) for n in range(1, paling_lama + 1)]


TYPE = {Status.HAID: "ihtiyath_haid", Status.RAGU: "ihtiyath_ragu", Status.ISTIHADHAH: "ihtiyath_suci"}


def menurut_ihtiyath(s: Siklus, p: Profil, kandidat: list[tuple[int, int]] | None, rule_id: str) -> list[Segmen]:
    """Darah siklus dibagi per tanggal di zona pengguna, diberi status dari `klasifikasi`.

    `kandidat` None: lupa semuanya, tanpa daur. Suci yakin selama darah keluar adalah
    istihadhah. Hari berurutan yang sama status dan cara bersucinya digabung.
    """
    tz = timezone(timedelta(minutes=p.tz_offset_menit))
    kelas = None if kandidat is None else klasifikasi(kandidat, p.daur_hari)
    akhir = max(s.start, s.end)
    hasil: list[Segmen] = []
    t = s.start
    while t < akhir:
        tgl = t.astimezone(tz).date()
        b = min(datetime.combine(tgl + timedelta(days=1), time(), tz), akhir)
        if kelas is None:
            status, bersuci = Status.RAGU, Bersuci.MANDI
        else:
            status, bersuci = kelas[(tgl - p.daur_mulai).days % p.daur_hari]
        if status == Status.SUCI:
            status = Status.ISTIHADHAH
        if hasil and hasil[-1].status == status and hasil[-1].bersuci == bersuci:
            hasil[-1] = Segmen(hasil[-1].start, b, status, TYPE[status], rule_id, bersuci, s.episodes[0].id)
        else:
            hasil.append(Segmen(t, b, status, TYPE[status], rule_id, bersuci, s.episodes[0].id))
        t = b
    return hasil
