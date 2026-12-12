"""Cetak semua aturan sebagai markdown, untuk diperiksa ustadz/ustadzah.

Jalankan dari folder backend: python -m fiqh.cetak_aturan > aturan.md
"""
import sys

from .registry import ATURAN
from .rules import sisa_suci, usia_haid


def semua_aturan() -> tuple:
    """Aturan registry, lalu dua pemotong yang dijalankan engine di luar registry."""
    return (*ATURAN, usia_haid.ATURAN, sisa_suci.ATURAN)


def cetak() -> str:
    baris = ["# Aturan fikih di aplikasi", ""]
    for a in semua_aturan():
        baris += [f"## {a.id}", "", a.penjelasan, "", "Rujukan:", ""]
        baris += [f"- [{r.kitab} {r.halaman}]({r.url})" for r in a.rujukan]
        baris.append("")
    return "\n".join(baris)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(cetak())
