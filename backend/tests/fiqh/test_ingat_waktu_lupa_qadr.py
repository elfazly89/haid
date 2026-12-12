"""Ingat waktu mulai haid, lupa lamanya (Mughni 1/292-293)."""
from datetime import date

from fiqh.engine import evaluate
from fiqh.ihtiyath import klasifikasi
from fiqh.types import Bersuci, Profil, Status
from helpers import d, darah

HAID, SUCI, RAGU = Status.HAID, Status.SUCI, Status.RAGU
MANDI = Bersuci.MANDI


def test_ingat_waktu():
    # "Haidku mulai awal bulan": sehari semalam haid yakin, separuh kedua suci yakin,
    # di antaranya mungkin haid, suci, dan berhenti (Mughni 1/293).
    r = klasifikasi([(1, n) for n in range(1, 16)], 30)
    assert [s for s, _ in r] == [HAID] + [RAGU] * 14 + [SUCI] * 15
    assert all(b == MANDI for _, b in r[1:15])
    assert r[15] == (SUCI, MANDI) and r[16] == (SUCI, Bersuci.WUDHU)


def profil(**kw):
    base = dict(pernah_haid=True, ingatan="ingat_waktu", daur_mulai=date(2026, 1, 1), daur_hari=30, hari_mulai=1)
    return Profil(**(base | kw))


def test_engine_ingat_waktu():
    h = evaluate([darah(1, 20)], profil(), now=d(40))
    assert {s.rule_id for s in h.segmen} == {"ingat_waktu_lupa_qadr"}
    assert [(s.status, s.bersuci, s.start, s.end) for s in h.segmen] == [
        (HAID, Bersuci.TIDAK_SHALAT, d(1), d(2)),
        (RAGU, MANDI, d(2), d(16)),
        (Status.ISTIHADHAH, MANDI, d(16), d(17)),
        (Status.ISTIHADHAH, Bersuci.WUDHU, d(17), d(21)),
    ]


def test_daur_pendek_membatasi_lama_haid():
    # Daur 20 hari: haid paling lama 5 hari agar suci 15 hari.
    h = evaluate([darah(1, 20)], profil(daur_hari=20), now=d(40))
    assert [x.status for x in h.hari] == [HAID] + [RAGU] * 4 + [Status.ISTIHADHAH] * 15


def test_hari_mulai_di_luar_daur_tidak_sah():
    h = evaluate([darah(1, 20)], profil(hari_mulai=31), now=d(40))
    assert {s.rule_id for s in h.segmen} == {"mutahayyirah"} and "hari_mulai" in h.data_kurang


def test_haid_melintasi_akhir_daur():
    # Mulai hari ke-28 dari daur 30: hari ke-1 dan seterusnya di daur berikutnya bisa haid.
    # Sebelum hari ke-28 pertama tidak ada kandidat: darah belum keluar di daur sebelumnya.
    h = evaluate([darah(1, 50)], profil(hari_mulai=28), now=d(60))
    st = [x.status for x in h.hari]
    assert st[:27] == [Status.ISTIHADHAH] * 27
    assert st[27] == HAID and st[28:42] == [RAGU] * 14 and st[42] == Status.ISTIHADHAH


def test_darah_mulai_malam_haid_yakin_24_jam():
    # Darah mulai pukul 20.00 hari ke-1: haid yakin 24 jam darinya, bukan 4 jam.
    from fiqh.types import Episode
    e = Episode("x", d(1, 20), d(21), "dark_red", "haid")
    h = evaluate([e], profil(), now=d(40))
    assert [(s.status, s.start, s.end) for s in h.segmen[:3]] == [
        (HAID, d(1, 20), d(2, 20)), (RAGU, d(2, 20), d(16, 20)), (Status.ISTIHADHAH, d(16, 20), d(17))]
    # Ragu: mandi tiap fardhu; hari suci yakin pertama: mandi sekali, hari berikutnya wudhu.
    assert [s.bersuci for s in h.segmen[1:4]] == [MANDI, MANDI, Bersuci.WUDHU]


def test_awal_terlambat_dipendekkan_agar_suci_15_hari():
    # Darah mulai hari ke-10, haid daur berikutnya mulai hari ke-31: haid daur ini paling
    # lama sampai hari ke-15, agar suci 15 hari sebelum hari ke-31.
    h = evaluate([darah(10, 40)], profil(), now=d(50))
    st = [(x.tanggal.day, x.status, x.bersuci) for x in h.hari]
    assert [x[1] for x in st[:22]] == [HAID] + [RAGU] * 5 + [Status.ISTIHADHAH] * 15 + [HAID]
    assert st[6] == (16, Status.ISTIHADHAH, MANDI) and st[7][2] == Bersuci.WUDHU
    assert st[21][0] == 31
