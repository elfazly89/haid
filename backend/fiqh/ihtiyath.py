"""Ihtiyath (kehati-hatian) bagi mustahadhah tanpa tamyiz yang lupa adatnya (Mughni 1/289-293).

Setiap kemungkinan letak haid di dalam daur adalah satu kandidat (hari_awal, hari_akhir),
inklusif, berbasis 1. Hari yang masuk semua kandidat haid yakin; yang tidak masuk satu
pun suci yakin; selainnya ragu: seperti haid dalam jima' dan semacamnya, seperti suci
dalam ibadah (Mughni 1/292). Hari ragu yang bisa menjadi saat berhentinya haid (sesudah
akhir salah satu kandidat) mewajibkan mandi tiap shalat fardhu; selain itu wudhu.

Hafal sebagian hanya bermanfaat bila panjang daur dan awalnya diketahui; selain itu ia
seperti lupa semuanya (Mughni 1/293, tanbih). Lupa adat berarti tidak ada haid sah yang
diketahui: bila riwayat memuat haid yang terlihat, ia mu'tadah (Mughni 1/289).
"""
from datetime import datetime, time, timedelta, timezone

from .constants import MAX_HAID_HARI, MIN_HAID_JAM, MIN_SUCI_HARI
from .types import INGATAN, Bersuci, Profil, Segmen, Siklus, Status

__all__ = ["INGATAN", "klasifikasi", "kurang", "lupa_adat", "menurut_ihtiyath"]

HARI = timedelta(days=1)
MIN_DAUR_HARI = 1 + MIN_SUCI_HARI  # sehari semalam haid + 15 hari suci
Rentang = tuple[datetime, datetime]


def klasifikasi(kandidat: list[tuple[int, int]], daur: int) -> list[tuple[Status, Bersuci]]:
    """Status dan cara bersuci tiap hari daur (indeks 0 = hari ke-1), darah terus keluar.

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


def lupa_adat(s: Siklus, p: Profil) -> bool:
    """Mengaku lupa dan tidak ada haid sah di riwayat sebelum siklus ini."""
    if p.ingatan == "ingat_semua":
        return False
    return not any(
        timedelta(hours=MIN_HAID_JAM) <= b - a <= timedelta(days=MAX_HAID_HARI) and b <= s.start
        for a, b in p.riwayat
    )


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


def geser_qadr(grup: list[Rentang], mulai: datetime) -> list[Rentang]:
    """Daur pertama: haid tidak mulai sebelum darah. Kandidat yang selesai sebelum darah
    gugur; yang sudah mulai saat darah datang dipindah ke awal darah, lamanya tetap
    (seperti adat.py: waktu adat sudah lewat, haid dari awal darah)."""
    hasil: list[Rentang] = []
    for a, b in grup:
        if b <= mulai:
            continue
        if a < mulai:
            a, b = mulai, mulai + (b - a)
        if (a, b) not in hasil:
            hasil.append((a, b))
    return hasil


def geser_waktu(grup: list[Rentang], mulai: datetime) -> list[Rentang]:
    """Daur pertama, awal yang diingat sudah lewat saat darah datang: haid dari awal darah
    (minimal 24 jam darinya), lamanya tetap tidak diketahui. Bila darah datang sesudah
    semua kandidat selesai, tidak ada haid di daur itu."""
    awal = grup[0][0]
    if awal >= mulai:
        return grup
    if max(b for _, b in grup) <= mulai:
        return []
    return [(mulai, mulai + (b - a)) for a, b in grup]


def jaga_suci(grup: list[list[Rentang]]) -> set[int]:
    """Suci minimal 15 hari antara daur pertama yang dipindah ke awal darah dan daur
    berikutnya, ke arah kehati-hatian. Hanya dipanggil bila daur pertama berubah: daur
    yang tidak dipindah mengikuti ingatannya sendiri.

    Kandidat yang berakhir kurang dari 15 hari sebelum kandidat paling awal daur
    berikutnya dipendekkan, tidak kurang dari lama terpendek kandidat daur itu (24 jam
    bagi yang lupa lamanya, lama yang diingat bagi yang ingat lamanya). Bila tidak bisa,
    daur berikutnya tidak punya haid yakin: harinya ragu. Mengubah `grup`; mengembalikan
    indeks daur yang tidak punya haid yakin. (Menunggu persetujuan ustadz/ustadzah.)
    """
    tidak_yakin: set[int] = set()
    suci = timedelta(days=MIN_SUCI_HARI)
    for i in range(min(1, len(grup) - 1)):
        g, berikut = grup[i], grup[i + 1]
        if not g or not berikut:
            continue
        batas = min(a for a, _ in berikut) - suci
        lama_min = min(b - a for a, b in g)
        baru: list[Rentang] = []
        for a, b in g:
            if b > batas:
                if batas - a >= lama_min:
                    b = batas
                else:
                    tidak_yakin.add(i + 1)
            if (a, b) not in baru:
                baru.append((a, b))
        grup[i] = baru
    return tidak_yakin


TYPE = "ihtiyath_haid", "ihtiyath_ragu", "ihtiyath_suci"


def menurut_ihtiyath(s: Siklus, p: Profil, kandidat: list[tuple[int, int]] | None, rule_id: str, geser=None) -> list[Segmen]:
    """Status darah siklus menurut kandidat yang dipetakan ke waktu, daur demi daur.

    `kandidat` None: lupa semuanya, semua waktu ragu. Kandidat dari daur sebelum siklus
    tidak dipakai (belum ada darah); daur pertama disesuaikan dengan `geser`.

    Cara bersuci: selama darah keluar di waktu ragu, mandi tiap fardhu bila haid mungkin
    berhenti dalam 24 jam terakhir (lupa semua: selalu); hari pertama suci yakin sesudah
    akhir kandidat: mandi sekali. Waktu bersih di tengah darah yang terputus: tidak mandi,
    kecuali sekali di hari pertama bersihnya bila sebelumnya mungkin haid (Mughni 1/290-291).
    """
    tz = timezone(timedelta(minutes=p.tz_offset_menit))
    akhir = max(s.start, s.end)
    darah = sorted((e.start, e.end or s.end) for e in s.episodes if (e.end or s.end) > e.start)

    def tengah_malam(t: datetime) -> datetime:
        return datetime.combine(t.astimezone(tz).date(), time(), tz)

    grup: list[list[Rentang]] = []
    dipindah = False
    if kandidat is not None:
        tgl0 = s.start.astimezone(tz).date()
        k = (tgl0 - p.daur_mulai).days // p.daur_hari
        pertama = True
        while True:
            awal_daur = datetime.combine(p.daur_mulai + timedelta(days=k * p.daur_hari), time(), tz)
            if awal_daur >= akhir:
                break
            g = [(awal_daur + (a - 1) * HARI, awal_daur + b * HARI) for a, b in kandidat]
            if pertama:
                asli, g, pertama = g, geser(g, s.start), False
                dipindah = bool(set(g) - set(asli))  # ada kandidat yang dipindah, bukan hanya gugur
            grup.append(g)
            k += 1
    tidak_yakin = jaga_suci(grup) if dipindah else set()
    semua = [x for g in grup for x in g]

    titik = {s.start, akhir}
    titik |= {t for x in semua for t in x if s.start < t < akhir}
    titik |= {t for x in darah for t in x if s.start < t < akhir}
    t = tengah_malam(s.start) + HARI
    while t < akhir:
        titik.add(t)
        t += HARI
    titik = sorted(titik)

    def status_pada(t: datetime) -> Status:
        if kandidat is None:
            return Status.RAGU
        if any(g and i not in tidak_yakin and all(a <= t < b for a, b in g) for i, g in enumerate(grup)):
            return Status.HAID
        return Status.RAGU if any(a <= t < b for a, b in semua) else Status.SUCI

    def baru_berhenti(t: datetime) -> bool:
        """Haid mungkin berhenti dalam 24 jam terakhir (waktu ragu: mandi tiap fardhu)."""
        return any(t - HARI < b <= t for _, b in semua)

    def berhenti_hari_ini(t: datetime) -> bool:
        """Haid mungkin berhenti hari ini sebelum `t` (suci yakin: mandi sekali)."""
        return any(b <= t and b.astimezone(tz).date() == t.astimezone(tz).date() for _, b in semua)

    hasil: list[Segmen] = []
    for t0, t1 in zip(titik, titik[1:]):
        status = status_pada(t0)
        keluar = next((x for x in darah if x[0] <= t0 < x[1]), None)
        if status == Status.HAID:
            bersuci = Bersuci.TIDAK_SHALAT
        elif keluar is not None:
            mandi = kandidat is None or (baru_berhenti(t0) if status == Status.RAGU else berhenti_hari_ini(t0))
            bersuci = Bersuci.MANDI if mandi else Bersuci.WUDHU
        else:  # bersih di antara darah
            awal_bersih = max(b for _, b in darah if b <= t0)
            hari_pertama = t0.astimezone(tz).date() == awal_bersih.astimezone(tz).date()
            mungkin_haid = status_pada(awal_bersih - timedelta(microseconds=1)) != Status.SUCI
            # Haid tidak berhenti di tengah bersih (bersih di antara darah haid ikut haid),
            # jadi hanya awal bersih yang mungkin menjadi saat berhenti.
            mandi = hari_pertama and mungkin_haid
            bersuci = Bersuci.MANDI if mandi else Bersuci.WUDHU
        if status == Status.SUCI and keluar is not None:
            status = Status.ISTIHADHAH
        jenis = TYPE[0] if status == Status.HAID else TYPE[1] if status == Status.RAGU else TYPE[2]
        if hasil and hasil[-1].status == status and hasil[-1].bersuci == bersuci and hasil[-1].end == t0:
            hasil[-1] = Segmen(hasil[-1].start, t1, status, jenis, rule_id, bersuci, s.episodes[0].id)
        else:
            hasil.append(Segmen(t0, t1, status, jenis, rule_id, bersuci, s.episodes[0].id))
    return hasil
