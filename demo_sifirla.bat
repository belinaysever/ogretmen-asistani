@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo Demo veritabani sifirlaniyor ve taze sunum verileri yukleniyor...
pushd backend
.\.venv\Scripts\python.exe scripts\demo_hazirla.py --sifirla
popd
echo.
echo Tamamlandi! Simdi demo_baslat.bat dosyasina cift tiklayabilirsiniz.
pause
endlocal
