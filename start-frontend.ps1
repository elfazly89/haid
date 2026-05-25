# Script: Start Frontend (Muslimah Cycle)
# Jalankan dari folder haid/

$FrontendDir = "$PSScriptRoot\frontend"
Set-Location $FrontendDir

Write-Host "[*] Menjalankan Expo (Web Mode)" -ForegroundColor Green
Write-Host "    Buka browser di: http://localhost:8081" -ForegroundColor Cyan
Write-Host "    Atau scan QR code untuk Android/iOS" -ForegroundColor Cyan
Write-Host "    Tekan Ctrl+C untuk stop" -ForegroundColor Gray
Write-Host ""

# Jalankan expo start web
npx expo start --web
