"""Darah nifas lewat 60 hari: tamyiz, lalu adat nifas, lalu sesaat (Raudhah 1/177-178)."""
from datetime import timedelta

from fiqh.engine import evaluate
from fiqh.types import Episode, Profil, Status
from helpers import d, darah

M = timedelta(minutes=1)
NIFAS, HAID, IST = Status.NIFAS, Status.HAID, Status.ISTIHADHAH


def _ringkas(h):
    return [(s.status, s.type, s.start, s.end) for s in h.segmen]


def test_tanpa_tamyiz_belum_pernah_nifas_sesaat_lalu_daur_mubtadaah():
    h = evaluate([darah(1, 70, jenis="melahirkan")], Profil(), now=d(80))
    assert _ringkas(h) == [
        (NIFAS, "nifas_sesaat", d(1), d(1) + M),
        (IST, "nifas_lewat", d(1) + M, d(30) + M),
        (HAID, "mubtadaah", d(30) + M, d(31) + M),
        (IST, "nifas_lewat", d(31) + M, d(60) + M),
        # daur kedua berhenti sebelum lewat 15 hari: seluruhnya haid (Mughni 1/289, R13)
        (HAID, "daur_sembuh", d(60) + M, d(71)),
    ]
    assert {s.rule_id for s in h.segmen} == {"nifas_lewat_60"}


def test_adat_nifas_40_hari():
    h = evaluate([darah(1, 70, jenis="melahirkan")], Profil(adat_nifas_hari=40), now=d(80))
    assert _ringkas(h) == [
        (NIFAS, "nifas_adat", d(1), d(41)),
        (IST, "nifas_lewat", d(41), d(70)),
        (HAID, "mubtadaah", d(70), d(71)),
    ]


def test_adat_nifas_dari_kelahiran_sebelumnya():
    h = evaluate(
        [darah(1, 40, jenis="melahirkan"), darah(200, 269, jenis="melahirkan")], Profil(), now=d(300)
    )
    assert _ringkas(h)[1:] == [
        (NIFAS, "nifas_adat", d(200), d(240)),
        (IST, "nifas_lewat", d(240), d(269)),
        (HAID, "mubtadaah", d(269), d(270)),
    ]


def test_adat_nifas_ikut_jeda_bersih_dalam_nifas():
    h = evaluate(
        [darah(1, 10, jenis="melahirkan"), darah(14, 18), darah(200, 269, jenis="melahirkan")],
        Profil(), now=d(300),
    )
    assert _ringkas(h)[1] == (NIFAS, "nifas_adat", d(200), d(218))


def test_kelahiran_tanpa_darah_bukan_adat_nifas():
    # Raudhah 1/177: melahirkan tanpa darah tidak menjadi adat; ia mubtada'ah dalam nifas.
    kering = Episode("kering", d(1), d(1), "dark_red", "melahirkan")
    h = evaluate([kering, darah(200, 269, jenis="melahirkan")], Profil(), now=d(300))
    assert [s.type for s in h.segmen if s.status == NIFAS] == ["melahirkan", "nifas_sesaat"]


def test_nifas_sesaat_tidak_menjadi_adat():
    h = evaluate(
        [darah(1, 70, "black", jenis="melahirkan"), darah(200, 269, jenis="melahirkan")],
        Profil(), now=d(300),
    )
    assert [s.type for s in h.segmen if s.status == NIFAS] == ["nifas_sesaat", "nifas_sesaat"]


def test_tamyiz_hitam_30_hari_lalu_flek():
    h = evaluate([darah(1, 30, "black", jenis="melahirkan"), darah(31, 70, "spotting")], Profil(), now=d(80))
    assert _ringkas(h) == [
        (NIFAS, "nifas_tamyiz", d(1), d(31)),
        (IST, "darah_lemah", d(31), d(71)),
    ]


def test_tamyiz_didahulukan_atas_adat_nifas():
    # Majmu' 2/531: mu'tadah mumayyizah, yang ashah tamyiz didahulukan.
    h = evaluate(
        [darah(1, 30, "black", jenis="melahirkan"), darah(31, 70, "spotting")],
        Profil(adat_nifas_hari=40), now=d(80),
    )
    assert _ringkas(h)[0] == (NIFAS, "nifas_tamyiz", d(1), d(31))


def test_darah_kuat_lewat_60_hari_bukan_tamyiz():
    h = evaluate([darah(1, 62, "black", jenis="melahirkan"), darah(63, 70, "spotting")], Profil(), now=d(80))
    assert _ringkas(h)[0] == (NIFAS, "nifas_sesaat", d(1), d(1) + M)


def test_darah_lemah_mendahului_darah_kuat_bukan_tamyiz():
    h = evaluate(
        [darah(1, 5, "spotting", jenis="melahirkan"), darah(6, 40, "black"), darah(41, 70, "spotting")],
        Profil(), now=d(80),
    )
    assert _ringkas(h)[0][1] == "nifas_sesaat"


def test_kelahiran_tanpa_darah_tamyiz_dari_darah_pertama():
    # Majmu' 2/529: nifas dimulai saat darah terlihat; batas 60 hari tetap dari kelahiran.
    kering = Episode("kering", d(1), d(1), "dark_red", "melahirkan")
    h = evaluate([kering, darah(3, 30, "black"), darah(31, 70, "spotting")], Profil(), now=d(80))
    assert [x for x in _ringkas(h) if x[2] != x[3]] == [
        (NIFAS, "nifas_tamyiz", d(3), d(31)),
        (IST, "darah_lemah", d(31), d(71)),
    ]


def test_kelahiran_tanpa_darah_sesaat_dan_adat_dari_darah_pertama():
    kering = Episode("kering", d(1), d(1), "dark_red", "melahirkan")
    h = evaluate([kering, darah(5, 70)], Profil(), now=d(80))
    assert [x for x in _ringkas(h) if x[2] != x[3]][0] == (NIFAS, "nifas_sesaat", d(5), d(5) + M)
    h = evaluate([kering, darah(5, 70)], Profil(adat_nifas_hari=58), now=d(80))
    # adat 58 hari dari darah pertama dipotong pada 60 hari sejak kelahiran
    assert [x for x in _ringkas(h) if x[2] != x[3]][0] == (NIFAS, "nifas_adat", d(5), d(61))


def test_adat_nifas_dihitung_dari_darah_pertama():
    kering = Episode("kering", d(1), d(1), "dark_red", "melahirkan")
    h = evaluate([kering, darah(5, 24), darah(200, 269, jenis="melahirkan")], Profil(), now=d(300))
    assert [(s.type, s.start, s.end) for s in h.segmen if s.status == NIFAS and s.end > s.start] == [
        ("melahirkan", d(5), d(25)), ("nifas_adat", d(200), d(220))]


def test_darah_kuat_susulan_setelah_15_hari_lemah_adalah_haid():
    h = evaluate(
        [darah(1, 30, "black", jenis="melahirkan"), darah(31, 50, "spotting"),
         darah(51, 55, "black"), darah(56, 75, "spotting")],
        Profil(), now=d(80),
    )
    assert _ringkas(h) == [
        (NIFAS, "nifas_tamyiz", d(1), d(31)),
        (IST, "darah_lemah", d(31), d(51)),
        (HAID, "mumayyizah_haid", d(51), d(56)),
        (IST, "darah_lemah", d(56), d(76)),
    ]


def test_adat_nifas_dari_tamyiz():
    h = evaluate(
        [darah(1, 30, "black", jenis="melahirkan"), darah(31, 70, "spotting"),
         darah(200, 269, jenis="melahirkan")],
        Profil(), now=d(300),
    )
    assert [(s.type, s.start, s.end) for s in h.segmen if s.status == NIFAS][1] == ("nifas_adat", d(200), d(230))


def test_mutadah_haid_suci_dan_haid_menurut_adat_sesudah_nifas():
    riwayat = ((d(-60), d(-55)), (d(-30), d(-25)))  # haid 5 hari, suci 25 hari
    h = evaluate([darah(1, 70, jenis="melahirkan")], Profil(riwayat=riwayat), now=d(80))
    assert _ringkas(h) == [
        (NIFAS, "nifas_sesaat", d(1), d(1) + M),
        (IST, "nifas_lewat", d(1) + M, d(26) + M),
        (HAID, "mutadah", d(26) + M, d(31) + M),
        (IST, "nifas_lewat", d(31) + M, d(56) + M),
        (HAID, "daur_sembuh", d(56) + M, d(71)),
    ]


def test_masih_keluar_lewat_60_hari():
    h = evaluate([darah(1, None, jenis="melahirkan")], Profil(), now=d(70))
    assert _ringkas(h) == [
        (NIFAS, "nifas_sesaat", d(1), d(1) + M),
        (IST, "nifas_lewat", d(1) + M, d(30) + M),
        (HAID, "mubtadaah", d(30) + M, d(31) + M),
        (IST, "nifas_lewat", d(31) + M, d(60) + M),
        (HAID, "mubtadaah", d(60) + M, d(61) + M),
        (IST, "nifas_lewat", d(61) + M, d(70)),
    ]


def test_haid_dalam_siklus_nifas_ikut_mengukur_suci_berikutnya():
    h = evaluate([darah(1, 70, jenis="melahirkan"), darah(75, 80)], Profil(), now=d(90))
    assert _ringkas(h)[-1] == (IST, "sisa_suci", d(75), d(81))


def test_haid_dalam_siklus_nifas_menjadikan_pernah_haid():
    h = evaluate([darah(1, 30, "black", jenis="melahirkan"), darah(31, 50, "spotting"),
                  darah(51, 55, "black"), darah(56, 75, "spotting"), darah(120, 140)], Profil(), now=d(150))
    assert h.segmen[-2].type == "mutadah"
