from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from fiqh.engine import evaluate
from fiqh.types import Episode, Profil, Status
from fiqh.usia import tanggal_boleh_haid, tanggal_genap_9_hijriyah
from server import analyze_cycle, app, calculate_hijri_age_and_threshold, get_current_user, get_db, is_eligible_haid

LAHIR = date(2015, 5, 10)  # 21 Rajab 1436 H
GENAP = date(2024, 2, 2)  # 21 Rajab 1445 H
BOLEH = GENAP - timedelta(days=15)
SEKARANG = datetime(2026, 1, 1, tzinfo=timezone.utc)


def waktu(tanggal, jam=0):
    return datetime.combine(tanggal, datetime.min.time(), timezone.utc) + timedelta(hours=jam)


def darah(mulai, hari, jenis="haid"):
    return Episode(f"{jenis}_{mulai}", waktu(mulai), waktu(mulai, 24 * hari), "dark_red", jenis)


def test_tanggal():
    assert tanggal_genap_9_hijriyah(LAHIR) == GENAP
    assert tanggal_boleh_haid(LAHIR) == BOLEH


@pytest.mark.parametrize("tanggal, boleh", [(GENAP - timedelta(days=16), False), (BOLEH, True)])
def test_post_logs_dan_cek_usia_sepakat(tanggal, boleh, monkeypatch):
    class Hari(date):
        @classmethod
        def today(cls):
            return tanggal

    monkeypatch.setattr("server.date", Hari)
    assert calculate_hijri_age_and_threshold(LAHIR.isoformat())["is_eligible"] is boleh
    assert is_eligible_haid(LAHIR.isoformat(), waktu(tanggal)) is boleh

    class Db:
        def add(self, _):
            pass

        async def commit(self):
            pass

    app.dependency_overrides[get_current_user] = lambda: {"id": "u", "birth_date": LAHIR.isoformat()}
    app.dependency_overrides[get_db] = lambda: Db()
    try:
        r = TestClient(app).post("/api/logs", json={"start_time": waktu(tanggal).isoformat(), "color": "dark_red"})
    finally:
        app.dependency_overrides.clear()
    assert r.status_code == (201 if boleh else 422), r.text
    assert boleh or "usia minimal haid" in r.json()["detail"]


@pytest.mark.parametrize("hari", [6, 20])
@pytest.mark.parametrize("pernah_haid", [False, True])
def test_siklus_sebelum_usia_bukan_haid(hari, pernah_haid):
    h = evaluate([darah(BOLEH - timedelta(days=30), hari)], Profil(birth_date=LAHIR, pernah_haid=pernah_haid), SEKARANG)
    assert [(s.status, s.type, s.rule_id) for s in h.segmen] == [(Status.ISTIHADHAH, "belum_usia", "usia_haid")]
    assert {x.rule_id for x in h.hari} == {"usia_haid"}


def test_tamyiz_sebelum_usia_tetap_bukan_haid():
    awal = BOLEH - timedelta(days=40)
    lemah = Episode("l", waktu(awal, 144), waktu(awal, 480), "spotting", "haid")
    h = evaluate([darah(awal, 6), lemah], Profil(birth_date=LAHIR), SEKARANG)
    assert [(s.status, s.type) for s in h.segmen] == [(Status.ISTIHADHAH, "belum_usia")]


@pytest.mark.parametrize("sesudah_jam, type_", [(24, "haid_selesai"), (72, "haid_selesai"), (23, "kurang_24jam")])
def test_darah_melintasi_batas_bagian_sesudahnya_dinilai(sesudah_jam, type_):
    ep = Episode("x", waktu(BOLEH, -48), waktu(BOLEH, sesudah_jam), "dark_red", "haid")
    h = evaluate([ep], Profil(birth_date=LAHIR), SEKARANG)
    assert [(s.start, s.end, s.type) for s in h.segmen] == [
        (waktu(BOLEH, -48), waktu(BOLEH), "belum_usia"),
        (waktu(BOLEH), waktu(BOLEH, sesudah_jam), type_),
    ]


def test_darah_melintasi_batas_lewat_15_hari():
    h = evaluate([darah(BOLEH - timedelta(days=3), 23)], Profil(birth_date=LAHIR), SEKARANG)
    assert [(s.start, s.type) for s in h.segmen] == [
        (waktu(BOLEH - timedelta(days=3)), "belum_usia"),
        (waktu(BOLEH), "mubtadaah"),
        (waktu(BOLEH, 24), "lewat_15hari"),
    ]


def test_catatan_terbuka_melintasi_batas():
    ep = Episode("x", waktu(BOLEH, -48), None, "dark_red", "haid")
    h = evaluate([ep], Profil(birth_date=LAHIR), waktu(BOLEH, 72))
    assert [(s.start, s.type) for s in h.segmen] == [(waktu(BOLEH, -48), "belum_usia"), (waktu(BOLEH), "haid_aktif")]


def test_batas_dipotong_di_tengah_malam_zona_pengguna():
    ep = Episode("x", waktu(BOLEH, -48), waktu(BOLEH, 48), "dark_red", "haid")
    h = evaluate([ep], Profil(birth_date=LAHIR, tz_offset_menit=420), SEKARANG)
    assert h.segmen[1].start == waktu(BOLEH, -7)


def test_isian_manual_melintasi_batas_dipotong():
    user = {
        "birth_date": LAHIR.isoformat(), "has_history": True,
        "previous_haid_periods": [{"start": (BOLEH - timedelta(days=3)).isoformat(),
                                   "end": (BOLEH + timedelta(days=4)).isoformat()}],
    }
    assert analyze_cycle([], user, now=SEKARANG)["stats"] == {"avg_haid_days": 5, "total_cycles": 1}
    log = {"id": "a", "start_time": waktu(BOLEH + timedelta(days=40)).isoformat(),
           "end_time": waktu(BOLEH + timedelta(days=60)).isoformat(), "color": "dark_red", "event_type": "haid"}
    haid = [p for p in analyze_cycle([log], user, now=SEKARANG)["periods"] if p["classification"] == "HAID"]
    assert haid[0]["type"] == "mutadah"
    assert datetime.fromisoformat(haid[0]["end"]) - datetime.fromisoformat(haid[0]["start"]) == timedelta(days=5)


@pytest.mark.parametrize("darah_hari", [  # hari ke-0 = tanggal boleh, [awal, akhir)
    [(-10, -9), (1, 3), (8, 10)],
    [(-10, 3), (8, 10)],
    [(-12, 2), (5, 9)],
])
def test_pengelompokan_siklus_dihitung_dari_batas(darah_hari):
    eps = [Episode(str(a), waktu(BOLEH, 24 * a), waktu(BOLEH, 24 * b), "dark_red", "haid") for a, b in darah_hari]
    h = evaluate(eps, Profil(birth_date=LAHIR), SEKARANG)
    sesudah = [s for s in h.segmen if s.start >= waktu(BOLEH)]
    assert {(s.status, s.type) for s in sesudah} == {(Status.HAID, "haid_selesai")}
    assert sesudah[-1].end == waktu(BOLEH, 24 * darah_hari[-1][1])


@pytest.mark.parametrize("lama, baru, percaya", [
    ([-20], [], False),  # hanya isian di bawah usia, lalu dikosongkan
    ([-20], [-30], False),
    ([10], [], True),
    ([], [], True),  # has_history dari sumber lain tetap
    ([], [10], True),
])
def test_ubah_profil_tidak_mewarisi_has_history_di_bawah_usia(lama, baru, percaya):
    def isian(daftar):
        return [{"start": (BOLEH + timedelta(n)).isoformat(), "end": (BOLEH + timedelta(n + 5)).isoformat()}
                for n in daftar]

    user = {"id": "u", "email": "a@b.co", "full_name": "A", "birth_date": LAHIR.isoformat(),
            "has_history": True, "previous_haid_periods": isian(lama)}
    disimpan = {}

    class Db:
        async def execute(self, stmt):
            disimpan.update(stmt.compile().params if stmt.is_dml else {})

            class Hasil:
                def scalars(self):
                    return self

                def first(self):
                    return SimpleNamespace(**{**user, "kebiasaan_haid_hari": 7, "created_at": "x", "hashed_password": "x"})

            return Hasil()

        async def commit(self):
            pass

    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: Db()
    try:
        r = TestClient(app).put("/api/auth/profile", json={"previous_haid_periods": isian(baru)})
    finally:
        app.dependency_overrides.clear()
    assert r.status_code == 200, r.text
    assert disimpan["has_history"] is percaya


def test_tepat_di_tanggal_boleh_haid_biasa():
    h = evaluate([darah(BOLEH, 6)], Profil(birth_date=LAHIR), SEKARANG)
    assert [s.type for s in h.segmen] == ["haid_selesai"]


def test_tanggal_mengikuti_zona_pengguna():
    ep = Episode("x", waktu(BOLEH, -1), waktu(BOLEH, 100), "dark_red", "haid")  # 06.00 WIB di BOLEH
    assert evaluate([ep], Profil(birth_date=LAHIR, tz_offset_menit=420), SEKARANG).segmen[0].type == "haid_selesai"
    assert evaluate([ep], Profil(birth_date=LAHIR), SEKARANG).segmen[0].type == "belum_usia"


def test_tidak_menjadi_adat_dan_tidak_memotong_suci():
    awal = BOLEH - timedelta(days=12)
    h = evaluate([darah(awal, 6), darah(BOLEH + timedelta(days=5), 20)], Profil(birth_date=LAHIR), SEKARANG)
    assert [s.rule_id for s in h.segmen][:1] == ["usia_haid"]
    assert {s.rule_id for s in h.segmen[1:]} == {"mubtadaah_ghairu_mumayyizah"}


def test_nifas_tidak_terpengaruh():
    h = evaluate([darah(BOLEH - timedelta(days=60), 10, "melahirkan")], Profil(birth_date=LAHIR), SEKARANG)
    assert [s.status for s in h.segmen] == [Status.NIFAS]


@pytest.mark.parametrize("lahir", [None, date(1900, 1, 1)])
def test_tanpa_tanggal_lahir_atau_di_luar_kalender_tidak_dibatasi(lahir):
    h = evaluate([darah(BOLEH - timedelta(days=100), 6)], Profil(birth_date=lahir), SEKARANG)
    assert [s.type for s in h.segmen] == ["haid_selesai"]


def test_statistik_mengabaikan_haid_dan_isian_sebelum_usia():
    awal = BOLEH - timedelta(days=40)
    user = {
        "birth_date": LAHIR.isoformat(),
        "kebiasaan_haid_hari": 7,
        "has_history": True,
        "previous_haid_periods": [{"start": awal.isoformat(), "end": (awal + timedelta(days=9)).isoformat()}],
    }
    log = {"id": "a", "start_time": waktu(BOLEH - timedelta(days=10)).isoformat(),
           "end_time": waktu(BOLEH - timedelta(days=5)).isoformat(), "color": "dark_red", "event_type": "haid"}
    for logs in ([], [log]):
        hasil = analyze_cycle(logs, user, now=SEKARANG)
        assert hasil["stats"] == {"avg_haid_days": 7, "total_cycles": 0}
    # isian sebelum usia tidak menjadikannya mu'tadah
    panjang = dict(log, start_time=waktu(BOLEH).isoformat(), end_time=waktu(BOLEH, 480).isoformat())
    assert analyze_cycle([panjang], user, now=SEKARANG)["periods"][0]["type"] == "mubtadaah"


def test_simulasi_menjelaskan_belum_usia():
    r = TestClient(app).post("/api/simulate", json={
        "birth_date": LAHIR.isoformat(),
        "logs": [{"start_time": "2023-06-01T00:00:00Z", "end_time": "2023-06-07T00:00:00Z"}],
    }).json()
    assert r["current_status"] == "ISTIHADHOH"
    assert "sebelum usia minimal haid" in r["fiqh_explanations"][0]
    assert "menunggu persetujuan" in r["fiqh_explanations"][0]
