# Panduan Deploy Gratis (Testing) — Muslimah Cycle

| Bagian | Layanan | Root Directory |
|---|---|---|
| Database PostgreSQL | Neon (Free) | - |
| Backend FastAPI | Vercel Hobby, project `haid-api` | `backend` |
| Web (Expo) | Vercel Hobby, project `haid` (sudah ada) | `frontend` |

Paket Hobby Vercel hanya untuk pemakaian non-komersial. Selama testing, pakai akun dan data contoh, bukan data haid asli orang lain.

## 1. Database di Neon

1. Buka https://neon.com, daftar, lalu buat project `muslimah-cycle` di region **Asia Pacific (Singapore)**.
2. Klik **Connect**, matikan **Connection pooling**, salin alamatnya.
3. Ubah formatnya: awalan menjadi `postgresql+asyncpg://`, dan semua setelah `?` menjadi `ssl=require`.

```
postgresql+asyncpg://USER:PASSWORD@ep-xxxx.ap-southeast-1.aws.neon.tech/neondb?ssl=require
```

## 2. Backend (project baru)

1. Buat kunci rahasia:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

2. Buka https://vercel.com/new, pilih repo `elfazly89/haid`, klik **Import**.
3. Isi **Project Name** `haid-api`, **Root Directory** `backend`. Framework Preset terdeteksi **FastAPI**.
4. Isi **Environment Variables**, tanpa tanda kutip:

| Key | Value |
|---|---|
| `DATABASE_URL` | alamat dari langkah 1 |
| `JWT_SECRET` | kunci dari butir 1 |
| `JWT_ALGORITHM` | `HS256` |
| `JWT_EXPIRE_DAYS` | `30` |

5. Klik **Deploy**.
6. Buka project, salin alamat di bagian **Domains** (alamat pendek). Buka `<alamat>/docs`, halaman Swagger harus muncul.

Jangan pakai alamat panjang yang berisi kode acak: alamat itu minta login Vercel.

## 3. Web (project `haid` yang sudah ada)

1. Buka project `haid` → **Settings** → **Build and Deployment**.
2. **Root Directory** isi `frontend`, **Framework Preset** pilih **Other**. Simpan. Kalau ada tombol **Override** yang aktif pada Build, Output, atau Install Command, matikan (nilainya sudah ada di `frontend/vercel.json`).
3. **Settings** → **Environment Variables**, tambahkan untuk **Production**:

| Key | Value |
|---|---|
| `EXPO_PUBLIC_BACKEND_URL` | alamat `haid-api` dari langkah 2, diawali `https://`, tanpa `/` di akhir |

4. **Deployments** → deployment teratas → menu `...` → **Redeploy**.

## 4. Pastikan benar-benar online

Buka alamat di **Domains** project `haid` dari HP memakai data seluler:

- [ ] Halaman terbuka tanpa diminta login Vercel
- [ ] Daftar akun contoh berhasil
- [ ] Logout lalu login lagi berhasil
- [ ] Tambah catatan haid, muncul di Kalender dan Statistik
- [ ] Refresh di `/kalender` tidak 404

## Kalau bermasalah

| Gejala | Penyebab dan solusi |
|---|---|
| Log: `KeyError: 'JWT_SECRET'` | Environment variable belum diisi, lalu Redeploy. |
| Log: `unexpected keyword argument 'sslmode'` | `DATABASE_URL` belum diubah formatnya. |
| Log: `No module named 'psycopg2'` | Awalan `+asyncpg` hilang. |
| Web terbuka tetapi daftar/login gagal | `EXPO_PUBLIC_BACKEND_URL` salah. Perbaiki lalu Redeploy. |

Setiap `git push` ke `main` otomatis deploy ulang kedua project.

## Opsional — APK Android untuk penguji

Belum diuji.

```powershell
$env:EXPO_PUBLIC_BACKEND_URL = "https://ALAMAT-HAID-API"
```

```powershell
cd C:\Users\AFB\haid\frontend\android; .\gradlew.bat assembleRelease
```

APK ada di `frontend\android\app\build\outputs\apk\release\app-release.apk`.
