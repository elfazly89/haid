from fiqh.engine import evaluate
from fiqh.timeline import susun_siklus
from fiqh.types import Bersuci, Episode, Profil, Status
from helpers import d, darah


def _ringkas(h):
    return [(s.status, s.type, s.start, s.end) for s in h.segmen]


def test_melahirkan_10_hari_nifas():
    h = evaluate([darah(1, 10, jenis="melahirkan")], Profil(), now=d(40))
    assert _ringkas(h) == [(Status.NIFAS, "melahirkan", d(1), d(11))]
    assert h.segmen[0].rule_id == "nifas" and h.segmen[0].bersuci == Bersuci.TIDAK_SHALAT


def test_keguguran_type_keguguran():
    h = evaluate([darah(1, 10, jenis="keguguran")], Profil(), now=d(40))
    assert [s.type for s in h.segmen] == ["keguguran"]


def test_nifas_masih_keluar_sampai_now():
    h = evaluate([darah(1, None, jenis="melahirkan")], Profil(), now=d(5))
    assert [(s.start, s.end) for s in h.segmen] == [(d(1), d(5))]


def test_darah_kembali_sebelum_suci_15_hari_tetap_nifas_termasuk_jedanya():
    h = evaluate([darah(1, 10, jenis="melahirkan"), darah(14, 18)], Profil(), now=d(40))
    assert _ringkas(h) == [(Status.NIFAS, "melahirkan", d(1), d(19))]
    assert {x.tanggal.day: x.status for x in h.hari} == {n: Status.NIFAS for n in range(1, 19)}


def test_darah_kembali_14_hari_setelah_nifas_berhenti_masih_nifas():
    h = evaluate([darah(1, 10, jenis="melahirkan"), darah(25, 29)], Profil(), now=d(40))
    assert _ringkas(h) == [(Status.NIFAS, "melahirkan", d(1), d(30))]


def test_darah_kembali_setelah_suci_15_hari_adalah_haid():
    h = evaluate([darah(1, 10, jenis="melahirkan"), darah(26, 30)], Profil(), now=d(40))
    assert _ringkas(h) == [
        (Status.NIFAS, "melahirkan", d(1), d(11)),
        (Status.HAID, "haid_selesai", d(26), d(31)),
    ]


def test_darah_kembali_kurang_24_jam_setelah_suci_15_hari_bukan_nifas():
    # Raudhah 1/178: darah kembali yang kurang dari sehari semalam, yang ashah darah fasad.
    sebentar = Episode("x", d(26), d(26, 12), "dark_red", "haid")
    h = evaluate([darah(1, 10, jenis="melahirkan"), sebentar], Profil(), now=d(40))
    assert _ringkas(h)[1] == (Status.ISTIHADHAH, "kurang_24jam", d(26), d(26, 12))


def test_kelahiran_tanpa_darah_nifas_mulai_saat_darah_terlihat():
    # Majmu' 2/529: melahirkan tanpa darah lalu darah dalam 15 hari: nifas sejak darah terlihat.
    kering = Episode("kering", d(1), d(1), "dark_red", "melahirkan")
    h = evaluate([kering, darah(5, 20)], Profil(), now=d(40))
    assert [x for x in _ringkas(h) if x[2] != x[3]] == [(Status.NIFAS, "melahirkan", d(5), d(21))]
    assert h.hari[0].tanggal.day == 5


def test_kelahiran_tanpa_darah_lalu_darah_setelah_15_hari_adalah_haid():
    kering = Episode("kering", d(1), d(1), "dark_red", "melahirkan")
    h = evaluate([kering, darah(17, 21)], Profil(), now=d(40))
    assert [x for x in _ringkas(h) if x[2] != x[3]] == [(Status.HAID, "haid_selesai", d(17), d(22))]


def test_catatan_mulai_setelah_60_hari_tidak_masuk_nifas_walau_jeda_kurang_15_hari():
    # Majmu' 2/386 (al-Mutawalli): nifas 60 hari berhenti lalu darah kembali sebelum 15
    # hari, yang ashah haid.
    h = evaluate([darah(1, 55, jenis="melahirkan"), darah(62, 66)], Profil(), now=d(80))
    assert _ringkas(h) == [
        (Status.NIFAS, "melahirkan", d(1), d(56)),
        (Status.HAID, "haid_selesai", d(62), d(67)),
    ]


def test_catatan_bersambung_melewati_60_hari_tetap_satu_darah_nifas():
    nifas, = susun_siklus([darah(1, 50, jenis="melahirkan"), darah(51, 70)], now=d(80))
    assert nifas.jenis == "nifas" and nifas.end == d(71)


def test_kelahiran_baru_selalu_membuka_siklus_baru():
    a, b = susun_siklus([darah(1, 10, jenis="melahirkan"), darah(12, 20, jenis="keguguran")], now=d(80))
    assert (a.end, b.start) == (d(11), d(12))


def test_kelahiran_di_dalam_catatan_haid_tidak_membuang_ekor_haid():
    # Ledger Task 2: dulu ekor catatan haid sesudah catatan kelahiran hilang.
    h = evaluate([darah(1, 20), darah(5, 8, jenis="melahirkan")], Profil(), now=d(40))
    assert _ringkas(h) == [
        (Status.HAID, "haid_selesai", d(1), d(5)),
        (Status.NIFAS, "melahirkan", d(5), d(21)),
    ]


def test_haid_dalam_siklus_nifas_tidak_menjadikan_mutadah():
    h = evaluate([darah(1, 10, jenis="melahirkan"), darah(40, 59)], Profil(), now=d(70))
    assert [s.type for s in h.segmen] == ["melahirkan", "mubtadaah", "lewat_15hari"]
