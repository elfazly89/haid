from datetime import date, datetime, timedelta, timezone

from fiqh.engine import evaluate
from fiqh.harian import ke_harian
from fiqh.types import Bersuci, Episode, Profil, Segmen, Status
from helpers import d, darah

utc = timezone.utc


def test_akhir_eksklusif():
    h = evaluate([darah(1, 5)], Profil(), now=d(30))
    assert [x.tanggal.day for x in h.hari] == [1, 2, 3, 4, 5]


def test_tanggal_ikut_zona_pengguna():
    e = Episode("a", datetime(2026, 1, 1, 16, tzinfo=utc), datetime(2026, 1, 3, 16, tzinfo=utc), "dark_red", "haid")
    h = evaluate([e], Profil(tz_offset_menit=420), now=d(30))
    assert h.hari[0].tanggal == date(2026, 1, 1) and h.hari[-1].tanggal == date(2026, 1, 3)


def test_setiap_tanggal_tepat_satu_status():
    h = evaluate([darah(1, 20), darah(40, 44)], Profil(), now=d(60))
    tgl = [x.tanggal for x in h.hari]
    assert tgl == [tgl[0] + timedelta(days=i) for i in range(len(tgl))]


def test_celah_suci_dan_hari_membawa_hukum_segmen():
    h = evaluate([darah(1, 5), darah(30, 34)], Profil(), now=d(60))
    per_tgl = {(x.tanggal - date(2026, 1, 1)).days + 1: x for x in h.hari}
    assert per_tgl[3].status == Status.HAID and per_tgl[3].bersuci == Bersuci.TIDAK_SHALAT
    assert per_tgl[3].rule_id == h.segmen[0].rule_id
    assert per_tgl[10].status == Status.SUCI and per_tgl[10].rule_id == ""
    assert per_tgl[34].status == Status.HAID and len(h.hari) == 34


def _seg(dari, sampai, status):
    return Segmen(d(dari), d(sampai), status, "t", status.value, Bersuci.MANDI, "e")


def test_prioritas_bila_tanggal_kena_dua_segmen():
    urutan = [Status.NIFAS, Status.HAID, Status.RAGU, Status.ISTIHADHAH, Status.SUCI]
    for i, menang in enumerate(urutan):
        for kalah in urutan[i + 1:]:
            for segmen in ([_seg(1, 3, kalah), _seg(2, 4, menang)], [_seg(2, 4, menang), _seg(1, 3, kalah)]):
                hari = ke_harian(segmen, 0)
                assert [x.status for x in hari] == [kalah, menang, menang]
                assert hari[1].rule_id == menang.value


def test_segmen_tengah_hari_menandai_tanggalnya():
    hari = ke_harian([Segmen(d(1, 12), d(2, 1), Status.HAID, "t", "r", Bersuci.TIDAK_SHALAT, "e")], 0)
    assert [x.tanggal.day for x in hari] == [1, 2]


def test_segmen_kosong_tidak_menambah_tanggal():
    hari = ke_harian([_seg(1, 3, Status.HAID), Segmen(d(9), d(9), Status.ISTIHADHAH, "t", "r", Bersuci.WUDHU, "e")], 0)
    assert [x.tanggal.day for x in hari] == [1, 2]


def test_tanpa_segmen():
    assert ke_harian([], 0) == [] and evaluate([], Profil(), now=d(1)).hari == []
