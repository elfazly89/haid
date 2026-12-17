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
    # Hari ke-6 dan ke-7 sesudah (1,5) dan (2,6). Tidak ada kandidat sebelum darah.
    assert [x.bersuci for x in h.hari[:7]] == [WUDHU] * 5 + [MANDI] * 2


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


def test_darah_mulai_di_tengah_jendela():
    # Darah mulai hari ke-4: kandidat (2,6) dan (3,7) tidak mungkin; haid yakin hari 6-8.
    h = evaluate([darah(4, 30)], profil(), now=d(40))
    st = [(x.tanggal.day, x.status, x.bersuci) for x in h.hari[:8]]
    assert st == [
        (4, RAGU, WUDHU), (5, RAGU, WUDHU),
        (6, HAID, Bersuci.TIDAK_SHALAT), (7, HAID, Bersuci.TIDAK_SHALAT), (8, HAID, Bersuci.TIDAK_SHALAT),
        (9, RAGU, MANDI), (10, RAGU, MANDI), (11, Status.ISTIHADHAH, MANDI)]


def test_darah_mulai_sesudah_jendela_haid_di_daur_berikutnya():
    # Darah hari ke-15: jendela daur ini sudah lewat; istihadhah sampai jendela berikutnya.
    h = evaluate([darah(15, 45)], profil(), now=d(50))
    st = [x.status for x in h.hari]
    assert st[:17] == [Status.ISTIHADHAH] * 17  # hari 15-31
    assert st[17] == RAGU and st[21] == HAID  # hari 32 ragu, hari 36 haid yakin


def test_bersih_di_hari_ragu_hanya_mandi_sekali():
    # Darah d1-7, bersih d8-9, darah lagi d10-30: hari 8 mandi (awal bersih), hari 9 wudhu
    # walaupun kandidat (4,8) berakhir di awalnya.
    h = evaluate([darah(1, 7), darah(10, 30)], profil(), now=d(40))
    assert [(x.status, x.bersuci) for x in h.hari[7:9]] == [(RAGU, MANDI), (RAGU, WUDHU)]


def test_haid_yakin_tidak_masuk_statistik():
    from stats import perkiraan_haid_berikutnya, rata_lama_haid
    h = evaluate([darah(1, 40)], profil(), now=d(50))
    periods = [{"start": s.start.isoformat(), "end": s.end.isoformat(), "classification": s.status.value,
                "type": s.type} for s in h.segmen]
    assert rata_lama_haid(periods, [], 7) == (7, 0)
    assert perkiraan_haid_berikutnya(h.segmen, [], d(50)) is None


def test_lama_yang_diingat_tidak_bisa_dipendekkan_daur_berikutnya_ragu():
    # Daur 20, haid 5 hari di hari 1-5, darah mulai hari ke-3: haid yakin 3-7. Haid daur
    # berikutnya (hari 21-25) kurang 15 hari sesudahnya: tidak yakin, jadi ragu.
    h = evaluate([darah(3, 30)], profil(daur_hari=20, jendela=(1, 5)), now=d(40))
    st = {x.tanggal.day: x.status for x in h.hari}
    assert [st[n] for n in range(3, 8)] == [HAID] * 5
    assert [st[n] for n in range(21, 26)] == [RAGU] * 5


def test_tanpa_jendela_darah_akhir_daur():
    # Darah mulai hari ke-29: haid 29-33 dari awal darah; sesudahnya tidak ada haid yakin.
    h = evaluate([darah(29, 70)], profil(jendela=None), now=d(80))
    haid = [x.tanggal for x in h.hari if x.status == HAID]
    assert haid == [date(2026, 1, 29) + timedelta(days=i) for i in range(5)]


def test_satu_tanggal_wudhu_lalu_mandi_ditampilkan_mandi():
    from fiqh.harian import ke_harian
    from fiqh.types import Segmen
    seg = [Segmen(d(1), d(1, 20), RAGU, "ihtiyath_ragu", "x", WUDHU, "e"),
           Segmen(d(1, 20), d(2), RAGU, "ihtiyath_ragu", "x", MANDI, "e")]
    assert [x.bersuci for x in ke_harian(seg, 0)] == [MANDI]


def test_daur_yang_tidak_dipindah_tetap_punya_haid_yakin():
    # Qadr 10 di jendela 1-18: hari 9-10 haid yakin di setiap daur. Tidak ada yang
    # dipindah, jadi jarak suci antar daur mengikuti ingatannya sendiri.
    h = evaluate([darah(1, 100)], profil(qadr_hari=10, jendela=(1, 18)), now=d(110))
    haid = [(x.tanggal - date(2026, 1, 1)).days + 1 for x in h.hari if x.status == HAID]
    assert haid == [9, 10, 39, 40, 69, 70, 99, 100]

