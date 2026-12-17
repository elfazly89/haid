"""Adat (kebiasaan) dari haid terakhir dan pengulangannya tiap daur. Mughni 1/286-289."""
from datetime import timedelta

from fiqh.adat import Adat, adat_terakhir
from fiqh.engine import evaluate
from fiqh.rules import sisa_suci
from fiqh.types import Profil, Status
from helpers import d, darah


def haid(h):
    return [(s.start, s.end) for s in h.segmen if s.status == Status.HAID]


# --- adat_terakhir ---

def test_adat_dari_profil_bila_belum_ada_haid():
    assert adat_terakhir(Profil(adat_haid_hari=6)) == Adat(6, 24, None)


def test_adat_dari_riwayat_terakhir():
    p = Profil(riwayat=((d(-60), d(-53)), (d(-29), d(-24))))
    # haid 5 hari; suci di antara dua haid terakhir: d(-53)..d(-29) = 24 hari
    assert adat_terakhir(p) == Adat(5, 24, d(-29))


def test_riwayat_tunggal_suci_cadangan_30_dikurangi_haid():
    assert adat_terakhir(Profil(riwayat=((d(-29), d(-24)),))) == Adat(5, 25, None)


def test_riwayat_sesudah_batas_dan_yang_tidak_sah_diabaikan():
    p = Profil(adat_haid_hari=4, riwayat=(
        (d(-40), d(-40, 10)),  # kurang 24 jam
        (d(-30), d(-10)),      # lewat 15 hari
        (d(5), d(10)),         # sesudah darah yang dinilai
    ))
    assert adat_terakhir(p, sebelum=d(1)) == Adat(4, 26, None)


def test_satu_haid_suci_dari_jarak_teramati_sampai_darah():
    # Mughni 1/287; Majmu' 2/426: suci yang mendahului darah menjadi adat suci.
    p = Profil(riwayat=((d(1), d(6)),))
    assert adat_terakhir(p, sebelum=d(21)) == Adat(5, 15, d(1))
    assert adat_terakhir(p, sebelum=d(10)) == Adat(5, 25, None)  # belum 15 hari: cadangan


def test_riwayat_manual_dan_log_yang_tumpang_tindih_satu_haid():
    manual, log = (d(31), d(36)), (d(31, 6), d(36, 3))
    a = adat_terakhir(Profil(riwayat=((d(1), d(6)), manual, log)))
    assert a.mulai == d(31, 6) and a.haid_hari == (d(36, 3) - d(31, 6)) / timedelta(days=1)
    assert a.suci_hari == (d(31, 6) - d(6)) / timedelta(days=1)


def test_suci_kurang_15_hari_tidak_dipakai():
    p = Profil(riwayat=((d(-20), d(-15)), (d(-5), d(0))))
    assert adat_terakhir(p) == Adat(5, 25, None)


# --- brief Task 8 ---

def test_riwayat_5_hari_lalu_darah_20_hari_haid_5_hari():
    h = evaluate([darah(1, 20)], Profil(riwayat=((d(-29), d(-24)),)), now=d(40))
    assert [(s.status, s.type, s.start, s.end) for s in h.segmen] == [
        (Status.HAID, "mutadah", d(1), d(6)),
        (Status.ISTIHADHAH, "lewat_15hari", d(6), d(21)),
    ]


def test_mubtadaah_70_hari_masih_keluar_haid_tiap_30_hari():
    h = evaluate([darah(1, None)], Profil(), now=d(71))
    assert haid(h) == [(d(1), d(2)), (d(31), d(32)), (d(61), d(62))]
    assert [(s.status, s.start, s.end) for s in h.segmen if s.status == Status.ISTIHADHAH] == [
        (Status.ISTIHADHAH, d(2), d(31)), (Status.ISTIHADHAH, d(32), d(61)), (Status.ISTIHADHAH, d(62), d(71))]


def test_mubtadaah_70_hari_berhenti_daur_terakhir_seluruhnya_haid():
    # Mughni 1/289: mubtada'ah dan mu'tadah yang sembuh dalam satu daur sebelum lewat 15 hari,
    # seluruh darah daur itu haid.
    h = evaluate([darah(1, 70)], Profil(), now=d(80))
    assert haid(h) == [(d(1), d(2)), (d(31), d(32)), (d(61), d(71))]
    assert h.segmen[-1].type == "daur_sembuh"


def test_mutadah_7_23_darah_70_hari():
    p = Profil(pernah_haid=True, adat_haid_hari=7)
    h = evaluate([darah(1, 70)], p, now=d(80))
    assert haid(h) == [(d(1), d(8)), (d(31), d(38)), (d(61), d(71))]
    h = evaluate([darah(1, None)], p, now=d(71))
    assert haid(h) == [(d(1), d(8)), (d(31), d(38)), (d(61), d(68))]


def test_daur_berikutnya_lewat_15_hari_kembali_ke_adat():
    h = evaluate([darah(1, 80)], Profil(pernah_haid=True, adat_haid_hari=7), now=d(90))
    assert haid(h) == [(d(1), d(8)), (d(31), d(38)), (d(61), d(68))]


def test_mutadah_7_23_dari_riwayat():
    p = Profil(riwayat=((d(-59), d(-52)), (d(-29), d(-22))))
    h = evaluate([darah(1, None)], p, now=d(71))
    assert haid(h) == [(d(1), d(8)), (d(31), d(38)), (d(61), d(68))]


def test_darah_datang_sebelum_waktu_adat_haid_pada_waktu_adat():
    # Adat 7 hari, daur 30: haid terakhir d(-25), maka waktu adat berikutnya tanggal 5 (Majmu' 2/427).
    p = Profil(riwayat=((d(-55), d(-48)), (d(-25), d(-18))))
    h = evaluate([darah(1, 25)], p, now=d(40))
    assert [(s.status, s.start, s.end) for s in h.segmen] == [
        (Status.ISTIHADHAH, d(1), d(5)),
        (Status.HAID, d(5), d(12)),
        (Status.ISTIHADHAH, d(12), d(26)),
    ]


def test_darah_datang_sesudah_waktu_adat_haid_dari_awal_darah():
    p = Profil(riwayat=((d(-65), d(-58)), (d(-35), d(-28))))  # waktu adat d(-5) sudah lewat
    assert haid(evaluate([darah(1, 25)], p, now=d(40)))[0] == (d(1), d(8))


def test_mumayyizah_adat_di_awal_dan_darah_kuat_jauh_sesudahnya_keduanya_haid():
    # Mughni 1/288-289: di antara adat dan darah kuat ada suci sempurna, keduanya diamalkan.
    eps = [darah(1, 25, "dark_red"), darah(26, 30, "black"), darah(31, 35, "dark_red")]
    h = evaluate(eps, Profil(pernah_haid=True, adat_haid_hari=5), now=d(50))
    assert haid(h) == [(d(1), d(6)), (d(26), d(31))]
    assert [(s.type, s.start, s.end) for s in h.segmen if s.status == Status.ISTIHADHAH] == [
        ("darah_lemah", d(6), d(26)), ("darah_lemah", d(31), d(36))]
    assert {s.rule_id for s in h.segmen} == {"mutadah_mumayyizah"}


def test_mumayyizah_adat_kurang_15_hari_dari_darah_kuat_hanya_tamyiz():
    eps = [darah(1, 19, "dark_red"), darah(20, 24, "black"), darah(25, 35, "dark_red")]
    h = evaluate(eps, Profil(pernah_haid=True, adat_haid_hari=5), now=d(50))
    assert haid(h) == [(d(20), d(25))]


def test_mubtadaah_16_merah_lalu_10_hitam_sehari_semalam_dan_hitam_haid():
    # at-Tahdzib 1/449: di antaranya suci sempurna.
    h = evaluate([darah(1, 16, "dark_red"), darah(17, 26, "black")], Profil(), now=d(50))
    assert haid(h) == [(d(1), d(2)), (d(17), d(27))]
    h = evaluate([darah(1, 15, "dark_red"), darah(16, 30, "black")], Profil(), now=d(50))
    assert haid(h) == [(d(16), d(31))]


def test_lemah_bertahun_sesudah_kuat_tidak_diulang_tiap_daur():
    # Majmu' 2/414: darah lemah sesudah darah kuat suci walau bertahun-tahun.
    h = evaluate([darah(1, 5, "black"), darah(6, 100, "dark_red")], Profil(pernah_haid=True), now=d(120))
    assert haid(h) == [(d(1), d(6))]


def test_daur_tanpa_tamyiz_kembali_ke_adat_dari_tamyiz_sebelumnya():
    eps = [darah(1, 6, "black"), darah(7, 30, "dark_red"), darah(60, 85, "dark_red")]
    h = evaluate(eps, Profil(adat_haid_hari=3), now=d(100))
    assert haid(h) == [(d(1), d(7)), (d(60), d(66))]


def test_haid_terakhir_di_log_menjadi_adat_dan_jaraknya_menjadi_suci():
    # haid 4 hari (1-4), suci 26 hari, haid 4 hari (31-34), lalu darah 40 hari dari 61
    eps = [darah(1, 4), darah(31, 34), darah(61, 100)]
    h = evaluate(eps, Profil(adat_haid_hari=7), now=d(110))
    assert haid(h)[2:] == [(d(61), d(65)), (d(91), d(101))]  # daur terakhir berhenti: seluruhnya haid


def test_haid_mubtadaah_bukan_adat_ia_tetap_mubtadaah():
    # Sehari semalam mubtada'ah hanya kepastian, bukan haid yang terlihat: belum punya adat.
    h = evaluate([darah(1, 20), darah(40, 59)], Profil(adat_haid_hari=4), now=d(70))
    assert haid(h)[1] == (d(40), d(41))
    assert h.segmen[-1].rule_id == "mubtadaah_ghairu_mumayyizah"


def test_daur_terakhir_kurang_24_jam_bukan_haid():
    h = evaluate([darah(1, 30)], Profil(), now=d(50))  # darah berakhir tepat di awal daur kedua
    assert haid(h) == [(d(1), d(2))]
    e = darah(1, 30)
    h = evaluate([e.__class__(e.id, e.start, d(31, 10), e.color, e.event_type)], Profil(), now=d(50))
    assert haid(h) == [(d(1), d(2))]


# --- sisa suci (carry Task 1) ---

def test_darah_5_bersih_14_darah_5():
    # Majmu' 2/426; Mukhtashar Tuhfah 1/138: hari pertama darah kedua menyempurnakan suci 15 hari.
    h = evaluate([darah(1, 5), darah(20, 24)], Profil(), now=d(40))
    assert [(s.status, s.type, s.start, s.end) for s in h.segmen] == [
        (Status.HAID, "haid_selesai", d(1), d(6)),
        (Status.ISTIHADHAH, "sisa_suci", d(20), d(21)),
        (Status.HAID, "haid_selesai", d(21), d(25)),
    ]
    assert {s.rule_id for s in h.segmen} == {"haid_biasa", "sisa_suci"}
    assert sisa_suci.ATURAN.penjelasan in h.penjelasan
    assert set(sisa_suci.ATURAN.rujukan) <= set(h.rujukan)


def test_darah_kedua_seluruhnya_dalam_sisa_suci():
    h = evaluate([darah(1, 3), darah(16, 18)], Profil(), now=d(40))
    assert [(s.status, s.type, s.start, s.end) for s in h.segmen] == [
        (Status.HAID, "haid_selesai", d(1), d(4)),
        (Status.ISTIHADHAH, "sisa_suci", d(16), d(19)),
    ]


def test_darah_kedua_mulai_dalam_15_hari_pertama_tetap_satu_siklus():
    h = evaluate([darah(1, 5), darah(12, 30)], Profil(), now=d(40))
    assert [s.type for s in h.segmen] == ["mubtadaah", "lewat_15hari"]


def test_darah_pertama_kurang_24_jam_tidak_menuntut_sisa_suci():
    singkat = darah(1, 1)
    singkat = singkat.__class__(singkat.id, d(1), d(1, 10), singkat.color, singkat.event_type)
    h = evaluate([singkat, darah(16, 20)], Profil(), now=d(40))
    assert [(s.type, s.start, s.end) for s in h.segmen] == [
        ("kurang_24jam", d(1), d(1, 10)), ("haid_selesai", d(16), d(21))]


def test_sisa_suci_lalu_darah_terus_kembali_ke_adat():
    # Majmu' 2/426 (asahh): sehari istihadhah menyempurnakan suci, 5 hari haid, suci 15, daur 20.
    h = evaluate([darah(1, 5), darah(20, None)], Profil(), now=d(51))
    assert [(s.type, s.start, s.end) for s in h.segmen][:3] == [
        ("haid_selesai", d(1), d(6)), ("sisa_suci", d(20), d(21)), ("mutadah", d(21), d(26))]
    assert haid(h) == [(d(1), d(6)), (d(21), d(26)), (d(41), d(46))]


def test_sisa_suci_tidak_melabeli_hari_bersih():
    setengah = darah(20, 20)
    setengah = setengah.__class__("s", d(20), d(20, 12), "dark_red", "haid")
    h = evaluate([darah(1, 5), setengah, darah(23, 27)], Profil(), now=d(40))
    assert [(s.type, s.start, s.end) for s in h.segmen] == [
        ("haid_selesai", d(1), d(6)), ("sisa_suci", d(20), d(20, 12)), ("haid_selesai", d(23), d(28))]


def test_sisa_suci_tidak_berlaku_untuk_nifas():
    h = evaluate([darah(1, 5), darah(16, 20, jenis="melahirkan")], Profil(), now=d(40))
    assert [s.type for s in h.segmen] == ["haid_selesai", "melahirkan"]


def test_sisa_suci_selama_darah_masih_keluar():
    h = evaluate([darah(1, 5), darah(20, None)], Profil(), now=d(20, 12))
    assert [(s.type, s.start, s.end) for s in h.segmen][1:] == [("sisa_suci", d(20), d(20, 12))]
    assert evaluate([darah(1, 5), darah(20, None)], Profil(), now=d(22)).segmen[-1].type == "haid_aktif"


def test_satu_daur_berarti_satu_haid_untuk_statistik():
    h = evaluate([darah(1, None)], Profil(pernah_haid=True, adat_haid_hari=7), now=d(71))
    assert all(s.end - s.start == timedelta(days=7) for s in h.segmen if s.status == Status.HAID)


# --- server: riwayat manual menjadi sumber adat ---

def test_server_riwayat_manual_tanggal_inklusif_di_zona_pengguna():
    from datetime import datetime, timezone

    from server import user_ke_profil

    wib = timezone(timedelta(hours=7))
    p = user_ke_profil({"previous_haid_periods": [{"start": "2025-12-10", "end": "2025-12-14"}, {"start": "x"}]}, 420)
    assert p.riwayat == ((datetime(2025, 12, 10, tzinfo=wib), datetime(2025, 12, 15, tzinfo=wib)),)
    assert p.pernah_haid


def test_server_lewat_15_hari_memakai_lama_riwayat_manual():
    from server import analyze_cycle

    log = {"id": "l", "start_time": "2026-01-01T00:00:00+00:00", "end_time": "2026-01-21T00:00:00+00:00",
           "color": "dark_red", "event_type": "haid"}
    user = {"kebiasaan_haid_hari": 7, "has_history": False,
            "previous_haid_periods": [{"start": "2025-12-01", "end": "2025-12-04"}]}
    hasil = analyze_cycle([log], user, now=d(30))
    assert [(p["type"], p["end"]) for p in hasil["periods"]][0] == ("mutadah", d(5).isoformat())


# --- dua darah panjang berturut-turut: haid pengembalian ikut mengukur suci ---

def test_mutadah_dua_darah_panjang_suci_diukur_dari_haid_pengembalian():
    h = evaluate([darah(1, 5), darah(31, 110), darah(140, 230)], Profil(), now=d(240))
    assert haid(h)[1:4] == [(d(31), d(36)), (d(61), d(66)), (d(91), d(96))]
    assert haid(h)[4:] == [(d(140), d(145)), (d(170), d(175)), (d(200), d(205)), (d(230), d(231))]


def test_mutadah_daur_sembuh_lalu_darah_panjang_lagi():
    h = evaluate([darah(1, 5), darah(31, 100), darah(130, 199)], Profil(), now=d(210))
    assert haid(h)[1:4] == [(d(31), d(36)), (d(61), d(66)), (d(91), d(101))]
    # adat 10 hari (daur yang sembuh), suci 25 (d66..d91)
    assert haid(h)[4:] == [(d(130), d(140)), (d(165), d(175))]


def test_riwayat_manual_lalu_dua_darah_panjang():
    p = Profil(riwayat=((d(-29), d(-22)),))  # haid 7 hari, berakhir 23 hari sebelum d1
    h = evaluate([darah(1, 70), darah(95, 164)], p, now=d(170))
    assert haid(h)[:3] == [(d(1), d(8)), (d(31), d(38)), (d(61), d(71))]
    assert haid(h)[3][0] == d(95)


def test_mubtadaah_dua_darah_panjang_tetap_mubtadaah():
    h = evaluate([darah(1, 80), darah(100, 170)], Profil(), now=d(180))
    assert haid(h) == [(d(1), d(2)), (d(31), d(32)), (d(61), d(62)),
                       (d(100), d(101)), (d(130), d(131)), (d(160), d(171))]
    assert h.segmen[-1].rule_id == "mubtadaah_ghairu_mumayyizah"


def test_haid_pengembalian_hanya_jarak_bukan_lama():
    p = Profil(adat_haid_hari=6, haid_radd=((d(1), d(8)), (d(31), d(38))))
    assert adat_terakhir(p) == Adat(6, 23, d(31))


def test_simulate_menjelaskan_daur_sembuh():
    from fastapi.testclient import TestClient

    from server import app

    log = {"start_time": d(1).isoformat(), "end_time": d(71).isoformat(), "color": "dark_red", "event_type": "haid"}
    r = TestClient(app).post("/api/simulate", json={"logs": [log], "kebiasaan_haid_hari": 7, "has_history": True})
    teks = r.json()["fiqh_explanations"]
    assert any("daur" in t and "berhenti" in t for t in teks)
    assert not any("tidak melebihi batas maksimal haid 15 hari" in t for t in teks)
