@echo off
title DWGC UDP Receiver
cd /d D:\DWGC

set "PY=python"
where python >nul 2>nul
if errorlevel 1 goto try_path
goto run

:try_path
set "PY=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if exist "%PY%" goto run
echo [ERROR] Python not found. Install Python 3 or add it to PATH.
echo Try: "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" --version
pause
exit /b 1

:run
echo ============================================================
echo   DWGC UDP Receiver  v0.5
echo   listen : 0.0.0.0:4210
echo   output : D:\DWGC\_t\udp_log.csv
echo ------------------------------------------------------------
echo   [net] lines containing 192.168.4 (expect exactly one):
%SystemRoot%\System32\ipconfig.exe | %SystemRoot%\System32\findstr.exe /C:"192.168.4"
echo ------------------------------------------------------------
echo   Wait for: listening 0.0.0.0:4210
echo   Then one line per second: recv / lost / rate
echo   Press Ctrl+C to stop.
echo ============================================================
echo.
"%PY%" -u tools\udp_recv.py _t\udp_log.csv
echo.
echo ------------------------------------------------------------
echo Receiver stopped. Data written to D:\DWGC\_t\udp_log.csv
echo ------------------------------------------------------------
pause
