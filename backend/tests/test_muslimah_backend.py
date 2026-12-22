"""
Backend test suite for Muslimah Cycle.
Covers: auth (register/login/me/profile), CRUD logs, /analyze fiqh engine.
"""
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import os
import requests

BASE_URL = os.environ.get("BACKEND_URL", "http://localhost:8000")
API = BASE_URL + "/api"


def iso(dt):
    return dt.isoformat()


def now_utc():
    return datetime.now(timezone.utc)


# ----------------------------- helpers -----------------------------
def register_user(birth_date="1995-06-15", kebiasaan=7, password="Tester123!"):
    email = f"test_{uuid.uuid4().hex[:10]}@muslimah-test.com"
    payload = {
        "email": email,
        "password": password,
        "full_name": "Tester " + email[:6],
        "birth_date": birth_date,
        "kebiasaan_haid_hari": kebiasaan,
    }
    r = requests.post(f"{API}/auth/register", json=payload)
    return r, email, password


def auth_headers(token):
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def create_log(token, start_time, end_time=None, color="dark_red", event_type="haid", note=None):
    body = {
        "start_time": iso(start_time),
        "end_time": iso(end_time) if end_time else None,
        "color": color,
        "event_type": event_type,
        "note": note,
    }
    return requests.post(f"{API}/logs", json=body, headers=auth_headers(token))


# ----------------------------- health -----------------------------
class TestHealth:
    def test_root(self):
        r = requests.get(f"{API}/")
        assert r.status_code == 200
        assert "message" in r.json()


# ----------------------------- auth -----------------------------
class TestAuth:
    def test_register_returns_token_and_user(self):
        r, email, _ = register_user()
        assert r.status_code == 201, r.text
        data = r.json()
        assert "access_token" in data and data["token_type"] == "bearer"
        assert data["user"]["email"] == email.lower()
        assert data["user"]["kebiasaan_haid_hari"] == 7

    def test_register_duplicate_email_409(self):
        r1, email, password = register_user()
        assert r1.status_code == 201
        r2 = requests.post(f"{API}/auth/register", json={
            "email": email, "password": password, "full_name": "X"
        })
        assert r2.status_code == 409

    def test_register_short_password_422(self):
        r = requests.post(f"{API}/auth/register", json={
            "email": f"TEST_{uuid.uuid4().hex[:8]}@m.test",
            "password": "abc", "full_name": "Short"
        })
        assert r.status_code == 422

    def test_login_success(self):
        r, email, password = register_user()
        assert r.status_code == 201
        r2 = requests.post(f"{API}/auth/login", json={"email": email, "password": password})
        assert r2.status_code == 200
        assert "access_token" in r2.json()

    def test_login_wrong_password_401(self):
        r, email, _ = register_user()
        r2 = requests.post(f"{API}/auth/login", json={"email": email, "password": "WRONG_PASS"})
        assert r2.status_code == 401

    def test_me_with_token(self):
        r, email, _ = register_user()
        token = r.json()["access_token"]
        r2 = requests.get(f"{API}/auth/me", headers=auth_headers(token))
        assert r2.status_code == 200
        assert r2.json()["email"] == email.lower()

    def test_me_without_token_401(self):
        r = requests.get(f"{API}/auth/me")
        assert r.status_code == 401

    def test_me_invalid_token_401(self):
        r = requests.get(f"{API}/auth/me", headers={"Authorization": "Bearer not-a-token"})
        assert r.status_code == 401

    def test_update_profile(self):
        r, _, _ = register_user()
        token = r.json()["access_token"]
        r2 = requests.put(
            f"{API}/auth/profile",
            json={"full_name": "Updated Name", "kebiasaan_haid_hari": 6},
            headers=auth_headers(token),
        )
        assert r2.status_code == 200
        assert r2.json()["full_name"] == "Updated Name"
        assert r2.json()["kebiasaan_haid_hari"] == 6

    def test_authorization_required_on_logs(self):
        r = requests.get(f"{API}/logs")
        assert r.status_code == 401
        r = requests.get(f"{API}/analyze")
        assert r.status_code == 401


# ----------------------------- logs CRUD -----------------------------
class TestLogsCRUD:
    def _token(self):
        r, _, _ = register_user()
        return r.json()["access_token"]

    def test_create_list_log(self):
        token = self._token()
        start = now_utc() - timedelta(days=3)
        end = now_utc() - timedelta(days=1)
        r = create_log(token, start, end, color="dark_red")
        assert r.status_code == 201, r.text
        log = r.json()
        assert log["color"] == "dark_red"
        # GET verify persistence
        r2 = requests.get(f"{API}/logs", headers=auth_headers(token))
        assert r2.status_code == 200
        items = r2.json()
        assert any(item["id"] == log["id"] for item in items)

    def test_update_log(self):
        token = self._token()
        start = now_utc() - timedelta(days=5)
        r = create_log(token, start, color="brown")
        log_id = r.json()["id"]
        new_end = now_utc() - timedelta(days=2)
        r2 = requests.put(
            f"{API}/logs/{log_id}",
            json={"end_time": iso(new_end), "color": "dark_red", "note": "merah pekat"},
            headers=auth_headers(token),
        )
        assert r2.status_code == 200
        assert r2.json()["color"] == "dark_red"
        assert r2.json()["note"] == "merah pekat"

    def test_stop_endpoint(self):
        token = self._token()
        start = now_utc() - timedelta(hours=6)
        r = create_log(token, start, end_time=None, color="dark_red")
        log_id = r.json()["id"]
        r2 = requests.post(f"{API}/logs/{log_id}/stop", headers=auth_headers(token))
        assert r2.status_code == 200
        assert r2.json()["end_time"] is not None

    def test_delete_log(self):
        token = self._token()
        start = now_utc() - timedelta(days=1)
        r = create_log(token, start, color="spotting")
        log_id = r.json()["id"]
        r2 = requests.delete(f"{API}/logs/{log_id}", headers=auth_headers(token))
        assert r2.status_code == 200
        # verify gone
        r3 = requests.delete(f"{API}/logs/{log_id}", headers=auth_headers(token))
        assert r3.status_code == 404

    def test_age_validation_under_min(self):
        # User aged 5 years -> trying to log haid should 422
        five_year_old = (now_utc() - timedelta(days=5 * 365)).date().isoformat()
        r, _, _ = register_user(birth_date=five_year_old)
        token = r.json()["access_token"]
        start = now_utc() - timedelta(hours=2)
        r2 = create_log(token, start, color="dark_red", event_type="haid")
        assert r2.status_code == 422


# ----------------------------- /analyze engine -----------------------------
class TestAnalyzeEngine:
    def _token(self, birth_date="1995-06-15", kebiasaan=7):
        r, _, _ = register_user(birth_date=birth_date, kebiasaan=kebiasaan)
        return r.json()["access_token"]

    # Case 1: no logs -> SUCI
    def test_no_logs_suci(self):
        token = self._token()
        r = requests.get(f"{API}/analyze", headers=auth_headers(token))
        assert r.status_code == 200
        data = r.json()
        assert data["current_status"] == "SUCI"
        assert data["ibadah"]["shalat"] == "wajib"
        assert data["ibadah"]["puasa"] == "wajib"
        assert data["stats"]["total_cycles"] == 0

    # Case 2: closed haid 6 days, ended 2 days ago -> classification HAID, now SUCI
    def test_closed_haid_now_suci(self):
        token = self._token()
        start = now_utc() - timedelta(days=8)
        end = now_utc() - timedelta(days=2)
        r = create_log(token, start, end, color="dark_red", event_type="haid")
        assert r.status_code == 201, r.text
        a = requests.get(f"{API}/analyze", headers=auth_headers(token)).json()
        assert a["current_status"] == "SUCI"
        assert len(a["periods"]) >= 1
        assert a["periods"][0]["classification"] == "HAID"
        assert a["stats"]["total_cycles"] == 1

    # Case 3: active bleed (end=null) 12 hours -> HAID
    def test_active_bleed_is_haid(self):
        token = self._token()
        start = now_utc() - timedelta(hours=12)
        r = create_log(token, start, None, color="dark_red", event_type="haid")
        assert r.status_code == 201
        a = requests.get(f"{API}/analyze", headers=auth_headers(token)).json()
        assert a["current_status"] == "HAID"
        assert a["ibadah"]["shalat"] == "haram"

    # Case 4: bleed < 24h, stopped -> ISTIHADHOH
    def test_short_bleed_istihadhoh(self):
        token = self._token()
        start = now_utc() - timedelta(hours=12)
        end = now_utc() - timedelta(hours=2)  # 10 hours bleeding
        r = create_log(token, start, end, color="dark_red", event_type="haid")
        assert r.status_code == 201
        a = requests.get(f"{API}/analyze", headers=auth_headers(token)).json()
        # Latest period for this single event
        assert any(p["classification"] == "ISTIHADHOH" for p in a["periods"])
        # since period end is past now, current status is SUCI
        assert a["current_status"] == "SUCI"

    # Case 5: melahirkan event 10 days ago, ongoing -> NIFAS
    def test_nifas_active(self):
        token = self._token()
        start = now_utc() - timedelta(days=10)
        r = create_log(token, start, None, color="dark_red", event_type="melahirkan")
        assert r.status_code == 201, r.text
        a = requests.get(f"{API}/analyze", headers=auth_headers(token)).json()
        assert a["current_status"] == "NIFAS"
        assert a["ibadah"]["shalat"] == "haram"

    # Case 6: >15 days, no color difference, no history -> Mubtada'ah -> 1 day HAID, rest ISTIHADHOH
    def test_mubtadaah_over_15_days(self):
        token = self._token()
        start = now_utc() - timedelta(days=20)
        end = now_utc() - timedelta(days=1)  # 19 days continuous dark_red
        r = create_log(token, start, end, color="dark_red", event_type="haid")
        assert r.status_code == 201
        a = requests.get(f"{API}/analyze", headers=auth_headers(token)).json()
        classifications = [p["classification"] for p in a["periods"]]
        types = [p.get("type") for p in a["periods"]]
        assert "HAID" in classifications
        assert "ISTIHADHOH" in classifications
        # The HAID period should be the mubtadaah type (1 day)
        haid_periods = [p for p in a["periods"] if p["classification"] == "HAID"]
        assert any(p.get("type") in ("mubtadaah", "mutadah") for p in haid_periods)

    # Case 7: >15 days with color difference -> Mumayyizah -> strong = HAID, weak = ISTIHADHOH
    def test_mumayyizah_color_diff(self):
        token = self._token()
        # 6 days dark_red then 14 days spotting (total 20 days)
        s1 = now_utc() - timedelta(days=20)
        e1 = now_utc() - timedelta(days=14)
        s2 = now_utc() - timedelta(days=14)
        e2 = now_utc() - timedelta(days=1)
        r1 = create_log(token, s1, e1, color="dark_red", event_type="haid")
        r2 = create_log(token, s2, e2, color="spotting", event_type="haid")
        assert r1.status_code == 201 and r2.status_code == 201
        a = requests.get(f"{API}/analyze", headers=auth_headers(token)).json()
        haid_periods = [p for p in a["periods"] if p["classification"] == "HAID"]
        ist_periods = [p for p in a["periods"] if p["classification"] == "ISTIHADHOH"]
        assert len(haid_periods) >= 1
        assert len(ist_periods) >= 1
        assert any(p.get("type") == "mumayyizah_haid" for p in haid_periods)
