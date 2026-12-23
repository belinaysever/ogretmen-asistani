@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
cd /d "%~dp0"

echo ============================================================
echo   Ogretmen Asistani ve Akilli Ogrenci Takip Sistemi
echo ============================================================
echo.

if not exist "backend\.venv\Scripts\python.exe" (
    echo [HATA] backend\.venv bulunamadi. Once Python sanal ortamini kurun.
    pause
    exit /b 1
)

echo [0/3] 8000 portunda acik kalan eski sunucu kontrol ediliyor...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8000 " ^| findstr "LISTENING"') do (
    if not "%%a"=="0" (
        echo       Acik kalan surec kapatiliyor ^(PID: %%a^)...
        taskkill /F /T /PID %%a >nul 2>&1
    )
)
powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique | Where-Object { $_ -gt 0 } | ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }" >nul 2>&1

echo [1/3] Web arayuzu derleniyor...
call npm --prefix frontend run build
if errorlevel 1 (
    echo [HATA] Frontend derlenemedi.
    pause
    exit /b 1
)

echo [2/3] Veritabani semasi ve baslangic kayitlari kontrol ediliyor...
pushd backend
.\.venv\Scripts\python.exe scripts\demo_hazirla.py
if errorlevel 1 (
    popd
    echo [HATA] Veritabani hazirlanamadi.
    pause
    exit /b 1
)

set "PORT=8000"
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8000 " ^| findstr "LISTENING"') do (
    if not "%%a"=="0" (
        taskkill /F /T /PID %%a >nul 2>&1
    )
)
ping -n 2 127.0.0.1 >nul
netstat -aon | findstr ":8000 " | findstr "LISTENING" >nul 2>&1
if not errorlevel 1 (
    echo [UYARI] 8000 portu baska bir sistem servisi tarafindan tutuluyor; 8080 portuna geciliyor...
    set "PORT=8080"
)

echo [3/3] Uygulama sunucusu baslatiliyor: http://127.0.0.1:!PORT!
echo       API Dokumantasyonu:             http://127.0.0.1:!PORT!/docs
echo       Canli Demo Yedegi:              LLM_YEDEK_FAKE=true ^(ag/kota kesintisinde kesintisiz devam^)
echo       Durdurmak icin Ctrl+C basin veya durdur.bat calistirin.
echo.
set "LLM_YEDEK_FAKE=true"
start "" powershell -NoProfile -WindowStyle Hidden -Command "$u='http://127.0.0.1:!PORT!'; for($i=0;$i -lt 30;$i++){ try { $r=Invoke-WebRequest -UseBasicParsing -Uri ($u+'/health') -TimeoutSec 1 -ErrorAction Stop; if($r.StatusCode -eq 200){ Start-Process ($u+'/?v='+(Get-Random)); break } } catch {} Start-Sleep -Milliseconds 400 }"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port !PORT!
if errorlevel 1 (
    echo.
    echo [HATA] Sunucu beklenmedik sekilde durdu.
    pause
)
popd
endlocal
