"""Ingat lama haid, lupa waktunya (Mughni 1/292-293)."""
from datetime import date, timedelta, timezone

from fiqh.engine import evaluate
from fiqh.ihtiyath import klasifikasi
from fiqh.types import Bersuci, Profil, Status
from helpers import d, darah

HAID, SUCI, RAGU = Status.HAID, Status.SUCI, Status.RAGU
WUDHU, MANDI = Bersuci.WUDHU, Bersuci.MANDI


def test_ingat_qadr():
    # "Haidku lima hari di sepuluh hari pertama bulan, dan hari pertama aku suci" (Mughni 1/293).
    r = klasifikasi([(a, a + 4) for a in range(2, 7)], 30)
    assert [s for s, _ in r] == [SUCI] + [RAGU] * 4 + [HAID] + [RAGU] * 4 + [SUCI] * 20
    assert [b for _, b in r[1:5]] == [WUDHU] * 4 and [b for _, b in r[6:10]] == [MANDI] * 4
    assert r[5][1] == Bersuci.TIDAK_SHALAT
    # Sesudah kemungkinan berhenti terakhir: suci yakin, sekali mandi.
    assert r[10] == (SUCI, MANDI) and r[11] == (SUCI, WUDHU)


def profil(**kw):
    base = dict(pernah_haid=True, ingatan="ingat_qadr", daur_mulai=date(2026, 1, 1), daur_hari=30,
                qadr_hari=5, jendela=(2, 10))
    return Profil(**(base | kw))


def test_engine_memetakan_daur_ke_tanggal():
    h = evaluate([darah(1, 40)], profil(), now=d(50))
    assert {s.rule_id for s in h.segmen} == {"ingat_qadr_lupa_waktu"}
    assert [(s.status, s.bersuci, s.start, s.end) for s in h.segmen] == [
        (Status.ISTIHADHAH, WUDHU, d(1), d(2)),
        (RAGU, WUDHU, d(2), d(6)),
        (HAID, Bersuci.TIDAK_SHALAT, d(6), d(7)),
        (RAGU, MANDI, d(7), d(11)),
        (Status.ISTIHADHAH, MANDI, d(11), d(12)),
        (Status.ISTIHADHAH, WUDHU, d(12), d(32)),  # daur kedua mulai d(31)
        (RAGU, WUDHU, d(32), d(36)),
        (HAID, Bersuci.TIDAK_SHALAT, d(36), d(37)),
        (RAGU, MANDI, d(37), d(41)),
    ]
    assert [x.status for x in h.hari][:11] == (
        [Status.ISTIHADHAH] + [RAGU] * 4 + [HAID] + [RAGU] * 4 + [Status.ISTIHADHAH])
    # Hari yakin haid tidak membentuk adat: ia pengembalian, bukan haid yang terlihat.
    assert {s.type for s in h.segmen if s.status == HAID} == {"ihtiyath_haid"}


def test_daur_mulai_sesudah_darah_dihitung_mundur():
    # Daur mulai 31 Januari: 1 Januari adalah hari ke-1 daur sebelumnya.
    h = evaluate([darah(1, 20)], profil(daur_mulai=date(2026, 1, 31)), now=d(40))
    assert [x.status for x in h.hari][5] == HAID


def test_jendela_kosong_berarti_seluruh_daur():
    h = evaluate([darah(1, 20)], profil(jendela=None), now=d(40))
    assert HAID not in {x.status for x in h.hari}
    # Hari ke-1 bisa sesudah haid (26,30) daur sebelumnya; hari ke-6 sesudah (1,5).
    assert [x.bersuci for x in h.hari[:7]] == [MANDI] + [WUDHU] * 4 + [MANDI] * 2


def test_jendela_lebih_pendek_dari_qadr_tidak_sah():
    h = evaluate([darah(1, 20)], profil(jendela=(2, 4)), now=d(40))
    assert {s.rule_id for s in h.segmen} == {"mutahayyirah"} and "jendela" in h.data_kurang


def test_tanggal_menurut_zona_pengguna():
    # Darah mulai 31 Des 20.00 UTC = 1 Jan 03.00 WIB: hari ke-1 daur.
    wib = 7 * 60
    awal = d(1) - timedelta(hours=4)
    from fiqh.types import Episode
    e = Episode("x", awal, d(21), "dark_red", "haid")
    h = evaluate([e], profil(tz_offset_menit=wib), now=d(40))
    assert h.segmen[0].start == awal and h.segmen[0].status == Status.ISTIHADHAH
    assert h.segmen[1].start == d(2) - timedelta(hours=7)
    assert h.hari[0].tanggal == date(2026, 1, 1) and h.hari[5].status == HAID
    assert h.segmen[1].start.astimezone(timezone(timedelta(minutes=wib))).hour == 0
