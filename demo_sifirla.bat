@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo 8000 portunda acik sunucu varsa kapatiliyor...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8000 " ^| findstr "LISTENING"') do (
    if not "%%a"=="0" taskkill /F /T /PID %%a >nul 2>&1
)
powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique | Where-Object { $_ -gt 0 } | ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }" >nul 2>&1

echo Veritabani baslangic durumuna sifirlaniyor...
pushd backend
.\.venv\Scripts\python.exe scripts\demo_hazirla.py --sifirla
popd
echo.
echo Tamamlandi! Simdi demo_baslat.bat veya baslat.bat dosyasini calistirabilirsiniz.
pause
endlocal
