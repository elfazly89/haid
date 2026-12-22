@echo off
title Muslimah Cycle - Frontend Web (Port 8081)
cd /d "%~dp0frontend"

echo ============================================================
echo   Menjalankan Frontend Muslimah Cycle (Expo Web)
echo ============================================================
echo.
echo [*] Membuka Expo Web di http://localhost:8081...
echo [*] Tekan 'w' di console jika ingin membuka ulang browser
echo [*] Tekan Ctrl+C untuk menghentikan server
echo.

call npx expo start --web

pause

