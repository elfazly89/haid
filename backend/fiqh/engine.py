"""Titik masuk: catatan darah dan profil menjadi segmen berhukum."""
from dataclasses import dataclass, replace
from datetime import datetime

from .harian import Hari, ke_harian
from .registry import pilih
from .timeline import susun_siklus
from .types import Episode, Profil, Rujukan, Segmen, Status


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
    siklus = susun_siklus(episodes, now)
    for i, s in enumerate(siklus):
        aturan = pilih(s, profil)
        hasil = aturan.hitung(s, profil)
        segmen += hasil
        if aturan.penjelasan not in penjelasan:
            penjelasan.append(aturan.penjelasan)
        rujukan += [r for r in aturan.rujukan if r not in rujukan]
        if s.masih_keluar and i < len(siklus) - 1 and "catatan_tidak_ditutup" not in data_kurang:
            data_kurang.append("catatan_tidak_ditutup")
        # Haid yang masih berjalan belum menjadi kebiasaan.
        if any(x.status == Status.HAID and x.type != "haid_aktif" for x in hasil):
            profil = replace(profil, pernah_haid=True)
    return Hasil(segmen, penjelasan, rujukan, data_kurang, ke_harian(segmen, profil.tz_offset_menit))
