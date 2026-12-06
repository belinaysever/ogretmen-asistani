@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ============================================================
echo   Ogretmen Asistani — Akilli Ogrenci Takip Sistemi (DEMO)
echo ============================================================
echo.

if not exist "backend\.venv\Scripts\python.exe" (
    echo [HATA] backend\.venv bulunamadi. Once Python sanal ortamini kurun.
    pause
    exit /b 1
)

if not exist "frontend\dist\index.html" (
    echo [1/3] Web arayuzu derleniyor...
    call npm --prefix frontend run build
    if errorlevel 1 (
        echo [HATA] Frontend derlenemedi.
        pause
        exit /b 1
    )
)

echo [2/3] Demo veritabani ve vitrin verileri kontrol ediliyor...
pushd backend
.\.venv\Scripts\python.exe scripts\demo_hazirla.py
if errorlevel 1 (
    popd
    echo [HATA] Demo verisi hazirlanamadi.
    pause
    exit /b 1
)

echo [3/3] Tek port demo sunucusu baslatiliyor: http://127.0.0.1:8000
echo       API Dokumantasyonu:                  http://127.0.0.1:8000/docs
echo       Durdurmak icin bu pencereyi kapatin veya Ctrl+C basin.
echo.
start "" cmd /c "timeout /t 2 /nobreak >nul & start http://127.0.0.1:8000"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
popd
endlocal
