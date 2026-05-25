# Test Credentials - Muslimah Cycle

Akun-akun tester (akan dibuat saat testing via /api/auth/register):

## Test User 1 (untuk uji alur lengkap)
- Email: `tester@muslimah.app`
- Password: `Tester123!`
- Full Name: `Tester Satu`
- Birth Date: `1995-06-15`
- Kebiasaan Haid: `7` hari

## Test User 2 (untuk uji haid pertama / mubtada'ah)
- Email: `mubtadaah@muslimah.app`
- Password: `Test1234!`
- Full Name: `Tester Dua`
- Birth Date: `2014-01-01`
- Kebiasaan Haid: `5` hari

## Catatan
- Backend mengizinkan register tanpa email verification.
- Token JWT disimpan di SecureStore (native) / localStorage (web) dengan key `muslimah_cycle_token`.
- Untuk reset, hapus database `muslimah_cycle_db` di MongoDB.
