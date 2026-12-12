import pytest

from fiqh.timeline import jam_keluar, susun_siklus
from fiqh.types import Episode
from helpers import d, darah


def test_jeda_15_hari_memisah_siklus():
    assert len(susun_siklus([darah(1, 5), darah(21, 25)], now=d(30))) == 2


def test_jeda_14_hari_satu_siklus():
    assert len(susun_siklus([darah(1, 5), darah(20, 24)], now=d(30))) == 1


def test_catatan_tumpang_tindih_digabung():
    s, = susun_siklus([darah(1, 5), darah(3, 7)], now=d(30))
    assert jam_keluar(s) == 7 * 24


def test_catatan_lupa_dihentikan_ditutup_oleh_catatan_berikutnya():
    s, = susun_siklus([darah(1, None), darah(4, 6)], now=d(30))
    assert s.end == d(7) and not s.masih_keluar


def test_warna_berbeda_catatan_lebih_awal_dipotong():
    s, = susun_siklus([darah(3, 7, "spotting"), darah(1, 5)], now=d(30))
    assert [(e.color, e.start, e.end) for e in s.episodes] == [
        ("dark_red", d(1), d(3)),
        ("spotting", d(3), d(8)),
    ]


def test_masih_keluar_berakhir_di_now():
    s, = susun_siklus([darah(1, None)], now=d(10))
    assert s.masih_keluar and s.end == d(10) and s.start == d(1)
    assert s.episodes[0].end is None
    assert jam_keluar(s) == 9 * 24


@pytest.mark.parametrize("jenis", ["melahirkan", "keguguran"])
def test_kelahiran_membuka_siklus_nifas_berisi_catatan_itu_saja(jenis):
    haid, nifas, sesudah = susun_siklus(
        [darah(1, 3), darah(5, 14, jenis=jenis), darah(16, 18)], now=d(30)
    )
    assert [s.jenis for s in (haid, nifas, sesudah)] == ["haid", "nifas", "haid"]
    assert len(nifas.episodes) == 1 and nifas.episodes[0].event_type == jenis


def test_catatan_haid_terbuka_ditutup_oleh_kelahiran():
    haid, _ = susun_siklus([darah(1, None), darah(5, 14, jenis="melahirkan")], now=d(30))
    assert haid.end == d(5) and not haid.masih_keluar


def test_tanpa_catatan():
    assert susun_siklus([], now=d(1)) == []


def test_catatan_berdurasi_nol_tidak_dibuang():
    nol = Episode("nol", d(1), d(1), "dark_red", "haid")
    s, = susun_siklus([nol, darah(10, 12)], now=d(30))
    assert s.start == d(1) and len(s.episodes) == 2


def test_catatan_berdurasi_nol_bertepatan_dengan_kelahiran_tidak_dibuang():
    nol = Episode("nol", d(5), d(5), "dark_red", "haid")
    assert len(susun_siklus([nol, darah(5, 14, jenis="melahirkan")], now=d(30))) == 2
