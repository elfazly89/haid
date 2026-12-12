from datetime import timedelta

from fiqh.tamyiz import cari_tamyiz
from fiqh.timeline import susun_siklus
from fiqh.types import Episode
from helpers import d, darah


def siklus(*eps, now=None):
    s, = susun_siklus(list(eps), now or d(40))
    return s


def test_kuat_dan_lemah():
    assert cari_tamyiz(siklus(darah(1, 6, "black"), darah(7, 20, "spotting"))) == (d(1), d(7))


def test_satu_warna_tanpa_tamyiz():
    assert cari_tamyiz(siklus(darah(1, 20, "black"))) is None
    assert cari_tamyiz(siklus(darah(1, 20, "spotting"))) is None


def test_batas_24_jam():
    lemah = Episode("l", d(2), d(21), "spotting", "haid")
    assert cari_tamyiz(siklus(Episode("k", d(1), d(2), "black", "haid"), lemah)) == (d(1), d(2))
    kurang = Episode("k", d(1), d(2) - timedelta(seconds=1), "black", "haid")
    assert cari_tamyiz(siklus(kurang, lemah)) is None


def test_batas_15_hari():
    assert cari_tamyiz(siklus(darah(1, 15, "black"), darah(16, 20, "spotting"))) == (d(1), d(16))
    assert cari_tamyiz(siklus(darah(1, 16, "black"), darah(17, 20, "spotting"))) is None


def test_kuat_masih_keluar_berakhir_di_akhir_siklus():
    s = siklus(darah(1, 5, "spotting"), darah(6, None, "black"), now=d(18))
    assert cari_tamyiz(s) == (d(6), d(18))
