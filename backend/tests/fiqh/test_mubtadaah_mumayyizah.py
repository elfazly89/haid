from fiqh.engine import evaluate
from fiqh.types import Bersuci, Profil, Status
from helpers import d, darah


def test_darah_kuat_haid_darah_lemah_istihadhah():
    h = evaluate([darah(1, 6, "black"), darah(7, 20, "spotting")], Profil(), now=d(40))
    assert [(s.status, s.type, s.start, s.end) for s in h.segmen] == [
        (Status.HAID, "mumayyizah_haid", d(1), d(7)),
        (Status.ISTIHADHAH, "darah_lemah", d(7), d(21)),
    ]
    assert {s.rule_id for s in h.segmen} == {"mubtadaah_mumayyizah"}
    assert h.segmen[1].bersuci == Bersuci.WUDHU


def test_darah_lemah_sebelum_kuat_dicatat_setelah_haid():
    h = evaluate([darah(1, 10, "spotting"), darah(11, 16)], Profil(), now=d(40))
    assert [(s.type, s.start, s.end) for s in h.segmen] == [
        ("mumayyizah_haid", d(11), d(17)),
        ("darah_lemah", d(1), d(11)),
    ]


def test_darah_kuat_tepat_15_hari_masih_tamyiz():
    h = evaluate([darah(1, 15, "black"), darah(16, 20, "spotting")], Profil(), now=d(40))
    assert [(s.type, s.start, s.end) for s in h.segmen] == [
        ("mumayyizah_haid", d(1), d(16)),
        ("darah_lemah", d(16), d(21)),
    ]
