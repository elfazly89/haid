from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum


class Status(str, Enum):
    HAID = "HAID"
    NIFAS = "NIFAS"
    ISTIHADHAH = "ISTIHADHOH"
    SUCI = "SUCI"
    RAGU = "RAGU"


INGATAN = ("ingat_semua", "lupa_semua", "ingat_qadr", "ingat_waktu")


class Bersuci(str, Enum):
    TIDAK_SHALAT = "tidak_shalat"
    WUDHU = "wudhu"
    MANDI = "mandi"


@dataclass(frozen=True)
class Episode:
    id: str
    start: datetime
    end: datetime | None  # None = darah masih keluar
    color: str
    event_type: str


@dataclass(frozen=True)
class Profil:
    birth_date: date | None = None
    adat_haid_hari: int = 7
    # Haid sah yang lalu, [awal, akhir) ber-zona waktu: isian manual, lalu haid dari log
    # yang ditambahkan engine siklus demi siklus. Sumber adat (lihat adat.py).
    riwayat: tuple[tuple[datetime, datetime], ...] = ()
    # Haid hasil pengembalian ke adat atau ke sehari semalam: hanya untuk mengukur jarak
    # suci, tidak menentukan lama haid dan tidak menjadikan mubtada'ah mu'tadah.
    haid_radd: tuple[tuple[datetime, datetime], ...] = ()
    pernah_haid: bool = False
    tz_offset_menit: int = 0
    # Lama nifas terakhir yang terlihat (berhenti dalam 60 hari, atau tamyiz), dalam hari.
    # Diisi engine dari kelahiran sebelumnya; kelahiran tanpa darah tidak dihitung.
    adat_nifas_hari: float | None = None
    # Ingatan adat bagi mustahadhah tanpa tamyiz (Mughni 1/289-293), lihat ihtiyath.py:
    # "ingat_semua" | "lupa_semua" | "ingat_qadr" (ingat lama) | "ingat_waktu" (ingat awal).
    ingatan: str = "ingat_semua"
    daur_mulai: date | None = None  # tanggal (zona pengguna) hari ke-1 suatu daur
    daur_hari: int | None = None  # panjang daur (haid + suci)
    jendela: tuple[int, int] | None = None  # rentang hari daur (inklusif) tempat haid; None = seluruh daur
    qadr_hari: int | None = None  # lama haid yang diingat
    hari_mulai: int | None = None  # hari daur tempat haid dimulai

    def __post_init__(self):
        if self.ingatan not in INGATAN:
            raise ValueError(f"ingatan tidak dikenal: {self.ingatan!r}; pilihan: {', '.join(INGATAN)}")


@dataclass(frozen=True)
class Siklus:
    episodes: tuple[Episode, ...]
    start: datetime
    end: datetime
    masih_keluar: bool
    jenis: str  # "haid" | "nifas"


@dataclass(frozen=True)
class Segmen:
    start: datetime
    end: datetime
    status: Status
    type: str
    rule_id: str
    bersuci: Bersuci
    event_id: str


@dataclass(frozen=True)
class Rujukan:
    kitab: str
    halaman: str
    url: str
