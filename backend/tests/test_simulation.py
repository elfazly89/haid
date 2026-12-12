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
    assert set(d["days"][0]) == {"date", "status", "bersuci", "rule_id"}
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
