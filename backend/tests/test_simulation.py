import asyncio
import sys
from pathlib import Path

# Add backend directory to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

import os

import pytest

os.environ.setdefault("JWT_SECRET", "test-only")

from fastapi.testclient import TestClient

from server import app, simulate, SimulationRequest, SimulationLogItem

client = TestClient(app)

LOG_SAH = {"start_time": "2026-05-01T08:00:00+00:00", "end_time": "2026-05-07T08:00:00+00:00"}


def test_api_simulate_terima_masukan_sah():
    r = client.post("/api/simulate", json={"logs": [LOG_SAH], "kebiasaan_haid_hari": 15})
    assert r.status_code == 200


def test_api_simulate_tolak_end_sebelum_start():
    log = {"start_time": "2026-05-07T08:00:00+00:00", "end_time": "2026-05-01T08:00:00+00:00"}
    r = client.post("/api/simulate", json={"logs": [log]})
    assert r.status_code == 422


def test_api_simulate_tolak_waktu_tidak_terbaca():
    r = client.post("/api/simulate", json={"logs": [{"start_time": "kemarin"}]})
    assert r.status_code == 422


@pytest.mark.parametrize("hari", [0, 40])
def test_api_simulate_tolak_kebiasaan_di_luar_1_15(hari):
    r = client.post("/api/simulate", json={"logs": [LOG_SAH], "kebiasaan_haid_hari": hari})
    assert r.status_code == 422


def test_simulate_normal_haid_direct():
    payload = SimulationRequest(
        logs=[
            SimulationLogItem(
                start_time="2026-05-01T08:00:00+00:00",
                end_time="2026-05-07T12:00:00+00:00",
                color="dark_red",
                event_type="haid",
            )
        ],
        has_history=True,
        kebiasaan_haid_hari=7,
    )
    data = asyncio.run(simulate(payload))
    assert len(data["periods"]) >= 1
    assert data["periods"][0]["classification"] == "HAID"
    assert len(data["fiqh_explanations"]) >= 1


def test_simulate_kurang_24_jam():
    payload = SimulationRequest(
        logs=[
            SimulationLogItem(
                start_time="2026-05-01T08:00:00+00:00",
                end_time="2026-05-01T14:00:00+00:00",  # 6 hours only
                color="dark_red",
                event_type="haid",
            )
        ],
        has_history=True,
        kebiasaan_haid_hari=7,
    )
    data = asyncio.run(simulate(payload))
    assert data["periods"][0]["classification"] == "ISTIHADHOH"
    assert data["periods"][0]["type"] == "kurang_24jam"


def test_simulate_lewat_15_hari():
    payload = SimulationRequest(
        logs=[
            SimulationLogItem(
                start_time="2026-05-01T08:00:00+00:00",
                end_time="2026-05-18T08:00:00+00:00",  # 17 days
                color="dark_red",
                event_type="haid",
            )
        ],
        has_history=True,
        kebiasaan_haid_hari=7,
    )
    data = asyncio.run(simulate(payload))
    classifications = [p["classification"] for p in data["periods"]]
    assert "HAID" in classifications
    assert "ISTIHADHOH" in classifications


def test_simulate_qaul_sahab():
    payload = SimulationRequest(
        logs=[
            SimulationLogItem(
                start_time="2026-05-01T08:00:00+00:00",
                end_time="2026-05-03T08:00:00+00:00",
                color="dark_red",
                event_type="haid",
            ),
            SimulationLogItem(
                start_time="2026-05-07T08:00:00+00:00",
                end_time="2026-05-09T08:00:00+00:00",
                color="dark_red",
                event_type="haid",
            ),
        ],
        has_history=True,
        kebiasaan_haid_hari=7,
    )
    data = asyncio.run(simulate(payload))
    assert any(p["classification"] == "HAID" for p in data["periods"])


def _status(*logs):
    r = client.post("/api/simulate", json={"logs": [
        {"start_time": a, "end_time": b} for a, b in logs
    ]})
    assert r.status_code == 200
    d = r.json()
    return d["current_status"], d["current_event_id"], d["ibadah"]["shalat"]


@pytest.mark.parametrize("tahun", [2026, 2099])  # lampau dan mendatang
def test_simulate_status_pada_saat_darah_terakhir(tahun):
    status = _status((f"{tahun}-01-01T00:00:00+00:00", f"{tahun}-01-06T00:00:00+00:00"))
    assert status == ("HAID", "sim_1", "haram")


def test_simulate_status_lampau_ikut_segmen_terakhir():
    status = _status(("2026-01-01T00:00:00+00:00", "2026-01-18T00:00:00+00:00"))
    assert status == ("ISTIHADHOH", "sim_1", "wajib")


def test_simulate_status_tidak_bergantung_urutan_masukan():
    status = _status(
        ("2026-03-01T00:00:00+00:00", "2026-03-06T00:00:00+00:00"),
        ("2026-01-01T00:00:00+00:00", "2026-01-01T06:00:00+00:00"),
    )
    assert status == ("HAID", "sim_1", "haram")


def test_simulate_catatan_terakhir_terbuka_dinilai_sekarang():
    status = _status(("2026-01-01T00:00:00+00:00", None))
    assert status == ("ISTIHADHOH", "sim_1", "wajib")


# --- Status per tanggal (days) ---

def _sim(logs, **kw):
    r = client.post("/api/simulate", json={"logs": logs, **kw})
    assert r.status_code == 200
    return r.json()


def test_simulate_days_satu_baris_per_tanggal_zona_pengguna():
    # 1-5 Mei 2026 di WIB (UTC+7): tengah malam lokal = 17:00 UTC hari sebelumnya.
    d = _sim([{"start_time": "2026-04-30T17:00:00+00:00", "end_time": "2026-05-05T17:00:00+00:00"}],
             tz_offset_menit=420)
    assert [x["date"] for x in d["days"]] == [f"2026-05-0{i}" for i in range(1, 6)]
    assert {x["status"] for x in d["days"]} == {"HAID"}
    assert set(d["days"][0]) == {"date", "status", "bersuci", "rule_id", "keterangan"}
    assert d["days"][0]["bersuci"] == "tidak_shalat"


def test_simulate_tz_bawaan_utc():
    d = _sim([LOG_SAH])
    assert d["days"][0]["date"] == "2026-05-01" and d["days"][-1]["date"] == "2026-05-07"


@pytest.mark.parametrize("menit", [-721, 841])
def test_simulate_tolak_tz_di_luar_batas(menit):
    r = client.post("/api/simulate", json={"logs": [LOG_SAH], "tz_offset_menit": menit})
    assert r.status_code == 422


def test_simulate_tanpa_log_days_kosong():
    assert _sim([])["days"] == []


def test_simulate_kasus_lampau_instruksi_sebut_hari_terakhir_darah():
    d = _sim([{"start_time": "2026-01-01T00:00:00+00:00", "end_time": "2026-01-06T00:00:00+00:00"}])
    assert d["current_status"] == "HAID"
    teks = d["instruksi"].lower()
    assert "hari terakhir darah" in teks
    assert "mandi wajib" in teks and "shalat" in teks and "puasa" in teks
    # Satu teks lampau, bukan teks "sedang haid" yang ditempeli catatan.
    assert "sedang dalam masa" not in teks and "jika darah berhenti" not in teks
    assert teks.rstrip().endswith("puasa.")


def test_simulate_kasus_lampau_berakhir_istihadhoh_setelah_haid_tetap_sebut_mandi():
    d = _sim([{"start_time": "2026-01-01T00:00:00+00:00", "end_time": "2026-01-18T00:00:00+00:00"}])
    assert d["current_status"] == "ISTIHADHOH"
    teks = d["instruksi"].lower()
    assert "hari terakhir darah" in teks and "mandi wajib" in teks and "haid" in teks
    assert "darah penyakit). tetap" not in teks  # bukan teks keadaan sekarang


def test_simulate_kasus_lampau_nifas_sebut_mandi():
    d = _sim([{"start_time": "2026-01-01T00:00:00+00:00", "end_time": "2026-01-11T00:00:00+00:00",
               "event_type": "melahirkan"}])
    assert d["current_status"] == "NIFAS"
    teks = d["instruksi"].lower()
    assert "nifas" in teks and "mandi wajib" in teks


def test_simulate_nifas_lewat_60_hari_penjelasan_dan_days():
    d = _sim([
        {"start_time": "2026-01-01T00:00:00+00:00", "end_time": "2026-01-31T00:00:00+00:00",
         "event_type": "melahirkan", "color": "black"},
        {"start_time": "2026-01-31T00:00:00+00:00", "end_time": "2026-03-12T00:00:00+00:00", "color": "spotting"},
    ])
    assert [(p["classification"], p["type"]) for p in d["periods"]] == [
        ("NIFAS", "nifas_tamyiz"), ("ISTIHADHOH", "darah_lemah")]
    assert "darah kuat itu dihukumi Nifas" in d["fiqh_explanations"][0]
    assert {x["status"] for x in d["days"][:30]} == {"NIFAS"} and d["days"][30]["status"] == "ISTIHADHOH"
    teks = d["instruksi"].lower()
    assert "nifas" in teks and "mandi wajib" in teks

    d = _sim([{"start_time": "2026-01-01T00:00:00+00:00", "end_time": "2026-03-12T00:00:00+00:00",
               "event_type": "melahirkan"}])
    assert d["periods"][0]["type"] == "nifas_sesaat"
    assert "sesaat" in d["fiqh_explanations"][0]
    assert any("melewati 60 hari" in e for e in d["fiqh_explanations"][1:])
    assert d["days"][0]["status"] == "NIFAS" and d["days"][1]["status"] == "ISTIHADHOH"


def test_simulate_catatan_terbuka_instruksi_tanpa_catatan_hari_terakhir():
    d = _sim([{"start_time": "2026-01-01T00:00:00+00:00", "end_time": None}])
    assert "hari terakhir darah" not in d["instruksi"].lower()


# --- /analyze ---

class _Hasil:
    def __init__(self, rows):
        self.rows = rows

    def scalars(self):
        return self

    def all(self):
        return self.rows


class _DbPalsu:
    def __init__(self, rows):
        self.rows = rows

    async def execute(self, *_):
        return _Hasil(self.rows)

    async def commit(self):
        pass


def _analyze(rows, query=""):
    from types import SimpleNamespace
    from server import get_current_user, get_db

    user = {"id": "u", "birth_date": None, "kebiasaan_haid_hari": 7, "has_history": True,
            "previous_haid_periods": []}
    log_rows = [SimpleNamespace(id=f"l{i}", user_id="u", note=None, created_at=a, start_time=a, end_time=b,
                                color="dark_red", event_type="haid") for i, (a, b) in enumerate(rows)]

    async def db():
        yield _DbPalsu(log_rows)

    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = db
    try:
        r = client.get("/api/analyze" + query)
    finally:
        app.dependency_overrides.clear()
    assert r.status_code == 200
    return r.json()


def test_analyze_menambah_days_ikut_tz_dan_mempertahankan_kolom_lama():
    d = _analyze([("2026-04-30T17:00:00+00:00", "2026-05-05T17:00:00+00:00")], "?tz_offset_menit=420")
    assert [x["date"] for x in d["days"]] == [f"2026-05-0{i}" for i in range(1, 6)]
    for kolom in ("current_status", "current_event_id", "ibadah", "instruksi", "next_haid_estimate",
                  "periods", "stats"):
        assert kolom in d


def test_analyze_tanpa_log_days_kosong():
    assert _analyze([])["days"] == []


def test_simulate_kasus_lampau_istihadhoh_tanpa_mandi_wajib():
    # Darah 1 jam: istihadhoh; berhentinya tidak mewajibkan mandi.
    d = _sim([{"start_time": "2026-01-01T00:00:00+00:00", "end_time": "2026-01-01T01:00:00+00:00"}])
    assert d["current_status"] == "ISTIHADHOH"
    assert "hari terakhir darah" in d["instruksi"].lower() and "mandi wajib" not in d["instruksi"].lower()


# --- Batas masukan yang mustahil ---

@pytest.mark.parametrize("log", [
    {"start_time": "1899-12-31T00:00:00+00:00", "end_time": "1900-01-02T00:00:00+00:00"},
    {"start_time": "2100-12-30T00:00:00+00:00", "end_time": "2101-01-01T00:00:00+00:00"},
    {"start_time": "0001-01-01T00:00:00+00:00", "end_time": "9999-12-31T00:00:00+00:00"},
    {"start_time": "9999-12-31T00:00:00+00:00"},
    {"start_time": "2020-01-01T00:00:00+00:00", "end_time": "2022-01-03T00:00:00+00:00"},  # > 2 tahun
])
def test_simulate_tolak_rentang_mustahil(log):
    r = client.post("/api/simulate", json={"logs": [log]})
    assert r.status_code == 422


def test_simulate_terima_batas_tahun_dan_dua_tahun():
    log = {"start_time": "2020-01-01T00:00:00+00:00", "end_time": "2021-12-31T00:00:00+00:00"}
    assert client.post("/api/simulate", json={"logs": [log]}).status_code == 200
    log = {"start_time": "2100-12-01T00:00:00+00:00", "end_time": "2100-12-05T00:00:00+00:00"}
    assert client.post("/api/simulate", json={"logs": [log]}).status_code == 200


def test_simulate_tolak_total_rentang_lebih_dua_tahun():
    logs = [
        {"start_time": "2020-01-01T00:00:00+00:00", "end_time": "2020-01-05T00:00:00+00:00"},
        {"start_time": "2023-01-01T00:00:00+00:00", "end_time": "2023-01-05T00:00:00+00:00"},
    ]
    assert client.post("/api/simulate", json={"logs": logs}).status_code == 422


def test_simulate_tolak_catatan_terbuka_lebih_dua_tahun_lalu():
    r = client.post("/api/simulate", json={"logs": [{"start_time": "2020-01-01T00:00:00+00:00"}]})
    assert r.status_code == 422


def test_catatan_darah_tolak_tahun_mustahil():
    from pydantic import ValidationError
    from server import BloodLogCreate

    BloodLogCreate(start_time="2026-01-01T00:00:00+00:00", color="black")  # sah
    for start in ("1899-12-31T00:00:00+00:00", "9999-12-31T00:00:00+00:00"):
        with pytest.raises(ValidationError):
            BloodLogCreate(start_time=start, color="black")


# --- Ingatan adat (mustahadhah yang lupa kebiasaannya) ---

DARAH_20_HARI = [{"start_time": "2026-01-01T00:00:00+00:00", "end_time": "2026-01-21T00:00:00+00:00"}]


def test_simulate_lupa_semua_ragu_tetap_shalat():
    d = _sim(DARAH_20_HARI, ingatan="lupa_semua")
    assert d["current_status"] == "RAGU"
    assert d["ibadah"] == {"shalat": "wajib", "puasa": "wajib"}
    assert {x["status"] for x in d["days"]} == {"RAGU"}
    assert {x["bersuci"] for x in d["days"]} == {"mandi"}
    teks = d["instruksi"].lower()
    assert "ragu" in teks and "mandi" in teks and "setiap shalat fardhu" in teks
    assert any("ragu" in e.lower() for e in d["fiqh_explanations"])


def test_simulate_ingat_semua_bawaan_tidak_ragu():
    d = _sim(DARAH_20_HARI)
    assert "RAGU" not in {x["status"] for x in d["days"]}


def test_simulate_ingat_qadr_lengkap_ada_haid_yakin_dan_ragu():
    # Haid 6 hari di hari 1-10 daur 30 hari yang mulai 1 Januari: hari ke-5 dan ke-6 haid yakin.
    d = _sim([{"start_time": "2026-01-01T00:00:00+00:00", "end_time": "2026-01-25T00:00:00+00:00"}],
             ingatan="ingat_qadr", daur_mulai="2026-01-01", daur_hari=30, qadr_hari=6, jendela=[1, 10])
    status = {x["date"]: (x["status"], x["bersuci"]) for x in d["days"]}
    assert status["2026-01-05"] == status["2026-01-06"] == ("HAID", "tidak_shalat")
    assert status["2026-01-03"] == ("RAGU", "wudhu")
    assert status["2026-01-08"] == ("RAGU", "mandi")
    assert status["2026-01-11"] == ("ISTIHADHOH", "mandi")  # hari pertama yakin suci: mandi sekali
    assert status["2026-01-12"] == ("ISTIHADHOH", "wudhu")
    assert d["data_kurang"] == ["birth_date"]


def test_simulate_ingat_qadr_tanpa_daur_dilaporkan_kurang():
    d = _sim(DARAH_20_HARI, ingatan="ingat_qadr", qadr_hari=5)
    assert d["current_status"] == "RAGU"
    assert "daur" in d["data_kurang"]


@pytest.mark.parametrize("isian", [
    {"ingatan": "lupa"},
    {"ingatan": 1},
    {"ingatan": None},
    {"daur_hari": 15},
    {"daur_hari": 0},
    {"daur_hari": 367},
    {"daur_hari": "30"},
    {"daur_hari": 30.5},
    {"daur_hari": True},
    {"qadr_hari": 0},
    {"qadr_hari": 16},
    {"hari_mulai": 0},
    {"hari_mulai": 31, "daur_hari": 30},
    {"jendela": [5, 3]},
    {"jendela": [0, 3]},
    {"jendela": [1]},
    {"jendela": [1, 2, 3]},
    {"jendela": "1-10"},
    {"jendela": [1, 40], "daur_hari": 30},
    {"jendela": [1, 4], "qadr_hari": 5},
    {"qadr_hari": 15, "daur_hari": 29},
    {"daur_mulai": "kemarin"},
    {"daur_mulai": "2026-02-30"},
    {"daur_mulai": "1800-01-01"},
    {"daur_mulai": "2026-01-01T10:00:00"},
    {"daur_mulai": 20260101},
])
def test_simulate_tolak_ingatan_tidak_sah(isian):
    r = client.post("/api/simulate", json={"logs": DARAH_20_HARI, **isian})
    assert r.status_code == 422, isian


def test_simulate_terima_ingatan_batas():
    for isian in ({"ingatan": "ingat_waktu", "daur_mulai": "2026-01-01", "daur_hari": 16, "hari_mulai": 16},
                  {"ingatan": "ingat_qadr", "daur_mulai": "2026-01-01", "daur_hari": 30, "qadr_hari": 15,
                   "jendela": [1, 15]}):
        assert client.post("/api/simulate", json={"logs": DARAH_20_HARI, **isian}).status_code == 200, isian


def test_get_ibadah_instruksi_ragu_bedakan_mandi_dan_wudhu():
    from server import get_ibadah_instruksi
    ibadah, mandi = get_ibadah_instruksi("RAGU", None, None, "mandi")
    assert ibadah == {"shalat": "wajib", "puasa": "wajib"}
    assert "setiap shalat fardhu" in mandi and "mandi" in mandi.lower()
    _, wudhu = get_ibadah_instruksi("RAGU", None, None, "wudhu")
    assert "wudhu" in wudhu.lower() and "mandi sebelum setiap" not in wudhu.lower()
    _, sekali = get_ibadah_instruksi("ISTIHADHOH", None, None, "mandi")
    assert "sekali" in sekali.lower()


def test_instruksi_lampau_ragu():
    from server import instruksi_lampau
    teks = instruksi_lampau("RAGU", []).lower()
    assert "ragu" in teks and "shalat" in teks


# --- Profil: ingatan adat tersimpan ---

def test_user_ke_profil_membaca_ingatan_tersimpan():
    from datetime import date
    from server import user_ke_profil
    p = user_ke_profil({"ingatan_adat": {"ingatan": "ingat_qadr", "daur_mulai": "2026-01-01", "daur_hari": 30,
                                          "qadr_hari": 5, "jendela": [1, 10], "hari_mulai": None}})
    assert (p.ingatan, p.daur_mulai, p.daur_hari, p.qadr_hari, p.jendela) == (
        "ingat_qadr", date(2026, 1, 1), 30, 5, (1, 10))


@pytest.mark.parametrize("tersimpan", [None, {}, {"ingatan": "rusak"}, "bukan dict", {"daur_hari": "x"}])
def test_user_ke_profil_ingatan_kosong_atau_rusak_jadi_bawaan(tersimpan):
    from server import user_ke_profil, user_to_out
    assert user_ke_profil({"ingatan_adat": tersimpan}).ingatan == "ingat_semua"
    out = user_to_out({"id": "u", "email": "a@b.c", "full_name": "A", "created_at": "x", "ingatan_adat": tersimpan})
    assert out.ingatan_adat.ingatan == "ingat_semua"


class _DbProfil:
    """Mencatat nilai UPDATE users dan mengembalikan baris pengguna sesudahnya."""

    def __init__(self, user):
        self.user = user
        self.nilai = []

    async def execute(self, stmt):
        from sqlalchemy.sql.dml import Update
        if isinstance(stmt, Update):
            nilai = {c.key: v.value for c, v in stmt._values.items()}
            self.nilai.append(nilai)
            self.user.update(nilai)
            return None
        from types import SimpleNamespace
        return _Hasil1(SimpleNamespace(**self.user))

    async def commit(self):
        pass


class _Hasil1:
    def __init__(self, row):
        self.row = row

    def scalars(self):
        return self

    def first(self):
        return self.row


def _ubah_profil(body, ingatan_adat):
    from server import get_current_user, get_db
    user = {"id": "u", "email": "a@b.c", "full_name": "A", "birth_date": None, "kebiasaan_haid_hari": 7,
            "previous_haid_periods": [], "hashed_password": "x", "has_history": True, "created_at": "x",
            "ingatan_adat": ingatan_adat}
    db = _DbProfil(dict(user))

    async def get():
        yield db

    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = get
    try:
        r = client.put("/api/auth/profile", json=body)
    finally:
        app.dependency_overrides.clear()
    return r, db


def test_profil_tanpa_ingatan_tidak_menghapus_yang_tersimpan():
    lama = {"ingatan": "lupa_semua", "daur_mulai": None, "daur_hari": None, "jendela": None,
            "qadr_hari": None, "hari_mulai": None}
    r, db = _ubah_profil({"full_name": "B"}, lama)
    assert r.status_code == 200
    assert all("ingatan_adat" not in n for n in db.nilai)
    assert r.json()["ingatan_adat"]["ingatan"] == "lupa_semua"


def test_profil_menyimpan_ingatan_sebagai_json():
    isian = {"ingatan": "ingat_waktu", "daur_mulai": "2026-01-01", "daur_hari": 30, "hari_mulai": 3}
    r, db = _ubah_profil({"ingatan_adat": isian}, None)
    assert r.status_code == 200
    tersimpan = db.nilai[-1]["ingatan_adat"]
    assert tersimpan == {**isian, "jendela": None, "qadr_hari": None}
    import json
    json.dumps(tersimpan)  # bisa disimpan di kolom JSON
    assert r.json()["ingatan_adat"] == tersimpan


@pytest.mark.parametrize("isian", [{"ingatan": "lupa"}, {"ingatan": "ingat_qadr", "qadr_hari": 40},
                                   {"ingatan": "ingat_waktu", "daur_mulai": "kemarin"}])
def test_profil_tolak_ingatan_tidak_sah(isian):
    r, db = _ubah_profil({"ingatan_adat": isian}, None)
    assert r.status_code == 422
    assert db.nilai == []


# --- Kolom baru pada database lama ---

def test_tambah_kolom_ingatan_pada_tabel_lama_sqlite():
    from sqlalchemy import create_engine, inspect, text
    from server import tambah_kolom_baru
    eng = create_engine("sqlite://")
    with eng.begin() as conn:
        conn.execute(text("CREATE TABLE users (id VARCHAR PRIMARY KEY)"))
        tambah_kolom_baru(conn)
        tambah_kolom_baru(conn)  # kedua kalinya tidak gagal
        assert "ingatan_adat" in {c["name"] for c in inspect(conn).get_columns("users")}


def test_tambah_kolom_ingatan_postgresql_if_not_exists():
    from types import SimpleNamespace
    from server import tambah_kolom_baru
    sql = []
    conn = SimpleNamespace(dialect=SimpleNamespace(name="postgresql"), execute=lambda s: sql.append(str(s)))
    tambah_kolom_baru(conn)
    assert sql == ["ALTER TABLE users ADD COLUMN IF NOT EXISTS ingatan_adat JSON"]


def test_simulate_kasus_lampau_ragu_sebut_mandi_sekali_saat_berhenti():
    d = _sim(DARAH_20_HARI, ingatan="lupa_semua")
    teks = d["instruksi"].lower()
    assert "hari terakhir darah" in teks and "mandi sekali" in teks
    assert "seperti biasa" not in teks


# --- Tinjauan: mandi sesudah darah berhenti di masa ragu, keterangan per hari dari backend ---

def _lupa_semua(akhir="2026-01-21T06:00:00+00:00"):
    return ([{"id": "l1", "start_time": "2026-01-01T00:00:00+00:00", "end_time": akhir, "color": "dark_red",
              "event_type": "haid"}],
            {"birth_date": None, "kebiasaan_haid_hari": 7, "has_history": True, "previous_haid_periods": [],
             "ingatan_adat": {"ingatan": "lupa_semua"}})


@pytest.mark.parametrize("sekarang", ["2026-01-21T12:00:00+00:00", "2026-01-24T12:00:00+00:00"])
def test_analyze_sesudah_darah_ragu_berhenti_sebut_mandi_sekali(sekarang):
    from server import analyze_cycle, parse_dt
    logs, user = _lupa_semua()
    d = analyze_cycle(logs, user, now=parse_dt(sekarang))
    assert d["current_status"] == "SUCI"
    teks = d["instruksi"].lower()
    assert "mandi" in teks and "belum mandi" in teks and "seperti biasa" not in teks
    assert "menunggu persetujuan" in teks
    assert d["days"][-1]["date"] == "2026-01-21" and d["days"][-1]["status"] == "RAGU"


def test_analyze_lama_sesudah_darah_berhenti_kembali_biasa():
    from server import analyze_cycle, parse_dt
    logs, user = _lupa_semua()
    d = analyze_cycle(logs, user, now=parse_dt("2026-03-01T12:00:00+00:00"))
    assert "belum mandi" not in d["instruksi"].lower()


def test_days_membawa_keterangan_hukum():
    d = _sim(DARAH_20_HARI, ingatan="lupa_semua")
    ragu = d["days"][0]["keterangan"]
    for kata in ("shalat", "puasa", "jima'", "pusar dan lutut", "mandi sebelum setiap shalat fardhu",
                 "sekali saat bersih dimulai", "menunggu persetujuan"):
        assert kata in ragu.lower(), kata
    d = _sim([{"start_time": "2026-01-01T00:00:00+00:00", "end_time": "2026-01-25T00:00:00+00:00"}],
             ingatan="ingat_qadr", daur_mulai="2026-01-01", daur_hari=30, qadr_hari=6, jendela=[1, 10])
    k = {x["date"]: x["keterangan"].lower() for x in d["days"]}
    assert "wudhu" in k["2026-01-03"] and "mandi sebelum setiap" not in k["2026-01-03"]
    assert "mandi sekali" in k["2026-01-11"] and "shalat" in k["2026-01-11"]
    assert "tidak shalat" in k["2026-01-05"]


def test_keterangan_hari_semua_status():
    from server import keterangan_hari
    for status in ("HAID", "NIFAS", "RAGU", "ISTIHADHOH", "SUCI"):
        for bersuci in ("tidak_shalat", "wudhu", "mandi"):
            assert keterangan_hari(status, bersuci)


def test_simulate_tolak_daur_mulai_minggu_iso():
    r = client.post("/api/simulate", json={"logs": DARAH_20_HARI, "daur_mulai": "2026-W01-1"})
    assert r.status_code == 422


# --- /simulate terbuka tanpa login: jumlah catatan dibatasi ---

def _banyak_log(n):
    from datetime import datetime, timedelta, timezone
    t0 = datetime(2025, 1, 1, tzinfo=timezone.utc)
    return [{"start_time": (t0 + timedelta(days=3 * i)).isoformat(),
             "end_time": (t0 + timedelta(days=3 * i, hours=5)).isoformat()} for i in range(n)]


def test_api_simulate_tolak_lebih_dari_200_catatan():
    assert client.post("/api/simulate", json={"logs": _banyak_log(201)}).status_code == 422


def test_api_simulate_terima_200_catatan():
    assert client.post("/api/simulate", json={"logs": _banyak_log(200)}).status_code == 200
