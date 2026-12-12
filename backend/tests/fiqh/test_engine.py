from datetime import date

import pytest

from fiqh.engine import evaluate
from fiqh.registry import ATURAN, pilih
from fiqh.timeline import susun_siklus
from fiqh.types import Profil, Siklus
from helpers import d, darah

PROFIL_IHTIYATH = [
    Profil(pernah_haid=True, ingatan=i, daur_mulai=date(2026, 1, 1), daur_hari=30, qadr_hari=5, hari_mulai=1)
    for i in ("lupa_semua", "ingat_qadr", "ingat_waktu")
] + [Profil(pernah_haid=True, ingatan="ingat_qadr"), Profil(ingatan="lupa_semua")]


def test_tepat_satu_aturan():
    for eps in (
        [darah(1, 6)],
        [darah(1, 20)],
        [darah(1, 6, "black"), darah(7, 20, "spotting")],
        [darah(1, 10, jenis="melahirkan")],
        [darah(1, 70, jenis="melahirkan")],
        [darah(1, 30, "black", jenis="melahirkan"), darah(31, 70, "spotting")],
        [darah(1, None)],
        [darah(1, 16, "black"), darah(17, 20, "spotting")],
    ):
        for p in (Profil(), Profil(pernah_haid=True), *PROFIL_IHTIYATH):
            for s in susun_siklus(eps, d(40)):
                pilih(s, p)


def test_tidak_ada_aturan_melempar_lookuperror():
    s = Siklus(episodes=(darah(1, 6),), start=d(1), end=d(7), masih_keluar=False, jenis="lain")
    with pytest.raises(LookupError):
        pilih(s, Profil())


def test_setiap_aturan_punya_id_rujukan_penjelasan():
    ids = [a.id for a in ATURAN]
    assert len(ids) == len(set(ids)) == 10
    for a in ATURAN:
        assert a.rujukan and a.penjelasan
        assert all(r.url.startswith("https://shamela.ws/") for r in a.rujukan)


def test_hasil_memuat_penjelasan_dan_rujukan_aturan_terpakai():
    h = evaluate([darah(1, 6)], Profil(), now=d(40))
    aturan = pilih(susun_siklus([darah(1, 6)], d(40))[0], Profil())
    assert h.penjelasan == [aturan.penjelasan]
    assert h.rujukan == list(aturan.rujukan)


def test_data_kurang_birth_date():
    assert "birth_date" in evaluate([darah(1, 6)], Profil(), now=d(40)).data_kurang
    assert "birth_date" not in evaluate([darah(1, 6)], Profil(birth_date=date(2000, 1, 1)), now=d(40)).data_kurang


def test_data_kurang_catatan_tidak_ditutup():
    h = evaluate([darah(1, None), darah(20, 25)], Profil(birth_date=date(2000, 1, 1)), now=d(30))
    assert h.data_kurang == ["catatan_tidak_ditutup"]


def test_catatan_terbuka_terakhir_bukan_data_kurang():
    h = evaluate([darah(1, None)], Profil(birth_date=date(2000, 1, 1)), now=d(3))
    assert h.data_kurang == []


def test_tanpa_catatan():
    h = evaluate([], Profil(), now=d(1))
    assert h.segmen == [] and h.penjelasan == [] and h.rujukan == []
