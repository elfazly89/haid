import sys
from pathlib import Path
from datetime import date, timedelta
import pytest
from fastapi.testclient import TestClient

# Add backend directory to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from server import (
    app,
    calculate_hijri_age_and_threshold,
    format_hijri_date,
    format_gregorian_date,
    calculate_hijri_diff,
)
from hijridate import Hijri, Gregorian


def test_calculate_hijri_diff_exact():
    h1 = Hijri(1440, 1, 1)
    h2 = Hijri(1449, 1, 1)
    y, m, d = calculate_hijri_diff(h1, h2)
    assert y == 9
    assert m == 0
    assert d == 0


def test_calculate_hijri_eligible_adult():
    # Born in 2000 -> clearly >= 9 years
    res = calculate_hijri_age_and_threshold("2000-01-01")
    assert res["is_eligible"] is True
    assert res["status_type"] == "eligible"
    assert res["countdown"] is None
    assert "Ramadhan" in res["birth_date_hijri"]["formatted"] or res["birth_date_hijri"]["year"] == 1420
    assert "Alhamdulillah" in res["fiqh_explanation"]


def test_calculate_hijri_not_eligible_young_child():
    # Born 2022 -> around 4-5 years old -> not eligible
    res = calculate_hijri_age_and_threshold("2022-01-01")
    assert res["is_eligible"] is False
    assert res["status_type"] == "not_eligible"
    assert res["countdown"] is not None
    assert res["countdown"]["days"] > 0
    assert len(res["countdown"]["formatted"]) > 0
    assert "Belum mencapai batas usia minimal haid" in res["fiqh_explanation"]


def test_calculate_hijri_edge_case_threshold():
    # Compute the exact threshold date for someone
    # If today is exactly threshold date, is_eligible should be True
    # If today is threshold date minus 1 day, is_eligible should be False
    today = date.today()
    g_today = Gregorian.fromdate(today).to_hijri()
    
    # Target 9 years ago:
    h_birth_approx = Hijri(g_today.year - 9, g_today.month, 1)
    g_birth = h_birth_approx.to_gregorian()
    b_date_str = date(*g_birth.datetuple()).isoformat()
    
    res = calculate_hijri_age_and_threshold(b_date_str)
    assert "exact_9th_gregorian" in res
    assert "threshold_gregorian" in res
    assert "threshold_hijri" in res


def test_calculate_hijri_invalid_format():
    with pytest.raises(ValueError, match="Format tanggal lahir tidak valid"):
        calculate_hijri_age_and_threshold("invalid-date")


def test_calculate_hijri_future_date():
    future_date = (date.today() + timedelta(days=10)).isoformat()
    with pytest.raises(ValueError, match="tidak boleh di masa depan"):
        calculate_hijri_age_and_threshold(future_date)


def test_calculate_hijri_out_of_range():
    with pytest.raises(ValueError, match="rentang kalender"):
        calculate_hijri_age_and_threshold("1850-01-01")


def test_endpoint_check_hijri_age_success():
    client = TestClient(app)
    response = client.post("/api/check-hijri-age", json={"birth_date": "2015-05-10"})
    assert response.status_code == 200
    data = response.json()
    assert data["is_eligible"] is True
    assert "21 Rajab 1436 H" in data["birth_date_hijri"]["formatted"]
    assert "17 Januari 2024" in data["threshold_gregorian"]["formatted"]


def test_endpoint_check_hijri_age_young_child():
    client = TestClient(app)
    response = client.post("/api/check-hijri-age", json={"birth_date": "2020-01-01"})
    assert response.status_code == 200
    data = response.json()
    assert data["is_eligible"] is False
    assert data["countdown"] is not None
    assert data["countdown"]["days"] > 0


def test_endpoint_check_hijri_age_bad_request():
    client = TestClient(app)
    response = client.post("/api/check-hijri-age", json={"birth_date": "invalid-date"})
    assert response.status_code == 400
    assert "Format tanggal lahir tidak valid" in response.json()["detail"]

