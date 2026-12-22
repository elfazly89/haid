# Muslimah Cycle

Aplikasi untuk mencatat dan menghitung haid, nifas, dan istihadhoh menurut madzhab Syafi'i.

- `backend/` : FastAPI + PostgreSQL. Aturan fikih ada di `backend/fiqh/`.
- `frontend/` : Expo (React Native), untuk web dan Android.
- `docs/` : dokumen kebutuhan dan rancangan.

## Menjalankan

Butuh Python, Node.js, dan PostgreSQL (basis data `muslimah_cycle_db`).

```
start-local.bat      (web)
start-android.bat    (HP Android)
```

Pertama kali, jalankan `npm install` di folder `frontend/`.

## Tes

```
cd backend
pip install -r requirements-dev.txt
pytest tests/fiqh tests/test_simulation.py tests/test_hijri_age.py
```
