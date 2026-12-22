@echo off
title Muslimah Cycle - Launcher Lokal
cd /d "%~dp0"

echo ============================================================
echo    MUSLIMAH CYCLE - LOCAL WEB RUNNER
echo    Aplikasi Hitung & Analisa Darah Wanita (Fikih Syafi'i)
echo ============================================================
echo.
echo [*] Menjalankan Backend (FastAPI - Port 8000)...
start "Muslimah Cycle - Backend" cmd /k ""%~dp0start-backend.bat""

timeout /t 3 /nobreak >nul

echo [*] Menjalankan Frontend (Expo Web - Port 8081)...
start "Muslimah Cycle - Frontend" cmd /k ""%~dp0start-frontend.bat""

echo.
echo ============================================================
echo [+] Server Backend dan Frontend sedang diinisialisasi!
echo [+] Backend API  : http://localhost:8000
echo [+] Frontend Web : http://localhost:8081
echo ============================================================
echo.
echo [*] Membuka browser dalam 5 detik...
timeout /t 5 /nobreak >nul
start http://localhost:8081

echo.
echo Jendela launcher ini dapat ditutup.
echo Kedua server berjalan di jendela terminal masing-masing.
timeout /t 5 >nul
exit
