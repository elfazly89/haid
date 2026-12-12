from fiqh.types import Bersuci, Segmen, Status
from helpers import d
from stats import perkiraan_haid_berikutnya, rata_lama_haid, ringkas_siklus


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


# --- ringkas_siklus: layar Statistik ---

def haid(awal, akhir, type="haid_selesai", classification="HAID"):
    return {"start": awal, "end": akhir, "classification": classification, "type": type}


TIGA = [haid("2026-01-01T00:00:00+00:00", "2026-01-07T00:00:00+00:00"),
        haid("2026-01-29T00:00:00+00:00", "2026-02-05T00:00:00+00:00"),
        haid("2026-02-28T00:00:00+00:00", "2026-03-06T00:00:00+00:00")]


def test_ringkas_rata_rata_dan_urutan_terbaru_di_atas():
    s = ringkas_siklus(TIGA, [])
    assert (s["avg_haid_days"], s["avg_cycle_days"], s["avg_suci_days"]) == (6.3, 29.0, 22.5)
    assert [h["cycle_days"] for h in s["history"]] == [None, 30, 28]
    assert s["cycle_count"] == 3


def test_ringkas_kosong():
    s = ringkas_siklus([], [])
    assert s == {"history": [], "avg_haid_days": None, "avg_cycle_days": None,
                 "avg_suci_days": None, "cycle_count": 0}


def test_ringkas_jarak_lebih_90_hari_tidak_dirata():
    s = ringkas_siklus(TIGA + [haid("2026-09-01T00:00:00+00:00", "2026-09-07T00:00:00+00:00")], [])
    assert s["avg_cycle_days"] == 29.0 and s["avg_suci_days"] == 22.5


def test_ringkas_nifas_memutus_siklus():
    nifas = haid("2026-02-10T00:00:00+00:00", "2026-02-20T00:00:00+00:00", "melahirkan", "NIFAS")
    s = ringkas_siklus(TIGA + [nifas], [])
    assert s["avg_cycle_days"] == 28.0 and s["avg_suci_days"] == 22.0


def test_ringkas_riwayat_manual_tanggal_inklusif():
    s = ringkas_siklus([], [{"start": "2026-01-01", "end": "2026-01-07"}])
    assert s["history"][0] == {"start": "2026-01-01", "end": "2026-01-07", "haid_days": 7.0,
                               "cycle_days": None, "source": "manual"}


def test_ringkas_manual_yang_bertumpuk_dengan_log_diabaikan():
    s = ringkas_siklus(TIGA, [{"start": "2026-01-02", "end": "2026-01-08"}])
    assert [h["source"] for h in s["history"]] == ["log", "log", "log"]


def test_ringkas_haid_aktif_ihtiyath_dan_ragu_tidak_dipakai():
    a, b = "2026-01-01T00:00:00+00:00", "2026-01-03T00:00:00+00:00"
    s = ringkas_siklus([haid(a, b, "haid_aktif"), haid(a, b, "ihtiyath_yakin"),
                        haid(a, b, "ragu", "RAGU")], [])
    assert s["cycle_count"] == 0


def test_ringkas_segmen_bersambung_satu_haid():
    s = ringkas_siklus([haid("2026-01-01T00:00:00+00:00", "2026-01-03T00:00:00+00:00"),
                        haid("2026-01-03T00:00:00+00:00", "2026-01-07T00:00:00+00:00")], [])
    assert s["cycle_count"] == 1 and s["history"][0]["haid_days"] == 6.0


def test_ringkas_riwayat_rusak_diabaikan():
    s = ringkas_siklus([], [{"start": "x", "end": "2026-01-07"}, {"start": "2026-01-10", "end": "2026-01-05"}])
    assert s["cycle_count"] == 0


def test_ringkas_jarak_siklus_memakai_tanggal_zona_pengguna():
    # 1 Jan 06:00 WIB dan 29 Jan 08:00 WIB: 28 hari di WIB, 29 bila dihitung dengan tanggal UTC
    s = ringkas_siklus([haid("2025-12-31T23:00:00+00:00", "2026-01-06T23:00:00+00:00"),
                        haid("2026-01-29T01:00:00+00:00", "2026-02-04T01:00:00+00:00")], [],
                       tz_offset_menit=420)
    assert s["avg_cycle_days"] == 28.0
