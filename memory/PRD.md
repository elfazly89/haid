# PRD: Muslimah Cycle - Hitung & Analisa Darah Wanita (Fikih Syafi'i)

## Tujuan
Aplikasi mobile yang membantu muslimah mencatat dan menganalisa darah (haid, nifas, istihadhoh) sesuai kaidah Madzhab Syafi'i, dengan engine perhitungan otomatis berbasis Qaul Sahab dan klasifikasi Mustahadhah.

## Fitur Utama (MVP)

### 1. Autentikasi (JWT)
- Register (email, password, full_name, birth_date opsional, kebiasaan_haid_hari)
- Login
- Auto-login via token tersimpan di SecureStore/localStorage

### 2. Catat Darah
- Mulai darah keluar (timestamp now)
- Pilih warna: Hitam, Merah Tua, Coklat, Kuning, Flek
- Pilih jenis: Haid / Melahirkan / Keguguran
- Tombol "Berhenti" untuk menutup log aktif
- Catatan opsional
- Riwayat & hapus

### 3. Engine Fikih (Backend `/api/analyze`)
Berdasarkan kaidah Madzhab Syafi'i:
- **Konstanta**: Min haid 24 jam, max 15 hari; min suci 15 hari; max nifas 60 hari
- **Qaul Sahab**: dalam 15 hari sejak darah pertama, semua hari (termasuk masa kering) = HAID
- **Validasi usia minimal haid**: ~8 tahun 8 bulan 23 hari masehi
- **Klasifikasi Mustahadhah (4 kategori)** retroaktif jika darah > 15 hari:
  - Mumayyizah (bisa bedakan warna kuat/lemah)
  - Mu'tadah Ghairu Mumayyizah (kembali ke kebiasaan)
  - Mubtada'ah Ghairu Mumayyizah (haid pertama: 1 hari 1 malam)
- **Nifas**: 1 tetes - 60 hari max; > 60 = istihadhoh
- Output: current_status (HAID/SUCI/NIFAS/ISTIHADHOH), ibadah (shalat/puasa), instruksi, periods untuk kalender, estimasi haid berikutnya

### 4. Beranda
- Kartu status besar berwarna sesuai status
- Status ibadah (shalat & puasa: wajib/haram)
- Estimasi haid berikutnya
- Banner reminder shalat saat suci
- Statistik (rata-rata haid, total siklus)

### 5. Kalender Visual
- Tampilan bulanan dengan dot/highlight warna status per tanggal
- Tap tanggal untuk lihat detail status
- Legend warna

### 6. Panduan Fikih
- 7 topik: Haid, Suci, Qaul Sahab, Nifas, Istihadhoh, 4 Kategori Mustahadhah, Flek
- Accordion expand/collapse

### 7. Profil
- Edit nama, tanggal lahir, kebiasaan haid
- Logout

## Tech Stack
- Backend: FastAPI + Motor (MongoDB) + JWT (PyJWT) + bcrypt
- Frontend: Expo SDK 54 + expo-router + axios + expo-secure-store + date-fns
- Tema: Lavender & Mauve (#8B7A98 primer)
- Bahasa: Indonesia

## API Endpoints
- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`, `PUT /api/auth/profile`
- `POST /api/logs`, `GET /api/logs`, `PUT /api/logs/{id}`, `DELETE /api/logs/{id}`, `POST /api/logs/{id}/stop`
- `GET /api/analyze`

## Catatan Implementasi
- Reminder shalat ditampilkan in-app sebagai banner (bukan push notification).
- Cloud sync via MongoDB; data terpisah per user_id.
- Aplikasi bersifat panduan, bukan fatwa.
