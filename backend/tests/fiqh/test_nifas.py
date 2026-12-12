from fiqh.engine import evaluate
from fiqh.types import Bersuci, Profil, Status
from helpers import d, darah


def test_melahirkan_10_hari_nifas():
    h = evaluate([darah(1, 10, jenis="melahirkan")], Profil(), now=d(40))
    assert [(s.status, s.type, s.start, s.end) for s in h.segmen] == [(Status.NIFAS, "melahirkan", d(1), d(11))]
    assert h.segmen[0].rule_id == "nifas" and h.segmen[0].bersuci == Bersuci.TIDAK_SHALAT


def test_keguguran_type_keguguran():
    h = evaluate([darah(1, 10, jenis="keguguran")], Profil(), now=d(40))
    assert [s.type for s in h.segmen] == ["keguguran"]


def test_lewat_60_hari_sisanya_istihadhah():
    h = evaluate([darah(1, 70, jenis="melahirkan")], Profil(), now=d(80))
    assert [(s.status, s.type, s.start, s.end) for s in h.segmen] == [
        (Status.NIFAS, "melahirkan", d(1), d(61)),
        (Status.ISTIHADHAH, "nifas_lewat", d(61), d(71)),
    ]


def test_nifas_masih_keluar_sampai_now():
    h = evaluate([darah(1, None, jenis="melahirkan")], Profil(), now=d(5))
    assert [(s.start, s.end) for s in h.segmen] == [(d(1), d(5))]


def test_nifas_tidak_menjadikan_mutadah():
    h = evaluate([darah(1, 10, jenis="melahirkan"), darah(40, 59)], Profil(), now=d(70))
    assert [s.type for s in h.segmen] == ["melahirkan", "mubtadaah", "lewat_15hari"]
