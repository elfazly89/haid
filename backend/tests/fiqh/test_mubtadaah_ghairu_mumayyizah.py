from datetime import timedelta

from fiqh.engine import evaluate
from fiqh.types import Episode, Profil, Status
from helpers import d, darah


def test_mubtadaah_ghairu_haid_sehari_semalam():
    h = evaluate([darah(1, 20)], Profil(), now=d(40))
    assert [(s.status, s.start, s.end) for s in h.segmen] == [
        (Status.HAID, d(1), d(2)), (Status.ISTIHADHAH, d(2), d(21))]
    assert [s.type for s in h.segmen] == ["mubtadaah", "lewat_15hari"]
    assert {s.rule_id for s in h.segmen} == {"mubtadaah_ghairu_mumayyizah"}


def test_masih_keluar_lewat_15_hari_sampai_now():
    h = evaluate([darah(1, None)], Profil(), now=d(21))
    assert [(s.type, s.start, s.end) for s in h.segmen] == [
        ("mubtadaah", d(1), d(2)), ("lewat_15hari", d(2), d(21))]


def test_darah_kuat_23_jam_bukan_tamyiz():
    kuat = Episode("k", d(1), d(1, 23), "black", "haid")
    lemah = Episode("l", d(1, 23), d(21), "spotting", "haid")
    h = evaluate([kuat, lemah], Profil(), now=d(40))
    assert [s.type for s in h.segmen] == ["mubtadaah", "lewat_15hari"]


def test_darah_kuat_16_hari_bukan_tamyiz():
    h = evaluate([darah(1, 16, "black"), darah(17, 20, "spotting")], Profil(), now=d(40))
    assert [s.type for s in h.segmen] == ["mubtadaah", "lewat_15hari"]


def test_haid_kurang_24_jam_tidak_menjadikan_mutadah():
    singkat = Episode("s", d(1), d(1, 10), "dark_red", "haid")
    h = evaluate([singkat, darah(30, 49)], Profil(), now=d(60))
    assert [s.type for s in h.segmen] == ["kurang_24jam", "mubtadaah", "lewat_15hari"]
    assert h.segmen[1].end - h.segmen[1].start == timedelta(days=1)
