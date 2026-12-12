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
