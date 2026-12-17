from fiqh.engine import evaluate
from fiqh.types import Profil, Status
from helpers import d, darah


def test_mutadah_mumayyizah_ikut_tamyiz_bukan_kebiasaan():
    p = Profil(pernah_haid=True, adat_haid_hari=3)
    h = evaluate([darah(1, 6, "black"), darah(7, 20, "spotting")], p, now=d(40))
    assert [(s.status, s.type, s.start, s.end) for s in h.segmen] == [
        (Status.HAID, "mumayyizah_haid", d(1), d(7)),
        (Status.ISTIHADHAH, "darah_lemah", d(7), d(21)),
    ]
    assert {s.rule_id for s in h.segmen} == {"mutadah_mumayyizah"}


def test_tanpa_tamyiz_kembali_ke_kebiasaan():
    p = Profil(pernah_haid=True, adat_haid_hari=3)
    h = evaluate([darah(1, 20, "black")], p, now=d(40))
    assert h.segmen[0].rule_id == "mutadah_ghairu_mumayyizah"
