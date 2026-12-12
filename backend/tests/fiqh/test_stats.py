from fiqh.types import Bersuci, Segmen, Status
from helpers import d
from stats import perkiraan_haid_berikutnya, rata_lama_haid


def segmen(dari, sampai, status=Status.HAID, type="haid_selesai"):
    return Segmen(d(dari), d(sampai), status, type, "r", Bersuci.MANDI, "e")


def test_perkiraan_28_hari_setelah_awal_haid():
    assert perkiraan_haid_berikutnya([segmen(1, 7)], [], d(10)) == d(29)


def test_perkiraan_yang_sudah_lewat_tidak_ditampilkan():
    assert perkiraan_haid_berikutnya([segmen(1, 7)], [], d(40)) is None


def test_haid_aktif_dan_selain_haid_tidak_dipakai():
    s = [segmen(1, 7), segmen(8, 9, type="haid_aktif"), segmen(10, 12, status=Status.ISTIHADHAH)]
    assert perkiraan_haid_berikutnya(s, [], d(10)) == d(29)


def test_riwayat_terbaru_jadi_cadangan():
    riwayat = [(d(15), d(20)), (d(2), d(8))]
    assert perkiraan_haid_berikutnya([], riwayat, d(20)) == d(43)
    assert perkiraan_haid_berikutnya([segmen(1, 7)], riwayat, d(40)) == d(43)
    assert perkiraan_haid_berikutnya([], riwayat, d(44)) is None


def test_rata_gabungan_segmen_dan_riwayat():
    # segmen 6 hari; riwayat 8 hari (tanggal inklusif); akhir sebelum awal diabaikan
    riwayat = [(d(1), d(8)), (d(10), d(5))]
    assert rata_lama_haid([segmen(1, 7)], riwayat, 5) == (7.0, 2)


def test_rata_tanpa_data_memakai_cadangan():
    assert rata_lama_haid([segmen(1, 7, type="haid_aktif")], [], 5) == (5, 0)
