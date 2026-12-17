from fiqh.engine import evaluate
from fiqh.types import Profil, Status
from helpers import d, darah


def test_mutadah_kembali_ke_kebiasaan():
    h = evaluate([darah(1, 20)], Profil(pernah_haid=True, adat_haid_hari=5), now=d(40))
    assert [(s.status, s.type, s.start, s.end) for s in h.segmen] == [
        (Status.HAID, "mutadah", d(1), d(6)),
        (Status.ISTIHADHAH, "lewat_15hari", d(6), d(21)),
    ]
    assert {s.rule_id for s in h.segmen} == {"mutadah_ghairu_mumayyizah"}


def test_haid_sah_di_siklus_sebelumnya_menjadikan_mutadah():
    h = evaluate([darah(1, 6), darah(30, 49)], Profil(), now=d(60))
    assert [(s.type, s.start, s.end) for s in h.segmen] == [
        ("haid_selesai", d(1), d(7)),
        ("mutadah", d(30), d(36)),  # adat = haid terakhir 6 hari (Mughni 1/288)
        ("lewat_15hari", d(36), d(50)),
    ]


def test_haid_mubtadaah_sebelumnya_tidak_menjadikan_mutadah():
    # Sehari semalam mubtada'ah bukan haid yang terlihat; ia tetap mubtada'ah.
    h = evaluate([darah(1, 20), darah(40, 59)], Profil(adat_haid_hari=4), now=d(70))
    assert [s.type for s in h.segmen] == ["mubtadaah", "lewat_15hari", "mubtadaah", "lewat_15hari"]
    assert h.segmen[2].end == d(41)
