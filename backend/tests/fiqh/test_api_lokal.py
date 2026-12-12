"""Tes endpoint lokal: SQLite sementara, tanpa server di internet."""
import tempfile
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

pytest.importorskip("aiosqlite")

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine  # noqa: E402

import server  # noqa: E402


@pytest.fixture(scope="module")
def client():
    # Basis data diganti hanya selama modul ini, agar modul lain tetap memakai server apa adanya.
    url = f"sqlite+aiosqlite:///{(Path(tempfile.mkdtemp()) / 'test.db').as_posix()}"
    mesin = create_async_engine(url)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(server, "engine", mesin)
        mp.setattr(server, "AsyncSessionLocal", async_sessionmaker(mesin, expire_on_commit=False, class_=AsyncSession))
        with TestClient(server.app) as c:
            yield c


def daftar(client, **isi):
    r = client.post("/api/auth/register", json={
        "email": f"{uuid.uuid4().hex[:10]}@example.com", "password": "rahasia123",
        "full_name": "Uji", **isi})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_root_ok(client):
    assert client.get("/api/").status_code == 200


def test_stats_butuh_login(client):
    assert client.get("/api/stats").status_code == 401


def test_stats_akun_baru_kosong(client):
    r = client.get("/api/stats", headers=daftar(client))
    assert r.status_code == 200 and r.json()["history"] == []


def test_stats_memuat_log_dan_riwayat_tanpa_data_orang_lain(client):
    h = daftar(client, birth_date="2000-01-01",
               previous_haid_periods=[{"start": "2026-01-01", "end": "2026-01-07"}])
    r = client.post("/api/logs", headers=h, json={
        "start_time": "2026-01-29T00:00:00+00:00", "end_time": "2026-02-04T00:00:00+00:00",
        "color": "dark_red"})
    assert r.status_code == 201, r.text
    s = client.get("/api/stats", headers=h).json()
    assert [x["source"] for x in s["history"]] == ["log", "manual"]
    assert s["avg_cycle_days"] == 28.0
    assert client.get("/api/stats", headers=daftar(client)).json()["cycle_count"] == 0


def test_analyze_dua_kali_hasilnya_sama_dan_tidak_mengubah_has_history(client):
    # Satu darah 39 hari yang belum dihentikan: haid sehari semalam (mubtada'ah), bukan adat.
    h = daftar(client, birth_date="2000-01-01")
    mulai = (datetime.now(timezone.utc) - timedelta(days=39)).isoformat()
    assert client.post("/api/logs", headers=h, json={"start_time": mulai, "color": "dark_red"}).status_code == 201
    pertama = client.get("/api/analyze", headers=h).json()
    kedua = client.get("/api/analyze", headers=h).json()
    def inti(hasil):  # akhir segmen yang masih berjalan = jam saat dipanggil
        return [(p["start"], p["classification"], p["type"]) for p in hasil["periods"]]
    assert inti(pertama) == inti(kedua)
    assert [x for x in pertama["periods"] if x["classification"] == "HAID"] == [
        x for x in kedua["periods"] if x["classification"] == "HAID"]
    assert pertama["current_status"] == kedua["current_status"]
    assert client.get("/api/auth/me", headers=h).json()["has_history"] is False
