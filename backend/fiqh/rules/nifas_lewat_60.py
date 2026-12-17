"""Darah nifas lewat 60 hari: nifas bercampur istihadhah (Raudhah 1/177-178; Majmu' 2/531).

Urutan: tamyiz (darah kuat sejak melahirkan, paling lama 60 hari), lalu adat nifas dari
kelahiran sebelumnya, lalu sesaat. Sesudah nifas pengembalian: suci selama adat suci, lalu
haid selama adat haid, berulang (mubtada'ah haid: suci 29 hari, haid sehari semalam).
"""
from dataclasses import replace
from datetime import timedelta

from ..adat import HARI, MUBTADAAH, Adat, adat_terakhir
from ..constants import MAX_NIFAS_HARI, NIFAS_SESAAT_MENIT
from ..tamyiz import cari_tamyiz_nifas
from ..types import Profil, Rujukan, Segmen, Siklus, Status
from . import MENUNGGU_USTADZAH, akhir_darah, awal_darah, lewat_60_hari, menurut_adat, segmen
from .nifas import MAJMU_2_529, RAUDHAH_1_177, RAUDHAH_1_178, RAUDHAH_1_179

ID = "nifas_lewat_60"
MAJMU_2_531 = Rujukan("al-Majmu' Syarh al-Muhadzdzab", "2/531", "https://shamela.ws/book/2186/1059")


class NifasLewat60:
    id = ID
    rujukan = (RAUDHAH_1_177, RAUDHAH_1_178, RAUDHAH_1_179, MAJMU_2_529, MAJMU_2_531)
    penjelasan = (
        "Darah setelah melahirkan yang lewat 60 hari bercampur antara nifas dan istihadhah. "
        "Nifas dimulai saat darah terlihat; batas 60 hari dihitung dari melahirkan. "
        "Bila darah kuat keluar sejak darah pertama dan tidak lebih dari 60 hari, lalu darah lemah, "
        "darah kuat itu nifas dan darah lemah istihadhah (tamyiz didahulukan); darah kuat "
        "susulan yang memenuhi syarat tamyiz haid adalah haid. Bila tidak bisa dibedakan, nifasnya "
        "selama lama nifas pada kelahiran sebelumnya (bila pernah nifas dengan darah), dan bila "
        "belum punya kebiasaan nifas, nifasnya hanya sesaat. Sesudah nifas itu ia suci selama kebiasaan sucinya "
        "(29 hari bila belum punya kebiasaan haid), lalu haid selama kebiasaan haidnya (sehari "
        "semalam bila belum punya), berulang selama darah terus keluar; selebihnya istihadhah."
        + MENUNGGU_USTADZAH
    )

    def berlaku(self, s: Siklus, p: Profil) -> bool:
        return lewat_60_hari(s)

    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]:
        tamyiz = cari_tamyiz_nifas(s)
        if tamyiz is not None:
            return self._tamyiz(s, *tamyiz)
        # Nifas dimulai saat darah terlihat (Majmu' 2/529); batas 60 hari dari kelahiran.
        mulai = awal_darah(s)
        if p.adat_nifas_hari:
            batas = s.start + timedelta(days=MAX_NIFAS_HARI)
            akhir_nifas, type_nifas = min(mulai + p.adat_nifas_hari * HARI, batas), "nifas_adat"
        else:
            akhir_nifas, type_nifas = mulai + timedelta(minutes=NIFAS_SESAAT_MENIT), "nifas_sesaat"
        if p.pernah_haid:
            # Tanpa `sebelum`: jarak haid terakhir ke kelahiran (masa hamil) bukan adat suci.
            def dulu(daftar):
                return tuple((a, b) for a, b in daftar if b <= s.start)
            lalu = replace(p, riwayat=dulu(p.riwayat), haid_radd=dulu(p.haid_radd))
            adat, type_haid = adat_terakhir(lalu), "mutadah"
        else:
            adat, type_haid = MUBTADAAH, "mubtadaah"
        # Suci bersambung dengan akhir nifas, haid sesudahnya (Majmu' 2/531): waktu adat
        # haid sebelum melahirkan tidak dipakai.
        daur = Adat(adat.haid_hari, adat.suci_hari, akhir_nifas - adat.haid_hari * HARI)
        nifas = segmen(mulai, akhir_nifas, Status.NIFAS, type_nifas, ID, s)
        return [nifas, *menurut_adat(s, daur, type_haid, ID, dari=akhir_nifas, type_istihadhah="nifas_lewat")]

    def _tamyiz(self, s: Siklus, akhir_nifas, haid) -> list[Segmen]:
        hasil = [segmen(awal_darah(s), akhir_nifas, Status.NIFAS, "nifas_tamyiz", ID, s)]
        awal = akhir_nifas
        for a, b in [*haid, (akhir_darah(s), akhir_darah(s))]:
            if awal < a:
                hasil.append(segmen(awal, a, Status.ISTIHADHAH, "darah_lemah", ID, s))
            if a < b:
                hasil.append(segmen(a, b, Status.HAID, "mumayyizah_haid", ID, s))
            awal = b
        return hasil


ATURAN = NifasLewat60()
