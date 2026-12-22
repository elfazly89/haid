@echo off
title Muslimah Cycle - Backend API (Port 8000)
cd /d "%~dp0backend"

echo ============================================================
echo   Menjalankan Backend Muslimah Cycle (FastAPI)
echo ============================================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo [*] Membuat virtual environment .venv...
    python -m venv .venv
    if errorlevel 1 (
        echo [!] Gagal membuat virtual environment. Pastikan Python terinstall dan ada di PATH.
        pause
        exit /b 1
    )
)

echo [*] Memeriksa dependensi backend...
call .venv\Scripts\pip.exe install -r requirements.txt --quiet

echo [*] Memeriksa layanan PostgreSQL...
sc query postgresql-x64-17 | find "RUNNING" >nul
if errorlevel 1 (
    echo [*] Memulai layanan PostgreSQL...
    net start postgresql-x64-17 >nul 2>&1
)

echo.
echo [+] Backend berjalan di http://localhost:8000
echo [+] Dokumentasi API Swagger di http://localhost:8000/docs
echo [+] Tekan Ctrl+C untuk menghentikan server
echo.
call .venv\Scripts\uvicorn.exe server:app --reload --host 0.0.0.0 --port 8000

pause

