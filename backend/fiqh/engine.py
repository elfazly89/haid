"""Titik masuk: catatan darah dan profil menjadi segmen berhukum."""
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from .constants import MIN_SUCI_HARI
from .harian import Hari, ke_harian
from .registry import pilih
from .rules import sisa_suci, usia_haid
from .timeline import susun_siklus
from .types import Episode, Profil, Rujukan, Segmen, Status

# Haid yang terlihat (berhenti atau tamyiz) membentuk adat; pengembalian ke adat atau
# ke sehari semalam tidak (Muhadzdzab 1/81), tetapi tetap dipakai untuk jarak suci.
MEMBENTUK_ADAT = ("haid_selesai", "mumayyizah_haid", "daur_sembuh")
NIFAS_MEMBENTUK_ADAT = ("melahirkan", "keguguran", "nifas_tamyiz")


@dataclass(frozen=True)
class Hasil:
    segmen: list[Segmen]
    penjelasan: list[str]
    rujukan: list[Rujukan]
    data_kurang: list[str]
    hari: list[Hari]


def evaluate(episodes: list[Episode], profil: Profil, now: datetime) -> Hasil:
    segmen: list[Segmen] = []
    penjelasan: list[str] = []
    rujukan: list[Rujukan] = []
    data_kurang: list[str] = [] if profil.birth_date else ["birth_date"]

    def catat(aturan) -> None:
        if aturan.penjelasan not in penjelasan:
            penjelasan.append(aturan.penjelasan)
        rujukan.extend(r for r in aturan.rujukan if r not in rujukan)

    if profil.riwayat:
        profil = replace(profil, pernah_haid=True)
    suci_sampai: datetime | None = None  # akhir haid terakhir + 15 hari
    siklus = susun_siklus(episodes, now, usia_haid.ATURAN.batas(profil))
    for i, s in enumerate(siklus):
        if s.masih_keluar and i < len(siklus) - 1 and "catatan_tidak_ditutup" not in data_kurang:
            data_kurang.append("catatan_tidak_ditutup")
        if usia_haid.ATURAN.berlaku(s, profil):
            segmen += usia_haid.ATURAN.hitung(s, profil)
            catat(usia_haid.ATURAN)
            continue
        if s.jenis == "haid" and suci_sampai is not None and s.start < suci_sampai:
            potongan, s = sisa_suci.ATURAN.potong(s, suci_sampai)
            segmen += potongan
            catat(sisa_suci.ATURAN)
            if s is None:
                continue
        aturan = pilih(s, profil)
        # Aturan boleh melaporkan isian profil yang kurang (misalnya ingatan adat).
        for x in getattr(aturan, "kurang", lambda s, p: [])(s, profil):
            if x not in data_kurang:
                data_kurang.append(x)
        hasil = aturan.hitung(s, profil)
        segmen += hasil
        catat(aturan)
        # Haid yang masih berjalan belum menjadi kebiasaan.
        haid = [x for x in hasil if x.status == Status.HAID and x.type != "haid_aktif"]
        if haid:
            suci_sampai = max(x.end for x in haid) + timedelta(days=MIN_SUCI_HARI)
        # Hanya haid yang terlihat menjadikannya mu'tadah; sehari semalam mubtada'ah tidak.
        terlihat = tuple((x.start, x.end) for x in haid if x.type in MEMBENTUK_ADAT)
        radd = tuple((x.start, x.end) for x in haid if x.type not in MEMBENTUK_ADAT)
        if terlihat:
            profil = replace(profil, pernah_haid=True, riwayat=profil.riwayat + terlihat)
        if radd:
            profil = replace(profil, haid_radd=profil.haid_radd + radd)
        # Adat nifas dari nifas yang terlihat dan sudah selesai; kelahiran tanpa darah dan
        # pengembalian (sesaat atau adat) tidak membentuknya (Raudhah 1/177).
        nifas = [x for x in hasil if x.status == Status.NIFAS and x.type in NIFAS_MEMBENTUK_ADAT and x.end > x.start]
        if nifas and not s.masih_keluar:
            lama = max(x.end for x in nifas) - min(x.start for x in nifas)
            profil = replace(profil, adat_nifas_hari=lama / timedelta(days=1))
    return Hasil(segmen, penjelasan, rujukan, data_kurang, ke_harian(segmen, profil.tz_offset_menit))
