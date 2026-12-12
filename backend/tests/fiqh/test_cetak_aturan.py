from fiqh.cetak_aturan import cetak, semua_aturan
from fiqh.registry import ATURAN
from fiqh.rules import sisa_suci, usia_haid


def test_memuat_registry_dan_dua_pemotong():
    ids = [a.id for a in semua_aturan()]
    assert len(ids) == len(set(ids))
    assert set(ids) == {a.id for a in (*ATURAN, usia_haid.ATURAN, sisa_suci.ATURAN)}


def test_setiap_aturan_punya_rujukan_dan_penjelasan():
    for a in semua_aturan():
        assert a.penjelasan.strip(), a.id
        assert a.rujukan, a.id
        for r in a.rujukan:
            assert r.kitab and r.halaman and r.url.startswith("https://"), a.id


def test_markdown_memuat_semuanya():
    teks = cetak()
    for a in semua_aturan():
        assert f"## {a.id}" in teks
        assert a.penjelasan in teks
        assert all(f"[{r.kitab} {r.halaman}]({r.url})" in teks for r in a.rujukan)
