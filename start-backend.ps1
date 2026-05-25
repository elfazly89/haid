# Script: Start Backend (Muslimah Cycle)

Set-Location "$PSScriptRoot\backend"

$PythonExe = "python"

if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    Write-Host "[*] Membuat virtual environment..." -ForegroundColor Cyan
    & $PythonExe -m venv .venv
}

Write-Host "[*] Menginstall dependencies..." -ForegroundColor Cyan
& ".\.venv\Scripts\pip.exe" install -r requirements.txt --quiet

$pgService = Get-Service -Name "postgresql*" -ErrorAction SilentlyContinue
if ($pgService) {
    if ($pgService -is [array]) { $pgService = $pgService[0] }
    if ($pgService.Status -eq "Running") {
        Write-Host "[+] PostgreSQL service berjalan" -ForegroundColor Green
    } else {
        Start-Service -Name $pgService.Name -ErrorAction SilentlyContinue
    }
}

Write-Host "[+] Menjalankan backend di http://localhost:8000" -ForegroundColor Green
& ".\.venv\Scripts\uvicorn.exe" server:app --reload --host 0.0.0.0 --port 8000
