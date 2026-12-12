from datetime import timedelta

from fiqh.engine import evaluate
from fiqh.types import Bersuci, Episode, Profil, Status
from helpers import d, darah


def ringkas(h):
    return [(s.status, s.type, s.start, s.end) for s in h.segmen]


def catatan(jam):
    return Episode("a", d(1), d(1) + timedelta(hours=jam), "dark_red", "haid")


def test_haid_6_hari_selesai():
    h = evaluate([darah(1, 6)], Profil(), now=d(40))
    assert ringkas(h) == [(Status.HAID, "haid_selesai", d(1), d(7))]
    s, = h.segmen
    assert s.rule_id == "haid_biasa" and s.bersuci == Bersuci.TIDAK_SHALAT and s.event_id == darah(1, 6).id


def test_batas_23_jam_istihadhah():
    h = evaluate([catatan(23)], Profil(), now=d(40))
    assert ringkas(h) == [(Status.ISTIHADHAH, "kurang_24jam", d(1), d(1, 23))]
    assert h.segmen[0].bersuci == Bersuci.WUDHU


def test_batas_24_jam_haid():
    h = evaluate([catatan(24)], Profil(), now=d(40))
    assert ringkas(h) == [(Status.HAID, "haid_selesai", d(1), d(2))]


def test_batas_15_hari_haid():
    h = evaluate([darah(1, 15)], Profil(), now=d(40))
    assert ringkas(h) == [(Status.HAID, "haid_selesai", d(1), d(16))]


def test_batas_16_hari_mustahadhah():
    h = evaluate([darah(1, 16)], Profil(), now=d(40))
    assert [s.status for s in h.segmen] == [Status.HAID, Status.ISTIHADHAH]
    assert h.segmen[0].rule_id != "haid_biasa"


def test_jeda_kurang_15_hari_digabung_jadi_satu_haid():
    h = evaluate([darah(1, 3), darah(9, 11)], Profil(), now=d(40))
    assert ringkas(h) == [(Status.HAID, "haid_selesai", d(1), d(12))]


def test_masih_keluar_haid_aktif_sampai_now():
    h = evaluate([darah(1, None)], Profil(), now=d(1, 12))
    assert ringkas(h) == [(Status.HAID, "haid_aktif", d(1), d(1, 12))]


def test_masih_keluar_kurang_24_jam_tetap_haid_aktif():
    h = evaluate([darah(1, None)], Profil(), now=d(1, 5))
    assert h.segmen[0].type == "haid_aktif"
