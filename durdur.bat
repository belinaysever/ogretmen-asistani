@echo off
chcp 65001 >nul
setlocal

echo 8000 ve 8080 portlarinda calisan sunucu surecleri kapatiliyor...
for %%P in (8000 8080) do (
    for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":%%P " ^| findstr "LISTENING"') do (
        if not "%%a"=="0" (
            echo   Port %%P kapatiliyor ^(PID: %%a^)...
            taskkill /F /T /PID %%a >nul 2>&1
        )
    )
)
powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 8000,8080 -State Listen -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique | Where-Object { $_ -gt 0 } | ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }" >nul 2>&1

echo Portlar temizlendi.
ping -n 2 127.0.0.1 >nul
endlocal
