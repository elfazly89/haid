# Rancangan: Engine Fikih Terpusat

Tanggal: 2026-12-12. Status: menunggu persetujuan.

## Tujuan

Semua hukum darah wanita (Madzhab Syafi'i) dihitung di satu tempat, setiap keputusan bisa ditelusuri ke kitab, dan hukum baru bisa ditambahkan programmer tanpa membongkar hukum lama.

**Alasannya:** sekarang logika menyatu dengan API di `backend/server.py`, disalin di `frontend/src/fiqhSimulation.ts`, dan hasil keduanya bisa berbeda untuk kasus yang sama.

## Sasaran

- Satu paket `backend/fiqh/` yang tidak bergantung pada FastAPI, database, atau jam sistem.
- Satu aturan per berkas, masing-masing dengan rujukan kitab dan contoh kasus sebagai tes.
- Tujuh macam mustahadhah, nifas, dan usia haid terwakili.

## Bukan sasaran

- Layar admin atau aturan yang diedit non-programmer.
- Madzhab selain Syafi'i.
- Layar Panduan dibangkitkan dari engine (teksnya tetap ditulis tangan).

## Yang dianggap gagal

- Masih ada tempat kedua yang memutuskan hukum.
- Ada hari yang tidak punya status, atau punya dua status.
- Engine menjawab dengan yakin padahal datanya kurang.

## Batasan

- Respons `/analyze` dan `/simulate` tetap memuat field yang sudah ada; field baru hanya ditambahkan.
- Teks hukum dan tata cara ibadah harus disetujui ustadz/ustadzah sebelum rilis.
- Pekerjaan ini didahulukan sebelum fitur statistik dan prediksi di roadmap 2026-12-11. Baris "Fiqh Engine tidak diubah" di roadmap itu perlu diperbarui.

## Pendekatan yang dipertimbangkan

| Pendekatan | Untung | Rugi | Keputusan |
|---|---|---|---|
| Pindahkan apa adanya | Cepat | Tetap if-else panjang | Tidak |
| Satu aturan per kasus | Mudah ditambah dan diuji | Pekerjaan awal lebih besar | **Dipilih** |
| Mesin aturan generik (JSON/DSL) | Bisa diedit non-programmer | Rumit; tidak perlu karena yang menambah hukum adalah programmer | Tidak |

## Susunan

```
backend/fiqh/
  __init__.py      satu pintu masuk: evaluate(kasus) -> hasil
  types.py         bentuk data masukan dan keluaran
  constants.py     24 jam, 15 hari haid, 15 hari suci, 60 hari nifas
  timeline.py      gabungkan catatan, kelompokkan per siklus
  registry.py      daftar aturan; memilih tepat satu
  rules/
    usia_haid.py
    haid_biasa.py
    nifas.py
    nifas_lewat_60.py
    mubtadaah_mumayyizah.py
    mubtadaah_ghairu_mumayyizah.py
    mutadah_ghairu_mumayyizah.py
    mutadah_mumayyizah.py
    mutahayyirah.py
    ingat_qadr_lupa_waktu.py
    ingat_waktu_lupa_qadr.py
backend/tests/fiqh/   satu berkas tes per aturan
```

### Kontrak sebuah aturan

- `id`: nama tetap, ikut dikirim di hasil.
- `rujukan`: kitab, jilid/halaman, tautan.
- `berlaku(siklus, profil) -> bool`
- `hitung(siklus, profil) -> daftar hari berstatus`
- `penjelasan`: teks untuk pengguna.

`registry.py` mendaftar aturan secara tersurat (tanpa pencarian otomatis). Jika tidak ada atau lebih dari satu aturan yang berlaku, engine melempar kesalahan; ini dijaga tes.

### Menambah hukum baru

1. Tulis contoh kasus dari kitab sebagai tes.
2. Minta persetujuan ustadzah atas contoh dan penjelasannya.
3. Buat satu berkas aturan, daftarkan di `registry.py`.
4. Semua tes lama harus tetap lulus.

## Data

**Masukan:** catatan darah (mulai, selesai atau kosong, warna, jenis kejadian), profil (tanggal lahir, riwayat haid dan suci), ingatan adat (`ingat_semua`, `lupa_semua`, `ingat_qadr`, `ingat_waktu`), zona waktu, dan waktu acuan.

**Keluaran per hari:** `status` (`HAID`, `NIFAS`, `ISTIHADHAH`, `SUCI`, `RAGU`), `bersuci` (`tidak_shalat`, `wudhu`, `mandi`), `rule_id`. Untuk `RAGU`: diperlakukan seperti haid dalam jima' dan semacamnya, seperti suci dalam ibadah. Ditambah penjelasan, rujukan, dan daftar `data_kurang`.

API lama memakai ejaan `ISTIHADHOH`; ejaan itu dipertahankan di respons.

## Keputusan teknis (usulan saya)

- Hanya backend yang menghitung. `fiqhSimulation.ts` dihapus; bila offline, layar simulasi menampilkan pesan gagal.
- Engine mengirim status per tanggal menurut zona waktu pengguna, sehingga layar tidak menghitung ulang rentang. Ini menutup bug kalender kelebihan satu hari.
- Simulasi menentukan status pada tanggal darah terakhir kasus, bukan hari ini.
- Lama adat diambil dari haid sah terakhir; angka di profil hanya cadangan.
- Prediksi haid berikutnya dan statistik dipindah ke `backend/stats.py`, karena bukan hukum.

## Tahapan

Setiap tahap bisa dirilis sendiri.

1. **Pindah dengan pengaman.** Buat tes yang merekam perilaku sekarang, pindahkan engine ke `backend/fiqh/`, sambungkan `/analyze` dan `/simulate`, hapus salinan frontend. Hukum belum berubah, kecuali kasus yang dulu hanya ditangani salinan frontend saat offline.
2. **Perbaiki yang salah:**
   - istihadhah yang berlanjut berbulan-bulan: haid ditetapkan lagi di setiap putaran (daur), sekarang hanya sekali di awal ([Mughni 1/289](https://shamela.ws/book/11444/205));
   - status simulasi kasus lampau;
   - kalender kelebihan satu hari;
   - tamyiz membandingkan kekuatan warna secara relatif, dengan syarat darah lemah minimal 15 hari bila darah terus keluar;
   - adat: lama dan waktunya;
   - darah susulan dalam 60 hari nifas (jeda kurang dari 15 hari tetap nifas);
   - darah nifas lewat 60 hari: dikembalikan ke tamyiz atau adat; bagi mubtada'ah tanpa tamyiz, nifasnya sesaat menurut pendapat ashah. Sekarang engine menghitung 60 hari penuh ([Majmu' 2/531](https://shamela.ws/book/2186/1059), [Raudhah 1/178](https://shamela.ws/book/499/176));
   - satu batas usia haid berbasis Hijriyah.
3. **Tambah nomor 5-7:** status `RAGU`, pertanyaan ingatan adat di profil dan simulasi, tampilan hari ragu di kalender, dan pembaruan teks Panduan.

## Pengujian

- Contoh kasus dari *Mughni al-Muhtaj* [1/285-293](https://shamela.ws/book/11444/201) menjadi tes per aturan.
- Batas: 23 dan 24 jam; 15 dan 16 hari; jeda 14 dan 15 hari; 60 dan 61 hari.
- Invarian: setiap hari dalam rentang punya tepat satu status.
- Tes API yang sudah ada tetap lulus, kecuali yang sengaja diubah di tahap 2, dan alasannya dicatat.

## Perlu keputusan ustadz/ustadzah

Usulan di bawah dipakai sementara sampai disetujui.

| Hal | Usulan |
|---|---|
| Urutan warna di aplikasi | hitam > merah tua > coklat > kuning > flek |
| Kental dan bau darah | Belum dicatat aplikasi; diabaikan dulu |
| Batas usia haid | 9 tahun Hijriyah kurang dari 16 hari |
| Qadha shalat mutahayyirah (ada ikhtilaf) | Tampilkan bahwa ada khilaf, sarankan bertanya |
| Puasa dan qadha mutahayyirah | Penjelasan teks saja, tanpa kalkulator |

## Diserahkan ke pelaksana

Nama fungsi dan kelas, bentuk fixture tes, serta rancangan tampilan hari ragu.
