"""
Tests for new feature: previous_haid_periods (riwayat haid sebelumnya)
- Register dengan/ tanpa previous_haid_periods
- PUT /api/auth/profile update / clear
- /analyze: stats & next_haid_estimate dari prev periods (no logs)
- /analyze: gabungan log + prev periods
- Mu'tadah vs Mubtada'ah klasifikasi >15 hari
- user_to_out: previous_haid_periods include di /me & login
- Validasi format invalid (string only) -> 422
"""
import uuid
from datetime import datetime, timedelta, timezone

import os
import requests

BASE_URL = os.environ.get("BACKEND_URL", "http://localhost:8000")
API = BASE_URL + "/api"


def iso(dt):
    return dt.isoformat()


def now_utc():
    return datetime.now(timezone.utc)


def _email():
    return f"test_{uuid.uuid4().hex[:10]}@muslimah-test.com"


def register(prev_periods=None, kebiasaan=7, birth_date="1995-06-15"):
    payload = {
        "email": _email(),
        "password": "Tester123!",
        "full_name": "PrevHaid Tester",
        "birth_date": birth_date,
        "kebiasaan_haid_hari": kebiasaan,
    }
    if prev_periods is not None:
        payload["previous_haid_periods"] = prev_periods
    r = requests.post(f"{API}/auth/register", json=payload)
    return r


def auth(token):
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


# ------------- Register with previous_haid_periods -------------
class TestRegisterPreviousPeriods:
    def test_register_with_previous_periods_sets_history_true(self):
        r = register(prev_periods=[{"start": "2026-04-01", "end": "2026-04-07"}])
        assert r.status_code == 201, r.text
        user = r.json()["user"]
        assert user["has_history"] is True
        assert len(user["previous_haid_periods"]) == 1
        assert user["previous_haid_periods"][0]["start"] == "2026-04-01"
        assert user["previous_haid_periods"][0]["end"] == "2026-04-07"

    def test_register_without_previous_periods_history_false(self):
        r = register(prev_periods=None)
        assert r.status_code == 201
        user = r.json()["user"]
        assert user["has_history"] is False
        assert user["previous_haid_periods"] == []

    def test_register_with_empty_list_history_false(self):
        r = register(prev_periods=[])
        assert r.status_code == 201
        user = r.json()["user"]
        assert user["has_history"] is False
        assert user["previous_haid_periods"] == []

    def test_register_invalid_period_format_422(self):
        # start must be string (YYYY-MM-DD), pass integer -> Pydantic 422
        payload = {
            "email": _email(),
            "password": "Tester123!",
            "full_name": "X",
            "previous_haid_periods": [{"start": 12345, "end": ["bad"]}],
        }
        r = requests.post(f"{API}/auth/register", json=payload)
        assert r.status_code == 422


# ------------- PUT /auth/profile -------------
class TestProfileUpdatePreviousPeriods:
    def test_update_profile_set_periods(self):
        r = register()
        token = r.json()["access_token"]
        periods = [
            {"start": "2026-03-01", "end": "2026-03-06"},
            {"start": "2026-04-01", "end": "2026-04-07"},
        ]
        r2 = requests.put(
            f"{API}/auth/profile",
            json={"previous_haid_periods": periods},
            headers=auth(token),
        )
        assert r2.status_code == 200, r2.text
        user = r2.json()
        assert user["has_history"] is True
        assert len(user["previous_haid_periods"]) == 2
        # Verify persistence via /me
        me = requests.get(f"{API}/auth/me", headers=auth(token)).json()
        assert len(me["previous_haid_periods"]) == 2

    def test_update_profile_clear_periods_preserves_history(self):
        # Step 1: register with periods (has_history=True)
        r = register(prev_periods=[{"start": "2026-04-01", "end": "2026-04-07"}])
        token = r.json()["access_token"]
        assert r.json()["user"]["has_history"] is True

        # Step 2: clear periods via PUT
        r2 = requests.put(
            f"{API}/auth/profile",
            json={"previous_haid_periods": []},
            headers=auth(token),
        )
        assert r2.status_code == 200
        user = r2.json()
        assert user["previous_haid_periods"] == []
        # has_history should still be True (preserved)
        assert user["has_history"] is True


# ------------- /auth/me & login include previous_haid_periods -------------
class TestUserOutShape:
    def test_me_includes_previous_haid_periods_field(self):
        r = register()
        token = r.json()["access_token"]
        me = requests.get(f"{API}/auth/me", headers=auth(token)).json()
        assert "previous_haid_periods" in me
        assert me["previous_haid_periods"] == []
        assert me["has_history"] is False

    def test_login_response_includes_previous_haid_periods(self):
        r = register(prev_periods=[{"start": "2026-04-01", "end": "2026-04-07"}])
        email = r.json()["user"]["email"]
        r2 = requests.post(
            f"{API}/auth/login",
            json={"email": email, "password": "Tester123!"},
        )
        assert r2.status_code == 200
        user = r2.json()["user"]
        assert "previous_haid_periods" in user
        assert len(user["previous_haid_periods"]) == 1


# ------------- /analyze with previous_haid_periods, no logs -------------
class TestAnalyzeWithPrevPeriodsNoLogs:
    def test_stats_from_prev_periods_only(self):
        # 2 prev periods: 7 days and 5 days inclusive
        prev = [
            {"start": "2025-12-01", "end": "2025-12-07"},  # 7 days
            {"start": "2026-01-01", "end": "2026-01-05"},  # 5 days
        ]
        r = register(prev_periods=prev)
        assert r.status_code == 201
        token = r.json()["access_token"]
        a = requests.get(f"{API}/analyze", headers=auth(token)).json()
        assert a["current_status"] == "SUCI"
        assert a["stats"]["total_cycles"] == 2
        # avg = (7 + 5) / 2 = 6.0
        assert abs(a["stats"]["avg_haid_days"] - 6.0) < 0.1

    def test_next_haid_estimate_future_from_prev_periods(self):
        # Latest prev start is 5 days ago -> next est = +28 days from start = ~23d future
        latest_start = (now_utc() - timedelta(days=5)).date().isoformat()
        latest_end = (now_utc() - timedelta(days=1)).date().isoformat()
        prev = [{"start": latest_start, "end": latest_end}]
        r = register(prev_periods=prev)
        token = r.json()["access_token"]
        a = requests.get(f"{API}/analyze", headers=auth(token)).json()
        assert a["next_haid_estimate"] is not None
        # parse the estimate, should be ~23 days in future
        est = datetime.fromisoformat(a["next_haid_estimate"].replace("Z", "+00:00"))
        if est.tzinfo is None:
            est = est.replace(tzinfo=timezone.utc)
        delta_days = (est - now_utc()).total_seconds() / 86400
        assert 20 < delta_days < 25

    def test_next_haid_estimate_null_if_past(self):
        # last_prev_start way in the past -> +28d is also past -> null
        prev = [{"start": "2024-01-01", "end": "2024-01-07"}]
        r = register(prev_periods=prev)
        token = r.json()["access_token"]
        a = requests.get(f"{API}/analyze", headers=auth(token)).json()
        assert a["next_haid_estimate"] is None


# ------------- Combined logs + prev periods -------------
class TestAnalyzeCombined:
    def test_total_cycles_accumulates_logs_and_prev(self):
        prev = [
            {"start": "2025-11-01", "end": "2025-11-06"},  # 6 days
            {"start": "2025-12-01", "end": "2025-12-07"},  # 7 days
        ]
        r = register(prev_periods=prev)
        token = r.json()["access_token"]
        # Add 1 closed haid log (6 days), ended 2 days ago
        start = now_utc() - timedelta(days=8)
        end = now_utc() - timedelta(days=2)
        body = {
            "start_time": iso(start),
            "end_time": iso(end),
            "color": "dark_red",
            "event_type": "haid",
        }
        rl = requests.post(f"{API}/logs", json=body, headers=auth(token))
        assert rl.status_code == 201
        a = requests.get(f"{API}/analyze", headers=auth(token)).json()
        # total_cycles = 2 (prev) + 1 (log) = 3
        assert a["stats"]["total_cycles"] == 3
        # avg includes all 3 durations
        assert a["stats"]["avg_haid_days"] > 0


# ------------- Mu'tadah vs Mubtada'ah classification -------------
class TestMutadahVsMubtadaah:
    def test_mutadah_with_previous_periods(self):
        # User WITH previous_haid_periods, kebiasaan=7
        prev = [{"start": "2026-01-01", "end": "2026-01-07"}]
        r = register(prev_periods=prev, kebiasaan=7)
        assert r.status_code == 201
        token = r.json()["access_token"]
        # log: 20 days ago to 2 days ago (18 days continuous, > 15)
        start = now_utc() - timedelta(days=20)
        end = now_utc() - timedelta(days=2)
        body = {
            "start_time": iso(start),
            "end_time": iso(end),
            "color": "dark_red",
            "event_type": "haid",
        }
        rl = requests.post(f"{API}/logs", json=body, headers=auth(token))
        assert rl.status_code == 201, rl.text
        a = requests.get(f"{API}/analyze", headers=auth(token)).json()
        # Should classify as mutadah (history exists)
        haid_periods = [p for p in a["periods"] if p["classification"] == "HAID"]
        ist_periods = [p for p in a["periods"] if p["classification"] == "ISTIHADHOH"]
        assert len(haid_periods) >= 1
        assert haid_periods[0]["type"] == "mutadah", f"expected mutadah, got {haid_periods[0]['type']}"
        # Duration of HAID should match kebiasaan (7 days)
        hs = datetime.fromisoformat(haid_periods[0]["start"].replace("Z", "+00:00"))
        he = datetime.fromisoformat(haid_periods[0]["end"].replace("Z", "+00:00"))
        dur_days = (he - hs).total_seconds() / 86400
        assert 6.9 < dur_days < 7.1, f"expected ~7 days, got {dur_days}"
        # ISTIHADHOH lewat_15hari
        assert any(p.get("type") == "lewat_15hari" for p in ist_periods)

    def test_mubtadaah_without_previous_periods(self):
        # User WITHOUT previous periods
        r = register(prev_periods=None)
        token = r.json()["access_token"]
        start = now_utc() - timedelta(days=20)
        end = now_utc() - timedelta(days=1)
        body = {
            "start_time": iso(start),
            "end_time": iso(end),
            "color": "dark_red",
            "event_type": "haid",
        }
        rl = requests.post(f"{API}/logs", json=body, headers=auth(token))
        assert rl.status_code == 201
        a = requests.get(f"{API}/analyze", headers=auth(token)).json()
        haid_periods = [p for p in a["periods"] if p["classification"] == "HAID"]
        assert len(haid_periods) >= 1
        assert haid_periods[0]["type"] == "mubtadaah"
        hs = datetime.fromisoformat(haid_periods[0]["start"].replace("Z", "+00:00"))
        he = datetime.fromisoformat(haid_periods[0]["end"].replace("Z", "+00:00"))
        dur_days = (he - hs).total_seconds() / 86400
        # mubtadaah = 1 day
        assert 0.9 < dur_days < 1.1, f"expected ~1 day, got {dur_days}"
