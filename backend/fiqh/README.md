# Aturan fikih (mazhab Syafi'i)

Semua hukum darah wanita dihitung di folder ini. Satu aturan satu berkas di `rules/`, masing-masing dengan rujukan kitab dan teks penjelasan. Daftar aturannya ada di `registry.py`.

Untuk mencetak semua aturan beserta rujukannya (bahan periksa ustadzah), dari folder `backend`:

```
python -m fiqh.cetak_aturan > aturan.md
```

## Menambah hukum baru

1. Tulis contoh kasus dari kitab sebagai tes (di `backend/tests/fiqh/`).
2. Minta persetujuan ustadzah atas contoh dan penjelasannya.
3. Buat satu berkas aturan di `rules/`, daftarkan di `registry.py`.
4. Semua tes lama harus tetap lulus.

Tes (dari akar repo, PowerShell; `test_api_lokal.py` juga perlu `pip install -r backend/requirements-dev.txt`):

```
$env:JWT_SECRET='test-only'; backend\.venv\Scripts\python -m pytest backend/tests/fiqh backend/tests/test_simulation.py backend/tests/test_hijri_age.py -q
```

Jangan jalankan `test_muslimah_backend.py` dan `test_previous_haid_periods.py`: keduanya menunjuk server publik dan membuat akun di sana.

## Perlu keputusan ustadz/ustadzah

Cara membaca: "hari 1" adalah hari pertama kasus itu. "Ragu" berarti mungkin haid, mungkin suci. Selama belum diputuskan, aplikasi berjalan seperti di kolom tengah.

### A. Hukum yang SALAH hari ini (bukan sekadar khilaf)

A2-A4 perlu diperbaiki, sebaiknya sebelum rilis. A1 sudah diperbaiki dan tinggal menunggu persetujuan kalimatnya.

| No | Kasus dan contoh | Yang dilakukan aplikasi sekarang | Yang perlu diputuskan |
|---|---|---|---|
| A1 | **Haid atau nifas biasa selesai.** Darah hari 1-7, lalu dicatat berhenti. | Sudah diperbaiki: selama 15 hari sesudah darah berhenti, bila darah terakhir dihukumi haid atau nifas, Beranda menulis "Anda dalam keadaan suci: wajib shalat dan puasa. Bila Anda belum mandi sejak haidnya selesai, wajib mandi wajib lalu kembali shalat dan puasa." (Yang menentukan hanya darah terakhir: bila sesudah haid ada darah istihadhah, pengingat ini tidak muncul.) | Setujui kalimat pengingat mandi wajib sesudah haid/nifas berhenti, dan batas 15 harinya. |
| A2 | **Darah tiga tingkat.** Hitam hari 1-5, merah tua hari 6-10, coklat hari 11-25. Menurut Mughni 1/286 hitam dan merah (10 hari) sama-sama haid. | Hanya warna terkuat yang dianggap kuat: haid hari 1-5 saja. Hari 6-10 disuruh shalat. | Benarkan bacaan kitabnya dan syaratnya, lalu diperbaiki. |
| A3 | **Darah lemah diapit dua darah kuat.** Hitam hari 1-7, merah tua hari 8-14, hitam hari 15-21. Hitam dan merah pertama tidak lebih dari 15 hari, sehingga hari 1-14 semestinya haid. | Menganggap tidak bisa membedakan: haid **hanya hari 1** (pemula). Hari 2-21 disuruh shalat. | Benarkan hukum pola ini, lalu diperbaiki. |
| A4 | **Darah ternyata bukan haid.** (a) Darah 10 jam lalu berhenti. (b) Darah pertama terus keluar sampai lewat 15 hari, sehingga haidnya (pemula, satu warna) hanya hari 1. | Selama masih keluar (sampai 24 jam, atau sampai hari 15): haid, dilarang shalat. Sesudahnya (a) dan hari 2-15 pada (b) berubah menjadi istihadhah, tetapi **tidak disebut qadha** shalat yang ditinggalkan. | Setujui kalimat pengingat qadha, lalu ditambahkan. |

### B. Usia haid dan anak

| No | Kasus dan contoh | Yang dilakukan aplikasi sekarang | Yang perlu diputuskan |
|---|---|---|---|
| B1 | **Batas "9 tahun Hijriyah kurang tidak sampai 16 hari".** Lahir 10 Mei 2015, genap 9 tahun Hijriyah 2 Februari 2024. | Haid diakui mulai 18 Januari 2024 (paling banyak kurang 15 hari). Darah 17 Januari dihukumi istihadhah. Versi lama aplikasi masih mengakui 17 Januari. | "Tidak sampai 16 hari" dibaca 15 hari (sekarang), atau 16 hari kurang sedikit? |
| B2 | **Darah melewati batas usia.** Darah mulai sebelum 18 Januari 2024 dan masih keluar sesudahnya. | Dibelah: sebelum batas istihadhah, sesudahnya dinilai sebagai darah baru (Mughni 1/278). Tetapi **pencatatan baru** yang waktu mulainya sebelum batas ditolak dengan pesan "belum mencapai usia". (Pada hari batas pukul 00.00-07.00 WIB pencatatan juga bisa keliru ditolak; ini urusan programmer.) | Pencatatan seperti ini diterima atau tetap ditolak? |
| B3 | **Anak belum usia haid** mengeluarkan darah (misalnya usia 8 tahun). | Ditulis "Darah istihadhoh. Tetap wajib shalat & puasa", padahal ia belum baligh. | Kalimat apa yang benar untuk anak? |

### C. Warna, adat, dan haid

| No | Kasus dan contoh | Yang dilakukan aplikasi sekarang | Yang perlu diputuskan |
|---|---|---|---|
| C1 | **Urutan kuat-lemah warna, kental, dan bau.** | hitam > merah tua > coklat > kuning > flek. Tidak ada pilihan "merah" atau "keruh" (padahal Panduan menyebutnya). Kental dan bau tidak dicatat. | Setujui urutan dan pilihan warnanya. Perlukah kental dan bau? |
| C2 | **Waktu adat, darah datang lebih awal.** Haid 5-11 Januari dan 5-11 Februari; lalu darah terus keluar 1-30 Maret. | Haid menunggu waktu adat: 8-14 Maret (menurut jarak adatnya). Tanggal 1-7 Maret istihadhah. Ini pendapat Syirazi (Majmu' 2/427). | Tetap begini, atau pendapat ar-Rafi'i yang dinilai ashah (Majmu' 2/426): haid mulai dari awal darah? |
| C3 | **Ada bulan yang lupa dicatat.** Tercatat haid 1-7 Januari dan 1-7 April (Februari dan Maret terlewat), lalu darah 1-30 Mei. | Jarak suci dianggap hampir 3 bulan, sehingga **seluruh darah Mei istihadhah**, tidak ada haid sama sekali. | Apakah jarak sepanjang itu boleh dianggap adat? Perlu ditanya dulu ke pengguna? |
| C4 | **Daur terakhir berhenti lebih pendek dari adat.** Adat 7 hari; darah terus keluar lalu berhenti 1 hari sesudah daur baru mulai. | 1 hari itu haid dan **menjadi adat baru**: pada darah panjang berikutnya haidnya hanya 1 hari. | Bolehkah daur yang terpotong seperti itu mengubah adat? |
| C5 | **Haid hasil pengembalian, bukan darah yang berhenti.** Pemula darahnya panjang, dihukumi haid 1 hari; kelak darah panjang lagi. | Haid 1 hari itu tidak menjadi adat; ia tetap dianggap pemula. Adat hanya dari darah yang berhenti sendiri atau dari tamyiz (Muhadzdzab 1/81). Haid hasil pengembalian (juga pengembalian ke adat) tidak dihitung di statistik dan perkiraan haid berikutnya. | Setujui, atau haid hasil pengembalian juga membentuk adat (Majmu' 2/421)? |
| C6 | **Darah kuat susulan yang belum 24 jam.** Hitam hari 1-5, coklat hari 6-24, hitam lagi mulai hari 25 dan masih keluar. | Hari 25 langsung dihukumi haid walau belum 24 jam. Bila ternyata berhenti sebelum 24 jam, berubah menjadi istihadhah. | Setujui menghukumi haid lebih dulu? |

### D. Nifas

| No | Kasus dan contoh | Yang dilakukan aplikasi sekarang | Yang perlu diputuskan |
|---|---|---|---|
| D1 | **Darah nifas lewat 60 hari, lemah dulu baru kuat.** Coklat hari 1-10, hitam hari 11-30, coklat hari 31-70. | Tamyiz dianggap tidak ada: nifas hanya sesaat (bila belum punya adat nifas), lalu istihadhah; haid hari 30 (sehari) dan hari 60-70. | Bolehkah hitam di tengah itu menentukan nifas? |
| D2 | **Nifas panjang, putus sebentar, keluar lagi.** Darah satu warna hari 1-55 sejak melahirkan, bersih, lalu darah hari 59-64. | Seluruhnya dianggap lewat 60 hari: nifas **hanya sesaat** (bagi yang belum punya adat nifas), hari 2-29 wajib shalat, haid hari 30 dan hari 60-64. | Benarkah begini, atau hari 1-55 tetap nifas? |
| D3 | **Masa suci sesudah nifas bagi yang baru punya satu catatan haid** (7 hari). Darah nifas panjang. | Suci = 30 dikurangi 7 = 23 hari, lalu haid. (Pemula: 29 hari.) | 23 hari atau 29 hari? |
| D4 | **Darah nifas yang bersambung sampai lewat 60 hari** dicatat dalam dua catatan. | Dianggap satu darah yang lewat 60 hari, bukan haid baru, lalu dibagi seperti D1/D2 (tanpa adat nifas: nifas hanya sesaat). Darah yang baru mulai sesudah hari ke-60 setelah ada bersih dianggap haid (Majmu' 2/386). | Setujui. |

### E. Lupa kebiasaan (mutahayyirah dan ingat sebagian)

| No | Kasus dan contoh | Yang dilakukan aplikasi sekarang | Yang perlu diputuskan |
|---|---|---|---|
| E1 | **Qadha shalat mutahayyirah** (ada khilaf). | Teks menyebut ada khilaf (Majmu': tidak wajib; ar-Rafi'i dan an-Nawawi di kitab lain: wajib) dan menyarankan bertanya. | Pendapat mana yang ditampilkan? |
| E2 | **Qadha puasa** hari ragu dan mutahayyirah. | Hanya teks "tanyakan kepada guru". Tidak ada hitungan. | Cukup teks, atau tulis tata caranya? |
| E3 | **Mandi setiap hari bagi mutahayyirah.** Ia tahu darahnya biasa berhenti saat maghrib, atau tidak tahu. | Selalu disuruh mandi setiap shalat fardhu selama darah keluar. Aplikasi tidak menanyakan jam berhentinya. | Perlu ditanyakan jam berhenti (cukup sekali mandi sehari)? |
| E4 | **Hari pertama yang pasti suci.** Haid paling akhir mungkin selesai di ujung hari 10. | Hari 11 disuruh mandi sekali. Ini kesimpulan programmer, bukan nukilan kitab. | Setujui. |
| E5 | **Darah berhenti di daur berikutnya, bagi yang ingat sebagian.** Ingat lama haid 5 hari; darah hari 1-40 lalu berhenti. | Hari 31-40 tetap ragu. (Bagi yang ingat lengkap atau pemula, seluruh darah daur terakhir dihukumi haid.) | Apakah aturan "berhenti sebelum 15 hari, semuanya haid" berlaku juga di sini? |
| E6 | **Darah datang terlambat dari awal yang diingat.** Ingat haid mulai hari 1 (daur 30), darah baru keluar hari 10. | Haid digeser ke hari 10. Agar suci sebelum hari 31 tetap 15 hari, haid yang mungkin dipendekkan: hari 10 haid, 11-15 ragu, 16 dan seterusnya suci. Ini **usulan programmer**. | Setujui pemendekan ini? |
| E7 | **Rentang ingatan yang lebar.** Daur 30 hari, haid 10 hari di antara hari 1-18. | Hari yang pasti suci hanya 19-30 (12 hari, kurang dari 15). | Dibiarkan sebagai hari ragu (kehati-hatian), atau dipersempit? |
| E8 | **Mutahayyirah yang nifasnya lewat 60 hari.** | Kelupaannya tidak dipakai: haidnya sesudah nifas memakai angka "kebiasaan haid" di Profil (bawaan 7 hari), bukan hari ragu. | Bagaimana hukumnya? |
| E9 | **Jawaban ingatan belum lengkap** (misalnya rentang hari hanya diisi satu kotak, atau awal daur kosong). | Rentang setengah terisi diabaikan; isian pokok yang kurang membuat ia dihitung seperti lupa semuanya (ada peringatannya di simulasi). | Setujui. Panjang daur juga dibatasi paling lama 366 hari: cukup? |
| E10 | **Pengingat mandi sesudah hari ragu.** Darah berhenti saat ia sudah pasti suci. | Selama 15 hari tetap mengingatkan "mandi sekali bila belum", dengan alasan "haid mungkin baru berhenti" yang tidak tepat untuk kasus ini. | Setujui kalimat yang benar. |

### F. Catatan yang lupa dihentikan

| No | Kasus dan contoh | Yang dilakukan aplikasi sekarang | Yang perlu diputuskan |
|---|---|---|---|
| F1 | **Warna berubah, dicatat baru tanpa menekan "Berhenti".** Hitam mulai hari 1, coklat dicatat hari 20. | Dianggap dua darah terpisah: hari 1 haid, hari 2-19 istihadhah, lalu **coklat hari 20 dihukumi haid lagi**. Bila jaraknya kurang dari 15 hari, catatan lama ditutup otomatis. | Anggap satu darah yang bersambung, atau tanyakan ke pengguna? |
| F2 | **Catatan melahirkan tidak pernah dihentikan.** | Darah dianggap terus keluar: haid sehari tiap 30 hari tanpa henti, dan haid yang dicatat kemudian bisa dihukumi istihadhah. | Sesudah berapa lama aplikasi harus bertanya "apakah darah sudah berhenti"? |

## Sebelum rilis

- **Kolom database.** Kolom `users.ingatan_adat` ditambahkan saat server menyala. Di Vercel kejadian "startup" belum dipastikan berjalan, jadi jalankan dulu sendiri di database produksi: `ALTER TABLE users ADD COLUMN IF NOT EXISTS ingatan_adat JSON;`
- **Urutan rilis.** Rilis backend dulu, baru frontend (termasuk aplikasi ponsel).
- **Riwayat lama dihitung ulang.** Hukum tidak disimpan, melainkan dihitung setiap kali dibuka. Haid yang sudah lewat milik pengguna lama akan dinilai dengan aturan baru, sehingga hasilnya bisa berbeda dari yang dulu mereka lihat.
- **Angka "kebiasaan haid" di Profil** hampir tidak dipakai lagi begitu ada haid yang tercatat: lama adat diambil dari haid terakhir.
- Semua teks hukum masih bertanda "menunggu persetujuan ustadz/ustadzah".
