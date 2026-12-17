import random
from datetime import timedelta
from itertools import permutations

import pytest

from fiqh.timeline import jam_keluar, susun_siklus
from fiqh.types import Episode
from helpers import d, darah


def test_jeda_15_hari_memisah_siklus():
    assert len(susun_siklus([darah(1, 5), darah(21, 25)], now=d(30))) == 2


def test_jeda_14_hari_dalam_15_hari_pertama_satu_siklus():
    assert len(susun_siklus([darah(1, 5), darah(12, 30)], now=d(40))) == 1


def test_jeda_14_hari_sesudah_15_hari_pertama_dua_siklus():
    # darah kedua mulai hari ke-20, sesudah 15 hari pertama: tidak mungkin satu haid
    assert len(susun_siklus([darah(1, 5), darah(20, 24)], now=d(30))) == 2


def test_darah_bersambung_di_batas_15_hari_satu_siklus():
    assert len(susun_siklus([darah(1, 15, "black"), darah(16, 20, "spotting")], now=d(30))) == 1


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
def test_kelahiran_membuka_siklus_nifas_baru(jenis):
    # Darah yang kembali setelah suci 15 hari bukan bagian nifas (Raudhah 1/178).
    haid, nifas, sesudah = susun_siklus(
        [darah(1, 3), darah(5, 14, jenis=jenis), darah(30, 32)], now=d(40)
    )
    assert [s.jenis for s in (haid, nifas, sesudah)] == ["haid", "nifas", "haid"]
    assert len(nifas.episodes) == 1 and nifas.episodes[0].event_type == jenis


@pytest.mark.parametrize("jenis", ["melahirkan", "keguguran"])
def test_darah_kembali_dalam_60_hari_sebelum_suci_15_hari_masuk_siklus_nifas(jenis):
    haid, nifas = susun_siklus([darah(1, 3), darah(5, 14, jenis=jenis), darah(29, 31)], now=d(40))
    assert nifas.jenis == "nifas" and len(nifas.episodes) == 2 and nifas.end == d(32)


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
    nifas, = susun_siklus([nol, darah(5, 14, jenis="melahirkan")], now=d(30))
    assert len(nifas.episodes) == 2


def test_catatan_terbuka_ditutup_bila_catatan_berikutnya_14_hari_kemudian():
    s, = susun_siklus([darah(1, None), darah(15, 17)], now=d(30))
    assert s.episodes[0].end == d(15) and not s.masih_keluar


def test_catatan_terbuka_tetap_terbuka_bila_catatan_berikutnya_15_hari_kemudian():
    lama, baru = susun_siklus([darah(1, None), darah(16, 18)], now=d(30))
    assert lama.episodes[0].end is None and lama.masih_keluar and lama.end == d(30)
    assert baru.start == d(16) and not baru.masih_keluar


def test_batas_15_hari_dihitung_dari_awal_catatan_terbuka_yang_digabung():
    s, = susun_siklus([darah(1, 14), darah(13, None), darah(18, 19)], now=d(30))
    assert not s.masih_keluar and s.end == d(20)


@pytest.mark.parametrize("warna_dalam", ["spotting", "black"])
def test_catatan_beda_warna_di_dalam_catatan_lain_membelahnya(warna_dalam):
    luar = darah(1, 7)
    s, = susun_siklus([luar, darah(3, 4, warna_dalam)], now=d(30))
    assert [(e.color, e.start, e.end) for e in s.episodes] == [
        ("dark_red", d(1), d(3)),
        (warna_dalam, d(3), d(5)),
        ("dark_red", d(5), d(8)),
    ]
    sebelum, _, sesudah = s.episodes
    assert sebelum.id == sesudah.id == luar.id
    assert sebelum.event_type == sesudah.event_type == "haid"
    assert jam_keluar(s) == 7 * 24


def test_catatan_bersarang_berawal_sama_tidak_menghilangkan_darah():
    s, = susun_siklus([darah(1, 7), darah(1, 2, "spotting")], now=d(30))
    assert [(e.color, e.start, e.end) for e in s.episodes] == [
        ("spotting", d(1), d(3)),
        ("dark_red", d(3), d(8)),
    ]


@pytest.mark.parametrize(
    "lain",
    [
        [darah(3, 6, "spotting"), darah(5, 8)],
        [darah(3, 6, "spotting"), darah(4, 4, "black")],
        [darah(3, 4, "spotting"), darah(6, 7, "spotting")],
        [darah(3, 6, "spotting"), darah(5, 12, "black")],
        [darah(2, 3, "spotting"), darah(4, 5, "black"), darah(7, 7, "brown")],
    ],
)
def test_jam_darah_tetap_setelah_dirapikan(lain):
    semua = [darah(1, 10), *lain]
    jam = {e.start + timedelta(hours=i) for e in semua for i in range(int((e.end - e.start).total_seconds() // 3600))}
    s, = susun_siklus(semua, now=d(30))
    assert jam_keluar(s) == len(jam)
    assert all(a.end <= b.start for a, b in zip(s.episodes, s.episodes[1:]))


@pytest.mark.parametrize("urutan", [1, -1])
def test_awal_sama_catatan_terbuka_tidak_hilang(urutan):
    catatan = [darah(1, None), darah(1, 2, "spotting")][::urutan]
    s, = susun_siklus(catatan, now=d(10))
    assert s.masih_keluar and s.end == d(10) and jam_keluar(s) == 9 * 24


@pytest.mark.parametrize("urutan", [1, -1])
def test_awal_sama_warna_bersarang_tidak_hilang(urutan):
    catatan = [darah(1, 2, "spotting"), darah(1, 7)][::urutan]
    s, = susun_siklus(catatan, now=d(30))
    assert [(e.color, e.start, e.end) for e in s.episodes] == [
        ("spotting", d(1), d(3)),
        ("dark_red", d(3), d(8)),
    ]


@pytest.mark.parametrize("urutan", [1, -1])
@pytest.mark.parametrize("lemah", ["spotting", "red"])
def test_rentang_sama_warna_kuat_yang_dipakai(urutan, lemah):
    catatan = [darah(1, 3, "black"), darah(1, 3, lemah)][::urutan]
    s, = susun_siklus(catatan, now=d(30))
    assert [e.color for e in s.episodes] == ["black"]


def test_hasil_tidak_bergantung_urutan_masukan():
    catatan = [
        darah(1, None),
        darah(1, 2, "spotting"),
        darah(1, 4, "black"),
        darah(1, 4, "brown"),
        darah(3, 4, "spotting"),
        darah(3, 8),
        darah(3, 3, jenis="melahirkan"),
        darah(30, None, "black"),
        darah(30, None, "spotting"),
    ]
    acuan = susun_siklus(catatan, now=d(40))
    acak = random.Random(0)
    for _ in range(200):
        assert susun_siklus(acak.sample(catatan, len(catatan)), now=d(40)) == acuan


def test_gabungan_dengan_catatan_terbuka_tidak_melupakan_akhir_tertutup():
    s, = susun_siklus([darah(1, 10), darah(3, None), darah(5, 6)], now=d(30))
    assert s.end == d(11) and jam_keluar(s) == 10 * 24 and not s.masih_keluar


def _semua_urutan(catatan, now):
    return [susun_siklus(list(p), now=now) for p in permutations(catatan)]


def test_sisa_belahan_tidak_mengalahkan_catatan_yang_mulai_di_titik_itu():
    catatan = [darah(1, 10, "black"), darah(3, 4, "spotting"), darah(5, 20, "red")]
    for s, in _semua_urutan(catatan, d(40)):
        assert [(e.color, e.start, e.end) for e in s.episodes] == [
            ("black", d(1), d(3)),
            ("spotting", d(3), d(5)),
            ("red", d(5), d(21)),
        ]


def test_sisa_belahan_tidak_menjadi_siklus_haid_di_dalam_nifas():
    catatan = [darah(1, 10, "black"), darah(3, 4, "spotting"), darah(5, 20, jenis="melahirkan")]
    for siklus in _semua_urutan(catatan, d(40)):
        haid, nifas = siklus
        assert (haid.jenis, nifas.jenis) == ("haid", "nifas")
        assert haid.end == nifas.start == d(5) and nifas.end == d(21)
