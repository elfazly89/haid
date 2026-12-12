"""Mutahayyirah: lupa lama dan waktu adat (Mughni 1/289-291), dan ingatan tanpa daur (1/293)."""
from datetime import date

from fiqh.engine import evaluate
from fiqh.ihtiyath import klasifikasi
from fiqh.types import Bersuci, Profil, Status
from helpers import d, darah

DAUR_MULAI = date(2026, 1, 1)  # hari ke-1 daur = d(1)


def test_lupa_semua_seluruh_darah_ragu_dan_mandi():
    h = evaluate([darah(1, 20)], Profil(pernah_haid=True, ingatan="lupa_semua"), now=d(40))
    assert [(s.status, s.bersuci, s.start, s.end) for s in h.segmen] == [
        (Status.RAGU, Bersuci.MANDI, d(1), d(21))]
    assert {s.rule_id for s in h.segmen} == {"mutahayyirah"}
    assert {(x.status, x.bersuci) for x in h.hari} == {(Status.RAGU, Bersuci.MANDI)}
    assert "daur" not in h.data_kurang


def test_ingat_qadr_tanpa_daur_dianggap_lupa_semua():
    h = evaluate([darah(1, 20)], Profil(pernah_haid=True, ingatan="ingat_qadr", qadr_hari=5), now=d(40))
    assert {x.status for x in h.hari} == {Status.RAGU} and "daur" in h.data_kurang
    assert {s.rule_id for s in h.segmen} == {"mutahayyirah"}


def test_ingat_waktu_tanpa_daur_dianggap_lupa_semua():
    h = evaluate([darah(1, 20)], Profil(pernah_haid=True, ingatan="ingat_waktu", hari_mulai=1), now=d(40))
    assert {x.status for x in h.hari} == {Status.RAGU} and "daur" in h.data_kurang
    assert "hari_mulai" not in h.data_kurang


def test_ingat_qadr_tanpa_qadr_dianggap_lupa_semua():
    p = Profil(pernah_haid=True, ingatan="ingat_qadr", daur_mulai=DAUR_MULAI, daur_hari=30)
    h = evaluate([darah(1, 20)], p, now=d(40))
    assert {x.status for x in h.hari} == {Status.RAGU} and "qadr_hari" in h.data_kurang


def test_daur_kurang_16_hari_tidak_sah():
    p = Profil(pernah_haid=True, ingatan="ingat_waktu", daur_mulai=DAUR_MULAI, daur_hari=15, hari_mulai=1)
    h = evaluate([darah(1, 20)], p, now=d(40))
    assert {x.status for x in h.hari} == {Status.RAGU} and "daur" in h.data_kurang


def test_tidak_berlaku_bila_darah_berhenti_dalam_15_hari():
    h = evaluate([darah(1, 6)], Profil(pernah_haid=True, ingatan="lupa_semua"), now=d(40))
    assert {s.rule_id for s in h.segmen} == {"haid_biasa"}


def test_tamyiz_didahulukan():
    h = evaluate([darah(1, 5, "black"), darah(6, 25, "spotting")],
                 Profil(pernah_haid=True, ingatan="lupa_semua"), now=d(40))
    assert {s.rule_id for s in h.segmen} == {"mutadah_mumayyizah"}


def test_belum_pernah_haid_tetap_mubtadaah():
    h = evaluate([darah(1, 20)], Profil(ingatan="lupa_semua"), now=d(40))
    assert {s.rule_id for s in h.segmen} == {"mubtadaah_ghairu_mumayyizah"}


def test_ragu_bukan_haid_untuk_adat_dan_jarak_suci():
    # Hari ragu bukan haid: tidak masuk riwayat (adat) dan tidak menjadi haid statistik.
    from stats import rata_lama_haid
    h = evaluate([darah(1, 20), darah(40, 45)], Profil(pernah_haid=True, ingatan="lupa_semua"), now=d(60))
    assert [(s.rule_id, s.status) for s in h.segmen][-1] == ("haid_biasa", Status.HAID)
    periods = [{"start": s.start.isoformat(), "end": s.end.isoformat(), "classification": s.status.value,
                "type": s.type} for s in h.segmen]
    assert rata_lama_haid(periods, [], 7) == (6.0, 1)


def test_klasifikasi_tanpa_kandidat_semua_ragu_mandi():
    assert klasifikasi([], 30) == [(Status.RAGU, Bersuci.MANDI)] * 30


def test_penjelasan_menyebut_larangan_dan_khilaf():
    from fiqh.rules.mutahayyirah import ATURAN
    for kata in ("jima'", "mushaf", "membaca Al-Qur'an", "shalat", "puasa", "khilaf", "menunggu persetujuan"):
        assert kata in ATURAN.penjelasan


def test_haid_terlihat_di_riwayat_menjadikannya_mutadah():
    # Mughni 1/289: mutahayyirah adalah yang lupa adatnya; haid d1-6 diketahui engine.
    h = evaluate([darah(1, 6), darah(40, 70)], Profil(pernah_haid=True, ingatan="lupa_semua"), now=d(80))
    assert [s.rule_id for s in h.segmen][-1] == "mutadah_ghairu_mumayyizah"
    assert Status.RAGU not in {x.status for x in h.hari}


def test_riwayat_isian_menjadikannya_mutadah():
    p = Profil(pernah_haid=True, ingatan="ingat_qadr", qadr_hari=5, riwayat=((d(1), d(6)),))
    h = evaluate([darah(40, 70)], p, now=d(80))
    assert {s.rule_id for s in h.segmen} == {"mutadah_ghairu_mumayyizah"}


def test_darah_terputus_tidak_mandi_di_waktu_bersih():
    # Mughni 1/290-291: yang darahnya terputus tidak wajib mandi di waktu bersih; sekali
    # di hari pertama bersih, karena haid mungkin berhenti di sana.
    h = evaluate([darah(1, 10), darah(13, 25)], Profil(pernah_haid=True, ingatan="lupa_semua"), now=d(40))
    assert [(x.status, x.bersuci) for x in h.hari[9:13]] == [
        (Status.RAGU, Bersuci.MANDI), (Status.RAGU, Bersuci.MANDI),
        (Status.RAGU, Bersuci.WUDHU), (Status.RAGU, Bersuci.MANDI)]
    assert {s.rule_id for s in h.segmen} == {"mutahayyirah"}


def test_ingatan_tidak_dikenal_ditolak():
    import pytest
    with pytest.raises(ValueError, match="ingatan"):
        Profil(ingatan="lupa")
