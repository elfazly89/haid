@echo off
title Muslimah Cycle - Launcher Android
cd /d "%~dp0"
set "ADB=%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe"

echo ============================================================
echo    MUSLIMAH CYCLE - LAUNCHER ANDROID
echo ============================================================
echo.

echo [*] Memeriksa PostgreSQL...
sc query postgresql-x64-17 | find "RUNNING" >nul
if errorlevel 1 (
    echo [*] Memulai PostgreSQL...
    net start postgresql-x64-17 >nul 2>&1
)

echo [*] Menjalankan Backend (port 8000, auto-reload)...
start "Muslimah Cycle - Backend" cmd /k "cd /d "%~dp0backend" && .venv\Scripts\uvicorn.exe server:app --reload --host 127.0.0.1 --port 8000"

echo [*] Menjalankan Metro (port 8081)...
start "Muslimah Cycle - Metro" cmd /k "cd /d "%~dp0frontend" && npx expo start --port 8081"

echo [*] Menunggu server siap...
timeout /t 8 /nobreak >nul

echo [*] Menghubungkan port ke HP...
"%ADB%" devices
"%ADB%" reverse tcp:8000 tcp:8000
"%ADB%" reverse tcp:8081 tcp:8081

echo.
echo ============================================================
echo [+] Backend : http://localhost:8000/docs
echo [+] Metro   : http://localhost:8081
echo [+] Jika HP belum terdeteksi, colokkan kabel lalu jalankan ulang bagian "reverse".
echo [+] Untuk menjalankan aplikasi, klik Run di Android Studio.
echo ============================================================
echo.
pause
