"""
Muslimah Cycle - Aplikasi Hitung & Analisa Darah Wanita (Fikih Syafi'i)
Backend: FastAPI + PostgreSQL + SQLAlchemy + JWT Auth + Fiqh Engine
"""
from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
import uuid
import bcrypt
import jwt
from pathlib import Path
from pydantic import BaseModel, EmailStr
from typing import List, Optional, Literal
from datetime import datetime, date, timedelta, timezone
from hijridate import Hijri, Gregorian

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy import Column, String, Integer, Boolean, JSON, ForeignKey, select, update, delete

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# PostgreSQL
DATABASE_URL = os.environ.get('DATABASE_URL', "postgresql+asyncpg://postgres:postgres@localhost:5432/muslimah_cycle_db")
engine = create_async_engine(DATABASE_URL, echo=False)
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
# FIQH CONSTANTS (Madzhab Syafi'i)
# ============================================================
MIN_USIA_HAID_DAYS = 8 * 365 + 8 * 30 + 23  # ~8th 8m 23d masehi
MIN_HAID_HOURS = 24
MAX_HAID_DAYS = 15
MIN_SUCI_DAYS = 15
MAX_NIFAS_DAYS = 60
DEFAULT_KEBIASAAN_HAID = 7  # hari (fallback)

STRONG_COLORS = {"black", "dark_red"}  # darah kuat
WEAK_COLORS = {"brown", "yellow", "spotting"}  # darah lemah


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
        "created_at": user.created_at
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


class UserRegister(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    birth_date: Optional[str] = None  # ISO date string (masehi)
    kebiasaan_haid_hari: int = DEFAULT_KEBIASAAN_HAID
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


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class BloodLogCreate(BaseModel):
    start_time: str  # ISO datetime
    end_time: Optional[str] = None  # None = darah masih keluar
    color: Literal["black", "dark_red", "brown", "yellow", "spotting"]
    event_type: Literal["haid", "melahirkan", "keguguran"] = "haid"
    note: Optional[str] = None


class BloodLogUpdate(BaseModel):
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
    kebiasaan_haid_hari: Optional[int] = None
    previous_haid_periods: Optional[List[PreviousHaidPeriod]] = None


class SimulationLogItem(BaseModel):
    start_time: str
    end_time: Optional[str] = None
    color: Literal["black", "dark_red", "brown", "yellow", "spotting"] = "dark_red"
    event_type: Literal["haid", "melahirkan", "keguguran"] = "haid"


class SimulationRequest(BaseModel):
    logs: List[SimulationLogItem]
    has_history: bool = True
    kebiasaan_haid_hari: int = DEFAULT_KEBIASAAN_HAID
    birth_date: Optional[str] = None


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


def is_eligible_haid(birth_date_str: Optional[str], at: datetime) -> bool:
    """Cek usia minimal haid (~8 tahun 8 bulan 23 hari masehi)."""
    if not birth_date_str:
        return True  # asumsikan eligible jika tidak diisi
    try:
        bd = datetime.fromisoformat(birth_date_str).replace(tzinfo=timezone.utc)
    except Exception:
        return True
    return (at - bd).days >= MIN_USIA_HAID_DAYS


def analyze_cycle(logs: List[dict], user: dict, now: Optional[datetime] = None) -> dict:
    """
    Engine utama: terima daftar log darah (urut by start_time asc),
    kembalikan analisis status saat ini + breakdown per-periode.
    """
    if now is None:
        now = datetime.now(timezone.utc)

    # Pre-compute haid_durations from user's previous_haid_periods (riwayat manual)
    prev_periods = user.get("previous_haid_periods") or []
    prev_haid_durations: List[float] = []
    last_prev_start: Optional[datetime] = None
    for p in prev_periods:
        try:
            s = datetime.fromisoformat(p["start"]).replace(tzinfo=timezone.utc)
            e = datetime.fromisoformat(p["end"]).replace(tzinfo=timezone.utc)
            dur = (e - s).total_seconds() / 86400 + 1  # inclusive
            if dur > 0:
                prev_haid_durations.append(dur)
            if last_prev_start is None or s > last_prev_start:
                last_prev_start = s
        except Exception:
            pass

    if not logs:
        avg = (
            sum(prev_haid_durations) / len(prev_haid_durations)
            if prev_haid_durations
            else user.get("kebiasaan_haid_hari", DEFAULT_KEBIASAAN_HAID)
        )
        # Estimasi haid berikutnya dari prev_periods (siklus 28 hari)
        next_est = None
        if last_prev_start is not None:
            cand = last_prev_start + timedelta(days=28)
            if cand >= now:
                next_est = to_iso(cand)
        return {
            "current_status": "SUCI",
            "current_event_id": None,
            "ibadah": {"shalat": "wajib", "puasa": "wajib"},
            "instruksi": "Belum ada catatan darah. Anda dalam keadaan suci.",
            "next_haid_estimate": next_est,
            "periods": [],
            "stats": {"avg_haid_days": round(avg, 1), "total_cycles": len(prev_haid_durations)},
        }

    # Sort by start_time
    sorted_logs = sorted(logs, key=lambda x: parse_dt(x["start_time"]))

    # Group logs into "events" (siklus). Pemisah baru jika ada nifas event atau
    # masa suci sejak akhir darah terakhir >= 15 hari.
    events = []  # list of list of logs
    current_group = []

    for log in sorted_logs:
        if log["event_type"] in ("melahirkan", "keguguran"):
            # Nifas event memulai grup baru
            if current_group:
                events.append(current_group)
            events.append([log])  # nifas sendiri 1 grup
            current_group = []
            continue

        if not current_group:
            current_group = [log]
            continue

        last = current_group[-1]
        last_end = parse_dt(last["end_time"]) if last.get("end_time") else parse_dt(last["start_time"])
        cur_start = parse_dt(log["start_time"])

        # Jika gap >= 15 hari = siklus baru
        gap = (cur_start - last_end).total_seconds() / 86400
        if gap >= MIN_SUCI_DAYS:
            events.append(current_group)
            current_group = [log]
        else:
            current_group.append(log)

    if current_group:
        events.append(current_group)

    # Classify each event
    periods = []  # per-day visualization
    haid_durations = []  # tracking statistik

    for group in events:
        first = group[0]
        ev_type = first["event_type"]

        if ev_type in ("melahirkan", "keguguran"):
            classify_nifas(first, group, periods, now)
        else:
            classify_haid_cycle(group, user, periods, haid_durations, now)

    # Determine current status from latest period
    current_status = "SUCI"
    current_event_id = None
    current_period_end = None

    for p in periods:
        ps = parse_dt(p["start"])
        pe = parse_dt(p["end"])
        if ps <= now <= pe:
            current_status = p["classification"]
            current_event_id = p.get("event_id")
            current_period_end = pe
            break

    # Ibadah & instruksi
    ibadah, instruksi = get_ibadah_instruksi(current_status, current_period_end, now)

    # Next haid estimate: from logs first, else from prev_periods
    next_haid = estimate_next_haid(periods, user)
    if not next_haid and last_prev_start is not None:
        cand = last_prev_start + timedelta(days=28)
        if cand >= now:
            next_haid = to_iso(cand)

    all_durations = haid_durations + prev_haid_durations
    avg_haid = (
        sum(all_durations) / len(all_durations)
        if all_durations
        else user.get("kebiasaan_haid_hari", DEFAULT_KEBIASAAN_HAID)
    )

    return {
        "current_status": current_status,
        "current_event_id": current_event_id,
        "ibadah": ibadah,
        "instruksi": instruksi,
        "next_haid_estimate": next_haid,
        "periods": periods,
        "stats": {
            "avg_haid_days": round(avg_haid, 1),
            "total_cycles": len(all_durations),
        }
    }


def classify_nifas(first_log: dict, group: list, periods: list, now: datetime):
    start = parse_dt(first_log["start_time"])
    end_input = parse_dt(first_log["end_time"]) if first_log.get("end_time") else now
    max_nifas_end = start + timedelta(days=MAX_NIFAS_DAYS)
    nifas_end = min(end_input, max_nifas_end)

    periods.append({
        "start": to_iso(start),
        "end": to_iso(nifas_end),
        "classification": "NIFAS",
        "type": first_log["event_type"],
        "event_id": first_log["id"],
    })

    if end_input > max_nifas_end:
        periods.append({
            "start": to_iso(max_nifas_end),
            "end": to_iso(end_input),
            "classification": "ISTIHADHOH",
            "type": "nifas_lewat",
            "event_id": first_log["id"],
        })


def classify_haid_cycle(group: list, user: dict, periods: list, haid_durations: list, now: datetime):
    first_start = parse_dt(group[0]["start_time"])
    window_end = first_start + timedelta(days=MAX_HAID_DAYS)

    effective_end = first_start
    total_bleeding_hours = 0.0
    strong_intervals = []
    weak_intervals = []

    for log in group:
        ls = parse_dt(log["start_time"])
        le = parse_dt(log["end_time"]) if log.get("end_time") else now
        if le > effective_end:
            effective_end = le
        hours = (le - ls).total_seconds() / 3600
        total_bleeding_hours += max(0, hours)
        if log["color"] in STRONG_COLORS:
            strong_intervals.append((ls, le))
        else:
            weak_intervals.append((ls, le))

    rentang = effective_end - first_start

    if effective_end <= window_end:
        last_log = group[-1]
        still_bleeding = not last_log.get("end_time")

        if still_bleeding:
            periods.append({
                "start": to_iso(first_start),
                "end": to_iso(now),
                "classification": "HAID",
                "type": "haid_aktif",
                "event_id": group[0]["id"],
            })
            return

        if total_bleeding_hours < MIN_HAID_HOURS:
            periods.append({
                "start": to_iso(first_start),
                "end": to_iso(effective_end),
                "classification": "ISTIHADHOH",
                "type": "kurang_24jam",
                "event_id": group[0]["id"],
            })
        else:
            periods.append({
                "start": to_iso(first_start),
                "end": to_iso(effective_end),
                "classification": "HAID",
                "type": "haid_selesai",
                "event_id": group[0]["id"],
            })
            haid_durations.append(rentang.total_seconds() / 86400)
        return

    has_history = user.get("has_history", False) or len(haid_durations) > 0
    has_color_diff = len(strong_intervals) > 0 and len(weak_intervals) > 0
    kebiasaan = user.get("kebiasaan_haid_hari", DEFAULT_KEBIASAAN_HAID)

    if has_color_diff:
        strong_start = min(i[0] for i in strong_intervals)
        strong_end = max(i[1] for i in strong_intervals)
        strong_dur_hours = (strong_end - strong_start).total_seconds() / 3600
        strong_dur_days = strong_dur_hours / 24

        if MIN_HAID_HOURS <= strong_dur_hours and strong_dur_days <= MAX_HAID_DAYS:
            periods.append({
                "start": to_iso(strong_start),
                "end": to_iso(strong_end),
                "classification": "HAID",
                "type": "mumayyizah_haid",
                "event_id": group[0]["id"],
            })
            haid_durations.append(strong_dur_days)
            if first_start < strong_start:
                periods.append({
                    "start": to_iso(first_start),
                    "end": to_iso(strong_start),
                    "classification": "ISTIHADHOH",
                    "type": "darah_lemah",
                    "event_id": group[0]["id"],
                })
            if strong_end < effective_end:
                periods.append({
                    "start": to_iso(strong_end),
                    "end": to_iso(effective_end),
                    "classification": "ISTIHADHOH",
                    "type": "darah_lemah",
                    "event_id": group[0]["id"],
                })
            return

    haid_days = kebiasaan if has_history else 1
    haid_end = first_start + timedelta(days=haid_days)

    periods.append({
        "start": to_iso(first_start),
        "end": to_iso(haid_end),
        "classification": "HAID",
        "type": "mutadah" if has_history else "mubtadaah",
        "event_id": group[0]["id"],
    })
    haid_durations.append(haid_days)
    if haid_end < effective_end:
        periods.append({
            "start": to_iso(haid_end),
            "end": to_iso(effective_end),
            "classification": "ISTIHADHOH",
            "type": "lewat_15hari",
            "event_id": group[0]["id"],
        })


def get_ibadah_instruksi(status_now: str, period_end: Optional[datetime], now: datetime):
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
    if status_now == "ISTIHADHOH":
        return (
            {"shalat": "wajib", "puasa": "wajib"},
            "Darah istihadhoh (darah penyakit). Tetap wajib shalat & puasa. Wudhu setiap masuk waktu shalat, bersihkan area, dan pakai pembalut."
        )
    return (
        {"shalat": "wajib", "puasa": "wajib"},
        "Anda sedang dalam keadaan suci. Wajib menunaikan shalat & puasa seperti biasa."
    )


def estimate_next_haid(periods: list, user: dict) -> Optional[str]:
    haid_periods = [p for p in periods if p["classification"] == "HAID" and p["type"] != "haid_aktif"]
    if not haid_periods:
        return None
    last = haid_periods[-1]
    next_start = parse_dt(last["start"]) + timedelta(days=28)
    if next_start < datetime.now(timezone.utc):
        return None
    return to_iso(next_start)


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
        update_data["has_history"] = bool(update_data["previous_haid_periods"]) or current.get("has_history", False)
        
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
                detail="Belum mencapai usia minimal haid (~8 tahun 8 bulan 23 hari). Darah dihukumi istihadhoh/penyakit."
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
async def analyze(current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(BloodLogDB).where(BloodLogDB.user_id == current["id"]).order_by(BloodLogDB.start_time.asc()))
    logs_objs = res.scalars().all()
    logs_dicts = [log_to_dict(l) for l in logs_objs]
    
    result = analyze_cycle(logs_dicts, current)
    
    if result["stats"]["total_cycles"] > 0 and not current.get("has_history"):
        await db.execute(update(UserDB).where(UserDB.id == current["id"]).values(has_history=True))
        await db.commit()
        
    return result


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
    }

    now = datetime.now(timezone.utc)
    if logs_dicts:
        max_dt = max(
            parse_dt(l["end_time"]) if l.get("end_time") else parse_dt(l["start_time"])
            for l in logs_dicts
        )
        now = max(now, max_dt)

    result = analyze_cycle(logs_dicts, user_context, now=now)

    explanations = []
    for p in result.get("periods", []):
        p_type = p.get("type", "")
        p_class = p.get("classification", "")
        if p_class == "HAID":
            if p_type == "mumayyizah_haid":
                explanations.append(
                    "Darah kuat (Hitam/Merah Tua) dihukumi Haid pada wanita Mustahadhah Mumayyizah karena memenuhi syarat tamyiz (mencapai 24 jam dan tidak melebihi 15 hari)."
                )
            elif p_type in ("mutadah", "mubtadaah"):
                explanations.append(
                    f"Darah selama {data.kebiasaan_haid_hari if data.has_history else 1} hari pertama dihukumi Haid (dikembalikan ke kebiasaan {data.kebiasaan_haid_hari} hari bagi Mu'tadah atau 1 hari 1 malam bagi Mubtada'ah)."
                )
            elif p_type == "haid_selesai":
                explanations.append(
                    "Dihukumi Haid karena total durasi darah mencapai batas minimal 24 jam dan seluruh rentangnya tidak melebihi batas maksimal haid 15 hari menurut Madzhab Syafi'i (termasuk kaidah Qaul Sahab bila ada jeda bersih di sela-sela darah)."
                )
            elif p_type == "haid_aktif":
                explanations.append(
                    "Darah yang masih berlangsung dan berada dalam rentang maksimal 15 hari dihukumi sebagai Haid aktif."
                )
            else:
                explanations.append("Dihukumi Haid berdasarkan ketentuan kaidah Fikih Syafi'i.")
        elif p_class == "ISTIHADHOH":
            if p_type == "kurang_24jam":
                explanations.append(
                    "Dihukumi Istihadhoh (darah penyakit) karena total akumulasi keluarnya darah kurang dari 24 jam (batas minimal sahnya haid)."
                )
            elif p_type == "darah_lemah":
                explanations.append(
                    "Darah lemah (Coklat/Kuning/Flek) dihukumi Istihadhoh pada Mustahadhah Mumayyizah karena darah kuat telah ditetapkan sebagai haid."
                )
            elif p_type in ("lewat_15hari", "nifas_lewat"):
                explanations.append(
                    "Dihukumi Istihadhoh karena masa pendarahan melampaui batas maksimal (15 hari untuk haid / 60 hari untuk nifas)."
                )
            else:
                explanations.append("Dihukumi Istihadhoh (darah penyakit). Tetap wajib menunaikan shalat dan puasa.")
        elif p_class == "NIFAS":
            explanations.append(
                "Dihukumi Nifas karena keluar pasca persalinan/keguguran dan masih dalam batas maksimal 60 hari."
            )

    result["fiqh_explanations"] = explanations
    return result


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
    target_9_year = h_birth.year + 9
    target_9_month = h_birth.month
    max_day_9 = Hijri(target_9_year, target_9_month, 1).month_length()
    target_9_day = min(h_birth.day, max_day_9)

    h_9exact = Hijri(target_9_year, target_9_month, target_9_day)
    g_9exact_obj = h_9exact.to_gregorian()
    g_9exact = date(*g_9exact_obj.datetuple())

    # 3. Batas minimal usia haid menurut Madzhab Syafi'i: 9 tahun Hijriyah kurang 16 hari
    threshold_masehi = g_9exact - timedelta(days=16)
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
            "(yaitu genap 9 tahun Qamariyah/Hijriyah kurang tidak lebih dari 16 hari). "
            "Darah yang keluar sah dihukumi sebagai HAID apabila memenuhi syarat minimal 24 jam dan "
            "tidak melampaui batas maksimal 15 hari."
        )
    else:
        status_label = "Belum Mencapai Usia Minimal Haid"
        status_type = "not_eligible"
        fiqh_explanation = (
            "Belum mencapai batas usia minimal haid menurut Madzhab Syafi'i "
            "(yaitu genap 9 tahun Qamariyah/Hijriyah kurang tidak lebih dari 16 hari). "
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

@app.on_event("shutdown")
async def shutdown_db_client():
    await engine.dispose()
