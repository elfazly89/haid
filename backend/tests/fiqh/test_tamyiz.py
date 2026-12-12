from datetime import timedelta

import pytest

from fiqh.engine import evaluate
from fiqh.tamyiz import cari_tamyiz
from fiqh.timeline import susun_siklus
from fiqh.types import Episode, Profil, Status
from helpers import d, darah


def siklus(*eps, now=None):
    s, = susun_siklus(list(eps), now or d(40))
    return s


def test_kuat_dan_lemah():
    assert cari_tamyiz(siklus(darah(1, 6, "black"), darah(7, 20, "spotting"))) == [(d(1), d(7))]


def test_satu_warna_tanpa_tamyiz():
    assert cari_tamyiz(siklus(darah(1, 20, "black"))) is None
    assert cari_tamyiz(siklus(darah(1, 20, "spotting"))) is None


def test_batas_24_jam():
    lemah = Episode("l", d(2), d(21), "spotting", "haid")
    assert cari_tamyiz(siklus(Episode("k", d(1), d(2), "black", "haid"), lemah)) == [(d(1), d(2))]
    kurang = Episode("k", d(1), d(2) - timedelta(seconds=1), "black", "haid")
    assert cari_tamyiz(siklus(kurang, lemah)) is None


def test_batas_15_hari():
    assert cari_tamyiz(siklus(darah(1, 15, "black"), darah(16, 20, "spotting"))) == [(d(1), d(16))]
    assert cari_tamyiz(siklus(darah(1, 16, "black"), darah(17, 20, "spotting"))) is None


def test_kuat_masih_keluar_berakhir_di_akhir_siklus():
    s = siklus(darah(1, 5, "spotting"), darah(6, None, "black"), now=d(18))
    assert cari_tamyiz(s) == [(d(6), d(18))]


def haid(*eps, now=None):
    h = evaluate(list(eps), Profil(), now=now or d(40))
    return [(s.start, s.end) for s in h.segmen if s.status == Status.HAID]


def test_coklat_kuat_terhadap_kuning():
    assert haid(darah(1, 5, "brown"), darah(6, 20, "yellow")) == [(d(1), d(6))]


def test_hitam_kuat_terhadap_merah_tua():
    assert haid(darah(1, 6, "black"), darah(7, 25, "dark_red")) == [(d(1), d(7))]


def test_belum_lewat_15_hari_hukumnya_tidak_berubah():
    h = evaluate([darah(1, 10), darah(11, None, "spotting")], Profil(), now=d(16))
    assert [(s.type, s.start, s.end) for s in h.segmen] == [("haid_aktif", d(1), d(16))]


def test_lemah_masih_keluar_kurang_15_hari_tetap_tamyiz():
    assert haid(darah(1, 10), darah(11, None, "spotting"), now=d(17)) == [(d(1), d(11))]


def test_darah_berhenti_lemah_kurang_15_hari_tetap_tamyiz():
    assert haid(darah(1, 10, "black"), darah(11, 20, "spotting")) == [(d(1), d(11))]


def test_lemah_kurang_15_hari_lalu_kuat_lagi_bukan_tamyiz():
    s = siklus(darah(1, 10, "black"), darah(11, 18, "spotting"), darah(19, 25, "black"))
    assert cari_tamyiz(s) is None


def test_lemah_15_hari_di_antara_kuat_dua_haid():
    eps = darah(1, 5, "black"), darah(6, 20, "spotting"), darah(21, 25, "black")
    assert haid(*eps) == [(d(1), d(6)), (d(21), d(26))]
    h = evaluate(list(eps), Profil(), now=d(40))
    assert [(s.type, s.start, s.end) for s in h.segmen][2:] == [("darah_lemah", d(6), d(21))]


def test_lemah_14_hari_di_antara_kuat_bukan_tamyiz():
    s = siklus(darah(1, 5, "black"), darah(6, 19, "spotting"), darah(20, 24, "black"))
    assert cari_tamyiz(s) is None


def test_haid_kedua_yang_baru_mulai_tidak_membatalkan_tamyiz():
    eps = darah(1, 5, "black"), darah(6, 20, "spotting"), darah(21, None, "black")
    assert haid(*eps, now=d(21, 2)) == [(d(1), d(6)), (d(21), d(21, 2))]


@pytest.mark.parametrize("pernah_haid", [False, True])
@pytest.mark.parametrize("akhir_kedua", [d(21, 10), d(37)])  # berhenti sebelum 24 jam; 16 hari
def test_darah_kuat_susulan_tidak_sah_tidak_membatalkan_haid_pertama(pernah_haid, akhir_kedua):
    eps = [
        darah(1, 5, "black"),
        darah(6, 20, "spotting"),
        Episode("k2", d(21), akhir_kedua, "black", "haid"),
        Episode("l2", akhir_kedua, d(41), "spotting", "haid"),
    ]
    h = evaluate(eps, Profil(pernah_haid=pernah_haid), now=d(50))
    assert [(s.type, s.start, s.end) for s in h.segmen] == [
        ("mumayyizah_haid", d(1), d(6)),
        ("darah_lemah", d(6), d(41)),
    ]


def test_pasangan_susulan_yang_gagal_tidak_membatalkan_haid_pertama():
    eps = (darah(1, 5, "black"), darah(6, 20, "spotting"), darah(21, 25, "black"),
           darah(26, 33, "spotting"), darah(34, 38, "black"))
    assert haid(*eps, now=d(50)) == [(d(1), d(6))]


def test_kuat_pertama_masih_keluar_setelah_15_hari_lemah():
    # Sehari semalam pertama darah lemah juga haid: ada 15 hari sebelum darah kuat (at-Tahdzib 1/449).
    eps = darah(1, 20, "spotting"), darah(21, None, "black")
    assert haid(*eps, now=d(21, 2)) == [(d(1), d(2)), (d(21), d(21, 2))]


def test_kuat_pertama_masih_keluar_setelah_lemah_kurang_15_hari():
    s = siklus(darah(1, 14, "spotting"), darah(15, None, "black"), now=d(15, 2))
    assert cari_tamyiz(s) is None
