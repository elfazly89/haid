"""
Muslimah Cycle - Aplikasi Hitung & Analisa Darah Wanita (Fikih Syafi'i)
Backend: FastAPI + PostgreSQL + SQLAlchemy + JWT Auth + Fiqh Engine
"""
from fastapi import FastAPI, APIRouter, HTTPException, Depends, Query, status
from fastapi.security import OAuth2PasswordBearer
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
import uuid
import bcrypt
import jwt
from pathlib import Path
from pydantic import BaseModel, EmailStr, Field, StrictInt, StrictStr, ValidationError, model_validator
from typing import List, Optional, Literal, Tuple
from datetime import datetime, date, timedelta, timezone
from hijridate import Hijri, Gregorian
import re
import sys

# Vercel membangun berkas ini dari akar repo; pastikan paket fiqh di sebelahnya terlihat.
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from fiqh.constants import MAX_HAID_HARI, MIN_SUCI_HARI
from fiqh.engine import evaluate
from fiqh.harian import PRIORITAS
from fiqh.ihtiyath import MIN_DAUR_HARI
from fiqh.rules import MENUNGGU_USTADZAH
from fiqh.types import INGATAN, Bersuci, Episode, Profil
from fiqh.usia import sebelum_usia_haid, tanggal_boleh_haid, tanggal_genap_9_hijriyah
from stats import perkiraan_haid_berikutnya, rata_lama_haid, ringkas_siklus

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.pool import NullPool
from sqlalchemy import Column, String, Integer, Boolean, JSON, ForeignKey, select, update, delete, inspect, text

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# PostgreSQL
DATABASE_URL = os.environ.get('DATABASE_URL', "postgresql+asyncpg://postgres:postgres@localhost:5432/muslimah_cycle_db")
# Vercel menjalankan backend sebagai fungsi serverless: koneksi tidak boleh disimpan antar request.
opsi_pool = {"poolclass": NullPool} if os.environ.get("VERCEL") else {"pool_pre_ping": True}
engine = create_async_engine(DATABASE_URL, echo=False, **opsi_pool)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
Base = declarative_base()

# JWT config
JWT_SECRET = os.environ['JWT_SECRET']
JWT_ALGORITHM = os.environ.get('JWT_ALGORITHM', 'HS256')
JWT_EXPIRE_DAYS = int(os.environ.get('JWT_EXPIRE_DAYS', '30'))

app = FastAPI(title="Muslimah Cycle API")
api_router = APIRouter(prefix="/api")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")

# ============================================================
# FIQH CONSTANTS (Madzhab Syafi'i). Batas hukum lainnya ada di fiqh/constants.py.
# ============================================================
DEFAULT_KEBIASAAN_HAID = 7  # hari (fallback)


# ============================================================
# DATABASE MODELS (SQLAlchemy)
# ============================================================
class UserDB(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=False)
    birth_date = Column(String, nullable=True)
    kebiasaan_haid_hari = Column(Integer, default=DEFAULT_KEBIASAAN_HAID)
    previous_haid_periods = Column(JSON, default=list)
    hashed_password = Column(String, nullable=False)
    has_history = Column(Boolean, default=False)
    created_at = Column(String, nullable=False)
    ingatan_adat = Column(JSON, nullable=True)  # lihat IngatanAdat; NULL = ingat semua

    logs = relationship("BloodLogDB", back_populates="user", cascade="all, delete-orphan")


class BloodLogDB(Base):
    __tablename__ = "blood_logs"
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    start_time = Column(String, nullable=False)
    end_time = Column(String, nullable=True)
    color = Column(String, nullable=False)
    event_type = Column(String, nullable=False)
    note = Column(String, nullable=True)
    created_at = Column(String, nullable=False)

    user = relationship("UserDB", back_populates="logs")


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


def user_to_dict(user: UserDB) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "birth_date": user.birth_date,
        "kebiasaan_haid_hari": user.kebiasaan_haid_hari,
        "previous_haid_periods": user.previous_haid_periods or [],
        "hashed_password": user.hashed_password,
        "has_history": user.has_history,
        "created_at": user.created_at,
        "ingatan_adat": getattr(user, "ingatan_adat", None),
    }


def log_to_dict(log: BloodLogDB) -> dict:
    return {
        "id": log.id,
        "user_id": log.user_id,
        "start_time": log.start_time,
        "end_time": log.end_time,
        "color": log.color,
        "event_type": log.event_type,
        "note": log.note,
        "created_at": log.created_at
    }

# ============================================================
# MODELS (Pydantic)
# ============================================================
class PreviousHaidPeriod(BaseModel):
    start: str  # YYYY-MM-DD
    end: str    # YYYY-MM-DD


# Batas masukan yang masuk akal; di luar ini hampir pasti salah ketik (dan /simulate terbuka).
MIN_TAHUN, MAX_TAHUN = 1900, 2100
MAX_RENTANG = timedelta(days=2 * 366)  # satu catatan, dan seluruh kasus simulasi


def _waktu(nilai: str) -> datetime:
    try:
        dt = parse_dt(nilai)
    except (ValueError, TypeError, AttributeError, OverflowError):
        raise ValueError(f"Waktu tidak terbaca: {nilai!r}")
    if not MIN_TAHUN <= dt.year <= MAX_TAHUN:
        raise ValueError(f"Tahun harus {MIN_TAHUN}-{MAX_TAHUN}: {nilai!r}")
    return dt


class RentangWaktu(BaseModel):
    """Menolak waktu yang tidak terbaca atau mustahil, end_time sebelum start_time,
    dan catatan lebih dari dua tahun."""

    @model_validator(mode="after")
    def _cek_rentang(self):
        start = getattr(self, "start_time", None)
        end = getattr(self, "end_time", None)
        start_dt = _waktu(start) if start is not None else None
        end_dt = _waktu(end) if end is not None else None
        if start_dt and end_dt and end_dt < start_dt:
            raise ValueError("end_time tidak boleh sebelum start_time")
        if start_dt and end_dt and end_dt - start_dt > MAX_RENTANG:
            raise ValueError("Satu catatan tidak boleh lebih dari dua tahun")
        return self


MAX_DAUR_HARI = 366


class IngatanAdat(BaseModel):
    """Apa yang diingat mustahadhah tentang kebiasaan haidnya (field `Profil`, lihat fiqh/ihtiyath.py).

    Isian boleh belum lengkap (engine melaporkannya di `data_kurang`), tetapi nilai yang
    diisi harus mungkin: di luar batas atau saling bertentangan ditolak dengan 422.
    """
    ingatan: StrictStr = "ingat_semua"
    daur_mulai: Optional[StrictStr] = None  # YYYY-MM-DD: hari ke-1 suatu daur
    daur_hari: Optional[StrictInt] = Field(None, ge=MIN_DAUR_HARI, le=MAX_DAUR_HARI)  # haid + suci
    jendela: Optional[Tuple[StrictInt, StrictInt]] = None  # hari daur (inklusif) tempat haid
    qadr_hari: Optional[StrictInt] = Field(None, ge=1, le=MAX_HAID_HARI)
    hari_mulai: Optional[StrictInt] = Field(None, ge=1, le=MAX_DAUR_HARI)

    @model_validator(mode="after")
    def _cek_ingatan(self):
        if self.ingatan not in INGATAN:
            raise ValueError(f"ingatan harus salah satu dari: {', '.join(INGATAN)}")
        if self.daur_mulai is not None:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", self.daur_mulai):
                raise ValueError("daur_mulai harus tanggal YYYY-MM-DD")
            try:
                tgl = date.fromisoformat(self.daur_mulai)
            except ValueError:
                raise ValueError(f"daur_mulai bukan tanggal yang ada: {self.daur_mulai!r}")
            if not MIN_TAHUN <= tgl.year <= MAX_TAHUN:
                raise ValueError(f"Tahun daur_mulai harus {MIN_TAHUN}-{MAX_TAHUN}")
        daur, q = self.daur_hari, self.qadr_hari
        if self.hari_mulai is not None and daur is not None and self.hari_mulai > daur:
            raise ValueError("hari_mulai tidak boleh melebihi panjang daur")
        if q is not None and daur is not None and q + MIN_SUCI_HARI > daur:
            raise ValueError(f"Panjang daur harus sedikitnya lama haid + {MIN_SUCI_HARI} hari suci")
        if self.jendela is not None:
            a, b = self.jendela
            if not 1 <= a <= b:
                raise ValueError("jendela harus [hari awal, hari akhir] dengan 1 <= awal <= akhir")
            if daur is not None and b > daur:
                raise ValueError("jendela tidak boleh melewati akhir daur")
            if q is not None and b - a + 1 < q:
                raise ValueError("jendela harus sedikitnya selama lama haid")
        self.ke_profil()  # Profil memeriksa ingatan sekali lagi
        return self

    def ke_profil(self) -> dict:
        """Argumen kata kunci untuk `Profil`."""
        return {
            "ingatan": self.ingatan,
            "daur_mulai": date.fromisoformat(self.daur_mulai) if self.daur_mulai else None,
            "daur_hari": self.daur_hari,
            "jendela": tuple(self.jendela) if self.jendela else None,
            "qadr_hari": self.qadr_hari,
            "hari_mulai": self.hari_mulai,
        }


def ingatan_tersimpan(user: dict) -> IngatanAdat:
    """Ingatan adat dari kolom JSON; kosong atau rusak dibaca sebagai ingat semua."""
    try:
        return IngatanAdat.model_validate(user.get("ingatan_adat") or {})
    except ValidationError:
        logging.getLogger(__name__).warning("ingatan_adat tersimpan tidak sah, dibaca sebagai bawaan")
        return IngatanAdat()


class UserRegister(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    birth_date: Optional[str] = None  # ISO date string (masehi)
    kebiasaan_haid_hari: int = Field(DEFAULT_KEBIASAAN_HAID, ge=1, le=MAX_HAID_HARI)
    previous_haid_periods: Optional[List[PreviousHaidPeriod]] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str
    birth_date: Optional[str] = None
    kebiasaan_haid_hari: int = DEFAULT_KEBIASAAN_HAID
    has_history: bool = False
    previous_haid_periods: List[PreviousHaidPeriod] = []
    created_at: str
    ingatan_adat: IngatanAdat = IngatanAdat()


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class BloodLogCreate(RentangWaktu):
    start_time: str  # ISO datetime
    end_time: Optional[str] = None  # None = darah masih keluar
    color: Literal["black", "dark_red", "brown", "yellow", "spotting"]
    event_type: Literal["haid", "melahirkan", "keguguran"] = "haid"
    note: Optional[str] = None


class BloodLogUpdate(RentangWaktu):  # start_time tersimpan dibandingkan di update_log
    end_time: Optional[str] = None
    color: Optional[Literal["black", "dark_red", "brown", "yellow", "spotting"]] = None
    note: Optional[str] = None


class BloodLog(BaseModel):
    id: str
    user_id: str
    start_time: str
    end_time: Optional[str] = None
    color: str
    event_type: str
    note: Optional[str] = None
    created_at: str


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    birth_date: Optional[str] = None
    kebiasaan_haid_hari: Optional[int] = Field(None, ge=1, le=MAX_HAID_HARI)
    previous_haid_periods: Optional[List[PreviousHaidPeriod]] = None
    ingatan_adat: Optional[IngatanAdat] = None  # tidak dikirim = tidak diubah; dikirim = diganti utuh


class SimulationLogItem(RentangWaktu):
    start_time: str
    end_time: Optional[str] = None
    color: Literal["black", "dark_red", "brown", "yellow", "spotting"] = "dark_red"
    event_type: Literal["haid", "melahirkan", "keguguran"] = "haid"


# Zona waktu pengguna dalam menit dari UTC (UTC-12 sampai UTC+14).
MIN_TZ_MENIT, MAX_TZ_MENIT = -720, 840


MAX_LOG_SIMULASI = 200  # /simulate terbuka tanpa login dan biayanya kuadratik


class SimulationRequest(IngatanAdat):
    logs: List[SimulationLogItem] = Field(max_length=MAX_LOG_SIMULASI)
    has_history: bool = True
    kebiasaan_haid_hari: int = Field(DEFAULT_KEBIASAAN_HAID, ge=1, le=MAX_HAID_HARI)
    birth_date: Optional[str] = None
    tz_offset_menit: int = Field(0, ge=MIN_TZ_MENIT, le=MAX_TZ_MENIT)

    @model_validator(mode="after")
    def _cek_total_rentang(self):
        if self.logs:
            now = datetime.now(timezone.utc)
            awal = min(parse_dt(l.start_time) for l in self.logs)
            akhir = max(parse_dt(l.end_time) if l.end_time else max(now, parse_dt(l.start_time)) for l in self.logs)
            if akhir - awal > MAX_RENTANG:
                raise ValueError("Seluruh kasus simulasi tidak boleh lebih dari dua tahun")
        return self


class HijriAgeCheckRequest(BaseModel):
    birth_date: str


# ============================================================
# AUTH HELPERS
# ============================================================
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def create_token(user_id: str) -> str:
    payload = {
        "sub": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(days=JWT_EXPIRE_DAYS),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


async def get_current_user(token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)) -> dict:
    cred_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token tidak valid",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise cred_exc
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Sesi sudah habis, silakan masuk lagi")
    except jwt.InvalidTokenError:
        raise cred_exc

    res = await db.execute(select(UserDB).where(UserDB.id == user_id))
    user_obj = res.scalars().first()
    if not user_obj:
        raise cred_exc
    return user_to_dict(user_obj)


def user_to_out(user: dict) -> UserOut:
    prev = user.get("previous_haid_periods") or []
    has_history = bool(user.get("has_history")) or bool(prev)
    return UserOut(
        id=user["id"],
        email=user["email"],
        full_name=user["full_name"],
        birth_date=user.get("birth_date"),
        kebiasaan_haid_hari=user.get("kebiasaan_haid_hari", DEFAULT_KEBIASAAN_HAID),
        has_history=has_history,
        previous_haid_periods=prev,
        created_at=user["created_at"],
        ingatan_adat=ingatan_tersimpan(user),
    )


# ============================================================
# FIQH ENGINE
# ============================================================
def parse_dt(s: str) -> datetime:
    """Parse ISO string to UTC datetime."""
    dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def to_iso(dt: datetime) -> str:
    return dt.isoformat()


def log_ke_episode(log: dict) -> Episode:
    return Episode(
        id=log["id"],
        start=parse_dt(log["start_time"]),
        end=parse_dt(log["end_time"]) if log.get("end_time") else None,
        color=log["color"],
        event_type=log["event_type"],
    )


def user_ke_profil(user: dict, tz_offset_menit: int = 0) -> Profil:
    birth_date = tanggal_lahir(user.get("birth_date"))
    tz = timezone(timedelta(minutes=tz_offset_menit))
    riwayat = []
    for p in riwayat_cukup_usia(user):
        try:  # tanggal inklusif di zona pengguna -> [awal, akhir)
            awal = datetime.combine(date.fromisoformat(p["start"][:10]), datetime.min.time(), tz)
            akhir = datetime.combine(date.fromisoformat(p["end"][:10]), datetime.min.time(), tz) + timedelta(days=1)
        except (KeyError, TypeError, ValueError):
            continue
        riwayat.append((awal, akhir))
    return Profil(
        birth_date=birth_date,
        adat_haid_hari=user.get("kebiasaan_haid_hari", DEFAULT_KEBIASAAN_HAID),
        riwayat=tuple(riwayat),
        pernah_haid=bool(riwayat) or riwayat_dipercaya(user),
        tz_offset_menit=tz_offset_menit,
        **ingatan_tersimpan(user).ke_profil(),
    )


def tanggal_lahir(birth_date_str: Optional[str]) -> Optional[date]:
    try:
        return date.fromisoformat(birth_date_str.strip()[:10]) if birth_date_str else None
    except ValueError:
        return None


def is_eligible_haid(birth_date_str: Optional[str], at: datetime) -> bool:
    """Cek usia minimal haid; True bila tanggal lahir tidak diisi (lihat fiqh/usia.py)."""
    return not sebelum_usia_haid(tanggal_lahir(birth_date_str), at.date())


def riwayat_cukup_usia(user: dict) -> list:
    """Isian manual haid lalu sejak usia minimal haid: yang seluruhnya sebelum batas dibuang,
    yang melintasinya dipotong mulai tanggal boleh haid."""
    lahir = tanggal_lahir(user.get("birth_date"))
    hasil = []
    for p in user.get("previous_haid_periods") or []:
        try:
            awal, akhir = date.fromisoformat(p["start"][:10]), date.fromisoformat(p["end"][:10])
        except (KeyError, TypeError, ValueError):
            hasil.append(p)  # isian rusak dilewati oleh pembacanya
            continue
        if not sebelum_usia_haid(lahir, awal):
            hasil.append(p)
        elif not sebelum_usia_haid(lahir, akhir):
            hasil.append({**p, "start": tanggal_boleh_haid(lahir).isoformat()})
    return hasil


def riwayat_dipercaya(user: dict) -> bool:
    """has_history, kecuali yang berasal dari isian manual yang seluruhnya sebelum usia haid."""
    return bool(user.get("has_history", False)) and (
        not user.get("previous_haid_periods") or bool(riwayat_cukup_usia(user))
    )


def analyze_cycle(
    logs: List[dict], user: dict, now: Optional[datetime] = None, saat: Optional[datetime] = None,
    tz_offset_menit: int = 0,
) -> dict:
    """
    Engine utama: terima daftar log darah (urut by start_time asc),
    kembalikan analisis status saat ini + breakdown per-periode.
    `saat` = waktu yang dinilai statusnya, bila berbeda dari `now`.
    `days` = satu status per tanggal di zona `tz_offset_menit`.
    """
    if now is None:
        now = datetime.now(timezone.utc)

    # Riwayat manual (previous_haid_periods) untuk statistik dan perkiraan
    riwayat = []
    for p in riwayat_cukup_usia(user):
        try:
            riwayat.append((
                datetime.fromisoformat(p["start"]).replace(tzinfo=timezone.utc),
                datetime.fromisoformat(p["end"]).replace(tzinfo=timezone.utc),
            ))
        except Exception:
            pass
    cadangan = user.get("kebiasaan_haid_hari", DEFAULT_KEBIASAAN_HAID)

    if not logs:
        avg, jumlah = rata_lama_haid([], riwayat_cukup_usia(user), cadangan)
        next_est = perkiraan_haid_berikutnya([], riwayat, now)
        return {
            "current_status": "SUCI",
            "current_event_id": None,
            "ibadah": {"shalat": "wajib", "puasa": "wajib"},
            "instruksi": "Belum ada catatan darah. Anda dalam keadaan suci.",
            "next_haid_estimate": to_iso(next_est) if next_est else None,
            "periods": [],
            "days": [],
            "stats": {"avg_haid_days": round(avg, 1), "total_cycles": jumlah},
            "data_kurang": [],
        }

    hasil = evaluate([log_ke_episode(l) for l in logs], user_ke_profil(user, tz_offset_menit), now)
    periods = [
        {
            "start": to_iso(s.start),
            "end": to_iso(s.end),
            "classification": s.status.value,
            "type": s.type,
            "event_id": s.event_id,
        }
        for s in hasil.segmen
    ]

    # Determine current status from latest period
    saat = saat or now
    current_status = "SUCI"
    current_event_id = None
    current_period_end = None
    current_bersuci = None

    # Bila beberapa segmen memuat saat ini (misalnya catatan lama yang tidak dihentikan),
    # pilih dengan urutan yang sama seperti `days`, agar Beranda tidak berbeda dari kalender.
    memuat = [(p, seg) for p, seg in zip(periods, hasil.segmen)
              if parse_dt(p["start"]) <= saat <= parse_dt(p["end"])]
    if memuat:
        p, seg = min(memuat, key=lambda x: (PRIORITAS.index(x[1].status), x[1].bersuci != Bersuci.MANDI))
        current_status = p["classification"]
        current_event_id = p.get("event_id")
        current_period_end = parse_dt(p["end"])
        current_bersuci = seg.bersuci.value

    # Ibadah & instruksi
    ibadah, instruksi = get_ibadah_instruksi(current_status, current_period_end, now, current_bersuci)
    if current_status == "SUCI":
        sesudah = instruksi_sesudah_darah(periods, saat)
        if sesudah:
            instruksi = sesudah

    # Perkiraan dari log dibandingkan dengan jam sistem (bisa beda dari `now` di /simulate),
    # cadangan riwayat dibandingkan dengan `now`.
    next_haid = (
        perkiraan_haid_berikutnya(hasil.segmen, [], datetime.now(timezone.utc))
        or perkiraan_haid_berikutnya([], riwayat, now)
    )
    # Hitungan yang sama dengan /api/stats: hanya haid terlihat, isian manual yang
    # bertumpuk dengan log dihitung sekali.
    avg_haid, jumlah = rata_lama_haid(periods, riwayat_cukup_usia(user), cadangan)

    return {
        "current_status": current_status,
        "current_event_id": current_event_id,
        "ibadah": ibadah,
        "instruksi": instruksi,
        "next_haid_estimate": to_iso(next_haid) if next_haid else None,
        "periods": periods,
        "days": [
            {"date": h.tanggal.isoformat(), "status": h.status.value, "bersuci": h.bersuci.value, "rule_id": h.rule_id,
             "keterangan": keterangan_hari(h.status.value, h.bersuci.value)}
            for h in hasil.hari
        ],
        "stats": {
            "avg_haid_days": round(avg_haid, 1),
            "total_cycles": jumlah,
        },
        "data_kurang": hasil.data_kurang,
    }


# Hari ragu (mungkin haid, mungkin suci) bagi yang lupa kebiasaannya: seperti suci dalam
# ibadah, seperti haid dalam hal lain (Mughni 1/292).
RAGU_DASAR = (
    "Hari ragu: mungkin haid, mungkin suci, karena kebiasaan haid tidak diingat. Tetap wajib shalat "
    "fardhu dan puasa Ramadhan, tetapi seperti orang haid: jauhi jima' dan bersenang-senang antara "
    "pusar dan lutut, jangan menyentuh mushaf, membaca Al-Qur'an di luar shalat, atau berdiam di masjid."
)
RAGU_MANDI = (
    " Mandi sebelum setiap shalat fardhu sesudah masuk waktunya, karena haid mungkin baru berhenti; "
    "di waktu bersih di sela darah cukup mandi sekali saat bersih dimulai."
)
RAGU_WUDHU = " Cukup wudhu setiap masuk waktu shalat; bersihkan area dan pakai pembalut."
MANDI_SEKALI = (
    " Hari ini mandi sekali (haid mungkin baru berhenti), lalu wudhu setiap masuk waktu shalat "
    "selama darah masih keluar."
)


def instruksi_sesudah_darah(periods: list[dict], saat: datetime) -> Optional[str]:
    """Suci sesudah darah berhenti: ingatkan mandi bila belum.

    Segmen yang berakhir paling akhir haid atau nifas: mandi wajib (seperti instruksi_lampau).
    Siklus terakhir memuat hari ragu: haid mungkin baru berhenti, mandi sekali.
    Berlaku sampai 15 hari sesudah darah berhenti; sesudah itu dianggap sudah tahu.
    None bila tidak ada keduanya (teks suci biasa).
    """
    selesai = [p for p in periods if parse_dt(p["end"]) <= saat]
    if not selesai:
        return None
    akhir = max(parse_dt(p["end"]) for p in selesai)
    if saat - akhir >= timedelta(days=MIN_SUCI_HARI):
        return None
    # Bila beberapa segmen berakhir bersamaan, haid/nifas didahulukan (urutan PRIORITAS).
    terakhir = min((p for p in selesai if parse_dt(p["end"]) == akhir),
                   key=lambda p: [s.value for s in PRIORITAS].index(p["classification"]))
    if terakhir["classification"] in ("HAID", "NIFAS"):
        nama = terakhir["classification"].lower()
        return (f"Anda dalam keadaan suci: wajib shalat dan puasa. Bila Anda belum mandi sejak {nama}nya "
                "selesai, wajib mandi wajib lalu kembali shalat dan puasa." + MENUNGGU_USTADZAH)
    jenis = {p["classification"] for p in periods if p["event_id"] == terakhir["event_id"]}
    if "RAGU" in jenis:
        return ("Anda dalam keadaan suci: wajib shalat dan puasa. Darah berhenti sesudah hari ragu, jadi haid "
                "mungkin baru berhenti: bila Anda belum mandi sejak darah berhenti, segera mandi sekali lalu "
                "shalat. Sesudah itu tidak perlu mandi lagi selama darah tidak keluar." + MENUNGGU_USTADZAH)
    return None


# Hukum satu tanggal (status, cara bersuci); ditampilkan apa adanya oleh aplikasi.
LARANGAN_RAGU = (
    "Seperti orang haid: haram jima' dan bersenang-senang antara pusar dan lutut, menyentuh dan membawa "
    "mushaf, membaca Al-Qur'an di luar shalat, dan berdiam di masjid."
)


def keterangan_hari(status: str, bersuci: str) -> str:
    if status in ("HAID", "NIFAS"):
        nama = status.lower()
        teks = (f"Dihukumi {nama}: tidak shalat dan tidak puasa (puasa Ramadhan diqadha, shalat tidak). Haram "
                f"jima' dan bersenang-senang antara pusar dan lutut. Sesudah {nama} selesai, mandi wajib.")
    elif status == "RAGU":
        teks = ("Hari ragu: mungkin haid, mungkin suci. Shalat fardhu dan puasa Ramadhan tetap wajib (puasanya "
                "perlu diqadha dengan cara tertentu; tanyakan kepada guru). " + LARANGAN_RAGU)
        if bersuci == "mandi":
            teks += (" Selama darah keluar, mandi sebelum setiap shalat fardhu sesudah masuk waktunya, karena haid "
                     "mungkin baru berhenti. Di waktu bersih di sela darah, tidak mandi tiap shalat: cukup sekali "
                     "saat bersih dimulai, lalu wudhu.")
        else:
            teks += (" Cukup wudhu setiap shalat fardhu sesudah membersihkan darah dan memakai pembalut, karena "
                     "haid tidak mungkin berhenti hari ini.")
    elif status == "ISTIHADHOH":
        teks = "Istihadhoh (darah penyakit): shalat dan puasa wajib."
        if bersuci == "mandi":
            teks += (" Mandi sekali hari ini karena haid mungkin baru berhenti, lalu wudhu setiap shalat fardhu "
                     "selama darah keluar.")
        else:
            teks += " Wudhu setiap shalat fardhu sesudah membersihkan darah dan memakai pembalut."
    else:
        teks = "Suci: shalat dan puasa wajib."
        if bersuci == "mandi":
            teks += " Mandi sekali hari ini karena haid mungkin baru berhenti (bila belum)."
    return teks + MENUNGGU_USTADZAH


def get_ibadah_instruksi(status_now: str, period_end: Optional[datetime], now: datetime,
                         bersuci: Optional[str] = None):
    if status_now == "HAID":
        return (
            {"shalat": "haram", "puasa": "haram"},
            "Sedang dalam masa haid. Haram shalat & puasa. Jika darah berhenti, segera mandi wajib lalu boleh kembali beribadah."
        )
    if status_now == "NIFAS":
        return (
            {"shalat": "haram", "puasa": "haram"},
            "Sedang dalam masa nifas. Haram shalat & puasa hingga darah berhenti (maksimal 60 hari). Setelah suci, mandi wajib."
        )
    if status_now == "RAGU":
        return (
            {"shalat": "wajib", "puasa": "wajib"},
            RAGU_DASAR + (RAGU_MANDI if bersuci == "mandi" else RAGU_WUDHU) + MENUNGGU_USTADZAH,
        )
    if status_now == "ISTIHADHOH":
        if bersuci == "mandi":  # hari pertama yakin suci sesudah waktu yang mungkin haid
            return (
                {"shalat": "wajib", "puasa": "wajib"},
                "Darah istihadhoh (darah penyakit). Tetap wajib shalat & puasa." + MANDI_SEKALI + MENUNGGU_USTADZAH,
            )
        return (
            {"shalat": "wajib", "puasa": "wajib"},
            "Darah istihadhoh (darah penyakit). Tetap wajib shalat & puasa. Wudhu setiap masuk waktu shalat, bersihkan area, dan pakai pembalut."
        )
    if bersuci == "mandi":
        return (
            {"shalat": "wajib", "puasa": "wajib"},
            "Anda dalam keadaan suci. Wajib shalat & puasa. Hari ini mandi sekali karena haid mungkin "
            "baru berhenti." + MENUNGGU_USTADZAH,
        )
    return (
        {"shalat": "wajib", "puasa": "wajib"},
        "Anda sedang dalam keadaan suci. Wajib menunaikan shalat & puasa seperti biasa."
    )


# ============================================================
# ROUTES - AUTH
# ============================================================
@api_router.get("/")
async def root():
    return {"message": "Muslimah Cycle API - Aplikasi Hitung & Analisa Darah Wanita (Fikih Syafi'i) [PostgreSQL]"}


@api_router.post("/auth/register", response_model=TokenOut, status_code=201)
async def register(data: UserRegister, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(UserDB).where(UserDB.email == data.email.lower()))
    existing = res.scalars().first()
    if existing:
        raise HTTPException(status_code=409, detail="Email sudah terdaftar")
    if len(data.password) < 6:
        raise HTTPException(status_code=422, detail="Password minimal 6 karakter")

    user_id = str(uuid.uuid4())
    prev_periods = [p.dict() if hasattr(p, "dict") else p for p in (data.previous_haid_periods or [])]
    
    new_user = UserDB(
        id=user_id,
        email=data.email.lower(),
        full_name=data.full_name,
        birth_date=data.birth_date,
        kebiasaan_haid_hari=data.kebiasaan_haid_hari,
        previous_haid_periods=prev_periods,
        hashed_password=hash_password(data.password),
        has_history=bool(prev_periods),
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    db.add(new_user)
    await db.commit()

    token = create_token(user_id)
    return TokenOut(access_token=token, user=user_to_out(user_to_dict(new_user)))


@api_router.post("/auth/login", response_model=TokenOut)
async def login(data: UserLogin, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(UserDB).where(UserDB.email == data.email.lower()))
    user_obj = res.scalars().first()
    
    if not user_obj or not verify_password(data.password, user_obj.hashed_password):
        raise HTTPException(status_code=401, detail="Email atau password salah")

    token = create_token(user_obj.id)
    return TokenOut(access_token=token, user=user_to_out(user_to_dict(user_obj)))


@api_router.get("/auth/me", response_model=UserOut)
async def get_me(current=Depends(get_current_user)):
    return user_to_out(current)


@api_router.put("/auth/profile", response_model=UserOut)
async def update_profile(data: UserProfileUpdate, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    update_data = {k: v for k, v in data.dict().items() if v is not None}
    
    if "previous_haid_periods" in update_data:
        update_data["previous_haid_periods"] = [
            p.dict() if hasattr(p, "dict") else p for p in update_data["previous_haid_periods"]
        ]
        baru = {**current, **update_data}
        update_data["has_history"] = bool(riwayat_cukup_usia(baru)) or riwayat_dipercaya(
            {**current, "birth_date": baru.get("birth_date")}
        )
        
    if "ingatan_adat" in update_data:  # utuh, sudah diperiksa; tidak dikirim = tidak diubah
        update_data["ingatan_adat"] = data.ingatan_adat.model_dump(mode="json")

    if update_data:
        await db.execute(update(UserDB).where(UserDB.id == current["id"]).values(**update_data))
        await db.commit()
        
    res = await db.execute(select(UserDB).where(UserDB.id == current["id"]))
    updated_user = res.scalars().first()
    return user_to_out(user_to_dict(updated_user))


# ============================================================
# ROUTES - BLOOD LOG
# ============================================================
@api_router.post("/logs", response_model=BloodLog, status_code=201)
async def create_log(data: BloodLogCreate, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if data.event_type == "haid":
        start_dt = parse_dt(data.start_time)
        if not is_eligible_haid(current.get("birth_date"), start_dt):
            raise HTTPException(
                status_code=422,
                detail="Belum mencapai usia minimal haid (9 tahun Hijriyah kurang tidak sampai 16 hari). Darah dihukumi istihadhoh/penyakit."
            )

    log_id = str(uuid.uuid4())
    new_log = BloodLogDB(
        id=log_id,
        user_id=current["id"],
        start_time=data.start_time,
        end_time=data.end_time,
        color=data.color,
        event_type=data.event_type,
        note=data.note,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    db.add(new_log)
    await db.commit()
    
    return BloodLog(**log_to_dict(new_log))


@api_router.get("/logs", response_model=List[BloodLog])
async def list_logs(current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(BloodLogDB).where(BloodLogDB.user_id == current["id"]).order_by(BloodLogDB.start_time.desc()))
    logs = res.scalars().all()
    return [BloodLog(**log_to_dict(l)) for l in logs]


@api_router.put("/logs/{log_id}", response_model=BloodLog)
async def update_log(log_id: str, data: BloodLogUpdate, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(BloodLogDB).where(BloodLogDB.id == log_id, BloodLogDB.user_id == current["id"]))
    log_obj = res.scalars().first()
    
    if not log_obj:
        raise HTTPException(status_code=404, detail="Catatan tidak ditemukan")
        
    if data.end_time is not None and parse_dt(data.end_time) < parse_dt(log_obj.start_time):
        raise HTTPException(status_code=422, detail="end_time tidak boleh sebelum start_time")

    update_data = {k: v for k, v in data.dict().items() if v is not None}
    if update_data:
        await db.execute(update(BloodLogDB).where(BloodLogDB.id == log_id).values(**update_data))
        await db.commit()
        await db.refresh(log_obj)
        
    return BloodLog(**log_to_dict(log_obj))


@api_router.delete("/logs/{log_id}")
async def delete_log(log_id: str, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    res = await db.execute(delete(BloodLogDB).where(BloodLogDB.id == log_id, BloodLogDB.user_id == current["id"]))
    await db.commit()
    if res.rowcount == 0:
        raise HTTPException(status_code=404, detail="Catatan tidak ditemukan")
    return {"ok": True}


@api_router.post("/logs/{log_id}/stop", response_model=BloodLog)
async def stop_bleeding(log_id: str, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Tandai darah berhenti saat ini."""
    res = await db.execute(select(BloodLogDB).where(BloodLogDB.id == log_id, BloodLogDB.user_id == current["id"]))
    log_obj = res.scalars().first()
    if not log_obj:
        raise HTTPException(status_code=404, detail="Catatan tidak ditemukan")
        
    log_obj.end_time = datetime.now(timezone.utc).isoformat()
    await db.commit()
    await db.refresh(log_obj)
    
    return BloodLog(**log_to_dict(log_obj))


# ============================================================
# ROUTES - ANALYSIS
# ============================================================
@api_router.get("/analyze")
async def analyze(
    tz_offset_menit: int = Query(0, ge=MIN_TZ_MENIT, le=MAX_TZ_MENIT),
    current=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(BloodLogDB).where(BloodLogDB.user_id == current["id"]).order_by(BloodLogDB.start_time.asc()))
    logs_objs = res.scalars().all()
    logs_dicts = [log_to_dict(l) for l in logs_objs]
    
    # has_history hanya yang dinyatakan pengguna; haid dari log sudah dihitung engine sendiri,
    # dan menyimpannya di sini membuat hasil berubah pada pemanggilan kedua.
    return analyze_cycle(logs_dicts, current, tz_offset_menit=tz_offset_menit)


@api_router.get("/stats")
async def statistik(
    tz_offset_menit: int = Query(0, ge=MIN_TZ_MENIT, le=MAX_TZ_MENIT),
    current=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(BloodLogDB).where(BloodLogDB.user_id == current["id"]).order_by(BloodLogDB.start_time.asc()))
    hasil = analyze_cycle([log_to_dict(l) for l in res.scalars().all()], current, tz_offset_menit=tz_offset_menit)
    return ringkas_siklus(hasil["periods"], riwayat_cukup_usia(current), tz_offset_menit)


@api_router.post("/simulate")
async def simulate(data: SimulationRequest):
    logs_dicts = []
    for idx, l in enumerate(data.logs):
        logs_dicts.append({
            "id": f"sim_{idx + 1}",
            "user_id": "sim_user",
            "start_time": l.start_time,
            "end_time": l.end_time,
            "color": l.color,
            "event_type": l.event_type,
            "note": "simulasi",
            "created_at": l.start_time,
        })

    user_context = {
        "id": "sim_user",
        "email": "sim@local",
        "full_name": "Simulasi User",
        "birth_date": data.birth_date,
        "kebiasaan_haid_hari": data.kebiasaan_haid_hari,
        "has_history": data.has_history,
        "previous_haid_periods": [],
        "ingatan_adat": IngatanAdat.model_validate(
            data.model_dump(include=set(IngatanAdat.model_fields))).model_dump(mode="json"),
    }

    now = datetime.now(timezone.utc)
    saat = None
    if logs_dicts:
        max_dt = max(
            parse_dt(l["end_time"]) if l.get("end_time") else parse_dt(l["start_time"])
            for l in logs_dicts
        )
        now = max(now, max_dt)
        # Kasus yang darahnya sudah berhenti dinilai pada saat terakhir darah, bukan hari ini.
        terakhir = max(logs_dicts, key=lambda l: (parse_dt(l["start_time"]), not l.get("end_time")))
        if terakhir.get("end_time"):
            saat = max_dt - timedelta(seconds=1)  # segmen [start, end)

    result = analyze_cycle(logs_dicts, user_context, now=now, saat=saat, tz_offset_menit=data.tz_offset_menit)
    if saat is not None:
        result["instruksi"] = instruksi_lampau(result["current_status"], result["periods"])

    explanations = []
    for p in result.get("periods", []):
        p_type = p.get("type", "")
        p_class = p.get("classification", "")
        if p_class == "HAID":
            if p_type == "mumayyizah_haid":
                explanations.append(
                    "Darah kuat (warna terkuat dalam siklus ini) dihukumi Haid pada wanita Mustahadhah Mumayyizah karena memenuhi syarat tamyiz (mencapai 24 jam dan tidak melebihi 15 hari)."
                )
            elif p_type == "mutadah":
                explanations.append(
                    "Darah melewati 15 hari (atau nifas melewati 60 hari): rentang ini dihukumi Haid karena dikembalikan ke kebiasaan (adat) Mu'tadah, "
                    "yaitu lama haid terakhirnya, dan berulang setiap daur selama darah terus keluar." + MENUNGGU_USTADZAH
                )
            elif p_type == "mubtadaah":
                explanations.append(
                    "Darah melewati 15 hari (atau nifas melewati 60 hari): rentang ini dihukumi Haid karena Mubtada'ah dikembalikan ke sehari semalam, "
                    "berulang setiap 30 hari selama darah terus keluar." + MENUNGGU_USTADZAH
                )
            elif p_type == "daur_sembuh":
                explanations.append(
                    "Darah panjang (melewati 15 hari, atau nifas melewati 60 hari) berhenti di daur ini sebelum lewat 15 hari dari awal daur, "
                    "sehingga seluruh darah daur ini dihukumi Haid, bukan hanya sepanjang kebiasaan." + MENUNGGU_USTADZAH
                )
            elif p_type == "haid_selesai":
                explanations.append(
                    "Dihukumi Haid karena total durasi darah mencapai batas minimal 24 jam dan seluruh rentangnya tidak melebihi batas maksimal haid 15 hari menurut Madzhab Syafi'i (termasuk kaidah Qaul Sahab bila ada jeda bersih di sela-sela darah)."
                )
            elif p_type == "ihtiyath_haid":
                explanations.append(
                    "Dihukumi Haid karena waktu ini masuk setiap kemungkinan letak haid menurut kebiasaan yang "
                    "masih diingat (lama haid atau awalnya, serta panjang dan awal daurnya)." + MENUNGGU_USTADZAH
                )
            elif p_type == "haid_aktif":
                explanations.append(
                    "Darah yang masih berlangsung dan berada dalam rentang maksimal 15 hari dihukumi sebagai Haid aktif."
                )
            else:
                explanations.append("Dihukumi Haid berdasarkan ketentuan kaidah Fikih Syafi'i.")
        elif p_class == "ISTIHADHOH":
            if p_type == "belum_usia":
                explanations.append(
                    "Dihukumi Istihadhoh (darah penyakit) karena keluar sebelum usia minimal haid, "
                    "yaitu 9 tahun Hijriyah kurang tidak sampai 16 hari. Darah ini tidak dihitung sebagai haid; "
                    "darah yang berlanjut sesudah batas usia itu dinilai tersendiri."
                    + MENUNGGU_USTADZAH
                )
            elif p_type == "kurang_24jam":
                explanations.append(
                    "Dihukumi Istihadhoh (darah penyakit) karena total akumulasi keluarnya darah kurang dari 24 jam (batas minimal sahnya haid)."
                )
            elif p_type == "darah_lemah":
                explanations.append(
                    "Dihukumi Istihadhoh pada Mustahadhah Mumayyizah: darah ini lebih lemah daripada darah haid atau nifas, atau darah kuat susulan yang tidak memenuhi syarat tamyiz."
                )
            elif p_type == "sisa_suci":
                explanations.append(
                    "Dihukumi Istihadhoh karena datang sebelum suci 15 hari sempurna sejak haid sebelumnya berhenti."
                    + MENUNGGU_USTADZAH
                )
            elif p_type == "lewat_15hari":
                explanations.append(
                    "Dihukumi Istihadhoh karena masa pendarahan melampaui batas maksimal (15 hari untuk haid / 60 hari untuk nifas)."
                )
            elif p_type == "ihtiyath_suci":
                explanations.append(
                    "Dihukumi Istihadhoh karena waktu ini di luar setiap kemungkinan letak haid menurut "
                    "kebiasaan yang masih diingat: yakin suci, wudhu setiap shalat. Pada hari pertama yakin "
                    "suci sesudah waktu yang mungkin haid, mandi sekali." + MENUNGGU_USTADZAH
                )
            elif p_type == "nifas_lewat":
                explanations.append(
                    "Dihukumi Istihadhoh karena darah setelah melahirkan melewati 60 hari: darah di luar masa nifas "
                    "dan masa haid yang ditetapkan adalah istihadhoh, termasuk masa suci sesudah nifas."
                    + MENUNGGU_USTADZAH
                )
            else:
                explanations.append("Dihukumi Istihadhoh (darah penyakit). Tetap wajib menunaikan shalat dan puasa.")
        elif p_class == "RAGU":
            explanations.append(
                "Hari ragu (mungkin haid, mungkin suci): darah lewat 15 hari, tidak bisa dibedakan "
                "kuat-lemahnya, dan kebiasaan haid tidak diingat (seluruhnya atau sebagian). Ia berhati-hati "
                "(ihtiyath): tetap shalat fardhu dan puasa Ramadhan seperti orang suci, tetapi seperti orang "
                "haid dalam jima', menyentuh mushaf, membaca Al-Qur'an di luar shalat, dan berdiam di masjid. "
                "Pada hari ragu yang haidnya mungkin baru berhenti, ia mandi sebelum setiap shalat fardhu; "
                "selain itu cukup wudhu." + MENUNGGU_USTADZAH
            )
        elif p_class == "NIFAS":
            if p_type == "nifas_tamyiz":
                explanations.append(
                    "Darah setelah melahirkan melewati 60 hari, tetapi darah kuat yang keluar sejak darah pertama keluar tidak "
                    "lebih dari 60 hari: darah kuat itu dihukumi Nifas, darah lemah sesudahnya Istihadhoh."
                    + MENUNGGU_USTADZAH
                )
            elif p_type == "nifas_adat":
                explanations.append(
                    "Darah setelah melahirkan melewati 60 hari dan tidak bisa dibedakan kuat-lemahnya: nifas "
                    "dikembalikan ke lama nifas pada kelahiran sebelumnya." + MENUNGGU_USTADZAH
                )
            elif p_type == "nifas_sesaat":
                explanations.append(
                    "Darah setelah melahirkan melewati 60 hari, tidak bisa dibedakan kuat-lemahnya, dan belum "
                    "punya kebiasaan nifas: nifasnya hanya sesaat sejak darah pertama keluar." + MENUNGGU_USTADZAH
                )
            else:
                explanations.append(
                    "Dihukumi Nifas karena keluar pasca persalinan/keguguran dan masih dalam batas maksimal 60 hari."
                )

    result["fiqh_explanations"] = explanations
    return result


HUKUM_HARI_TERAKHIR = {
    "HAID": "darah itu dihukumi haid, sehingga saat itu haram shalat dan puasa.",
    "NIFAS": "darah itu dihukumi nifas, sehingga saat itu haram shalat dan puasa.",
    "ISTIHADHOH": "darah itu dihukumi istihadhoh (darah penyakit), sehingga saat itu tetap wajib shalat "
                  "dan puasa dengan berwudhu setiap masuk waktu shalat.",
    "SUCI": "Anda dihukumi suci, sehingga saat itu wajib shalat dan puasa.",
    "RAGU": "hari itu hari ragu (mungkin haid, mungkin suci), sehingga saat itu tetap wajib shalat dan "
            "puasa dengan berhati-hati, dan mandi sebelum setiap shalat fardhu bila haid mungkin baru berhenti."
            + MENUNGGU_USTADZAH,
}


def instruksi_lampau(status: str, periods: list[dict]) -> str:
    """Instruksi kasus yang darahnya sudah berhenti: keadaan hari terakhir darah, lalu
    apa yang dilakukan sekarang. Mandi wajib bila siklus terakhir memuat haid atau nifas,
    walaupun hari terakhirnya istihadhoh."""
    teks = "Keterangan ini menggambarkan keadaan pada hari terakhir darah: " + HUKUM_HARI_TERAKHIR.get(
        status, HUKUM_HARI_TERAKHIR["SUCI"]
    )
    if periods:
        # Siklus terakhir = segmen milik catatan yang sama dengan segmen yang berakhir paling akhir.
        terakhir = max(periods, key=lambda p: parse_dt(p["end"]))
        jenis = [j for j in ("HAID", "NIFAS") if any(
            p["event_id"] == terakhir["event_id"] and p["classification"] == j for p in periods
        )]
    else:
        jenis = []
    ragu = bool(periods) and any(
        p["event_id"] == terakhir["event_id"] and p["classification"] == "RAGU" for p in periods)
    if jenis:
        nama = "/".join(j.lower() for j in jenis)
        teks += (f" Bila darah sudah berhenti dan Anda belum mandi sejak {nama}nya selesai, "
                 "wajib mandi wajib lalu kembali shalat dan puasa.")
    elif ragu:  # haid mungkin berhenti bersama darah (Mughni 1/290-291)
        teks += (" Bila darah sudah berhenti, mandi sekali karena haid mungkin baru berhenti, "
                 "lalu shalat dan puasa." + MENUNGGU_USTADZAH)
    else:
        teks += " Bila darah sudah berhenti, tetap shalat dan puasa seperti biasa."
    return teks


# ============================================================
# HIJRI CALCULATION HELPERS & ENDPOINTS
# ============================================================
HIJRI_MONTHS_ID = [
    "",
    "Muharram",
    "Safar",
    "Rabi'ul Awwal",
    "Rabi'ul Akhir",
    "Jumadil Ula",
    "Jumadil Akhirah",
    "Rajab",
    "Sya'ban",
    "Ramadhan",
    "Syawwal",
    "Dzulqa'dah",
    "Dzulhijjah",
]

GRE_MONTHS_ID = [
    "",
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
]


def format_hijri_date(h: Hijri) -> dict:
    m_name = HIJRI_MONTHS_ID[h.month] if 1 <= h.month <= 12 else h.month_name()
    return {
        "year": h.year,
        "month": h.month,
        "day": h.day,
        "month_name": m_name,
        "formatted": f"{h.day} {m_name} {h.year} H",
        "iso": f"{h.year:04d}-{h.month:02d}-{h.day:02d}",
    }


def format_gregorian_date(d: date) -> dict:
    m_name = GRE_MONTHS_ID[d.month] if 1 <= d.month <= 12 else str(d.month)
    return {
        "year": d.year,
        "month": d.month,
        "day": d.day,
        "month_name": m_name,
        "formatted": f"{d.day} {m_name} {d.year}",
        "iso": d.isoformat(),
    }


def calculate_hijri_diff(h_start: Hijri, h_end: Hijri) -> tuple[int, int, int]:
    """Hitung selisih dalam tahun, bulan, hari kalender Hijriyah."""
    years = h_end.year - h_start.year
    months = h_end.month - h_start.month
    days = h_end.day - h_start.day

    if days < 0:
        prev_m = h_end.month - 1
        prev_y = h_end.year
        if prev_m == 0:
            prev_m = 12
            prev_y -= 1
        prev_len = Hijri(prev_y, prev_m, 1).month_length()
        days += prev_len
        months -= 1

    if months < 0:
        years -= 1
        months += 12

    return max(0, years), max(0, months), max(0, days)


def calculate_hijri_age_and_threshold(birth_date_str: str) -> dict:
    try:
        b_date = date.fromisoformat(birth_date_str.strip())
    except Exception:
        raise ValueError("Format tanggal lahir tidak valid. Gunakan format YYYY-MM-DD.")

    today = date.today()
    if b_date > today:
        raise ValueError("Tanggal lahir tidak boleh di masa depan.")

    try:
        g_birth = Gregorian(b_date.year, b_date.month, b_date.day)
        h_birth = g_birth.to_hijri()
    except Exception:
        raise ValueError("Tanggal lahir berada di luar rentang kalender Hijriyah yang didukung (1924 s/d 2077).")

    try:
        g_today = Gregorian(today.year, today.month, today.day)
        h_today = g_today.to_hijri()
    except Exception:
        raise ValueError("Gagal mengonversi tanggal hari ini ke kalender Hijriyah.")

    # 1. Usia Hijriyah saat ini
    age_y, age_m, age_d = calculate_hijri_diff(h_birth, h_today)
    total_days_lived = (today - b_date).days

    # 2. Genap 9 tahun Hijriyah
    g_9exact = tanggal_genap_9_hijriyah(b_date)
    h_9exact = Gregorian.fromdate(g_9exact).to_hijri()

    # 3. Batas minimal usia haid (fiqh/usia.py, sama dengan yang dipakai engine)
    threshold_masehi = tanggal_boleh_haid(b_date)
    threshold_hijri = Gregorian.fromdate(threshold_masehi).to_hijri()

    is_eligible = today >= threshold_masehi
    days_diff = (threshold_masehi - today).days

    countdown = None
    if not is_eligible:
        rem_y, rem_m, rem_d = calculate_hijri_diff(h_today, threshold_hijri)
        parts = []
        if rem_y > 0:
            parts.append(f"{rem_y} tahun")
        if rem_m > 0:
            parts.append(f"{rem_m} bulan")
        if rem_d > 0 or not parts:
            parts.append(f"{rem_d} hari")

        countdown = {
            "days": days_diff,
            "years": rem_y,
            "months": rem_m,
            "remaining_days": rem_d,
            "formatted": " ".join(parts),
        }

    if is_eligible:
        status_label = "Memenuhi Syarat Usia Minimal Haid"
        status_type = "eligible"
        fiqh_explanation = (
            "Alhamdulillah, perempuan ini telah mencapai batas usia minimal haid menurut Madzhab Syafi'i "
            "(yaitu genap 9 tahun Qamariyah/Hijriyah kurang tidak sampai 16 hari). "
            "Darah yang keluar sah dihukumi sebagai HAID apabila memenuhi syarat minimal 24 jam dan "
            "tidak melampaui batas maksimal 15 hari."
        )
    else:
        status_label = "Belum Mencapai Usia Minimal Haid"
        status_type = "not_eligible"
        fiqh_explanation = (
            "Belum mencapai batas usia minimal haid menurut Madzhab Syafi'i "
            "(yaitu genap 9 tahun Qamariyah/Hijriyah kurang tidak sampai 16 hari). "
            "Apabila keluar darah pada usia ini, darah tersebut TIDAK sah dihukumi haid, "
            "melainkan dihukumi sebagai darah penyakit/rusak (Fasad/Istihadhoh). "
            "Kewajiban ibadah shalat dan puasa tetap wajib ditunaikan."
        )

    return {
        "birth_date_gregorian": format_gregorian_date(b_date),
        "birth_date_hijri": format_hijri_date(h_birth),
        "current_date_gregorian": format_gregorian_date(today),
        "current_date_hijri": format_hijri_date(h_today),
        "age_hijri": {
            "years": age_y,
            "months": age_m,
            "days": age_d,
            "total_days": total_days_lived,
            "formatted": f"{age_y} tahun {age_m} bulan {age_d} hari",
        },
        "exact_9th_gregorian": format_gregorian_date(g_9exact),
        "exact_9th_hijri": format_hijri_date(h_9exact),
        "threshold_gregorian": format_gregorian_date(threshold_masehi),
        "threshold_hijri": format_hijri_date(threshold_hijri),
        "is_eligible": is_eligible,
        "status_label": status_label,
        "status_type": status_type,
        "countdown": countdown,
        "fiqh_explanation": fiqh_explanation,
    }


@api_router.post("/check-hijri-age")
async def check_hijri_age_endpoint(data: HijriAgeCheckRequest):
    try:
        return calculate_hijri_age_and_threshold(data.birth_date)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error checking hijri age: {e}")
        raise HTTPException(status_code=500, detail="Terjadi kesalahan saat memproses perhitungan kalender Hijriyah.")


# ============================================================
# APP SETUP
# ============================================================
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@app.on_event("startup")
async def init_db():
    async with engine.begin() as conn:
        # Untuk environment lokal/development, kita create tabel otomatis
        await conn.run_sync(Base.metadata.create_all)
        # create_all tidak mengubah tabel yang sudah ada.
        await conn.run_sync(tambah_kolom_baru)


def tambah_kolom_baru(conn) -> None:
    """Kolom yang ditambahkan sesudah tabel users dibuat; aman dijalankan berulang."""
    if conn.dialect.name == "postgresql":
        conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS ingatan_adat JSON"))
        return
    if "ingatan_adat" not in {c["name"] for c in inspect(conn).get_columns("users")}:
        conn.execute(text("ALTER TABLE users ADD COLUMN ingatan_adat JSON"))

@app.on_event("shutdown")
async def shutdown_db_client():
    await engine.dispose()
