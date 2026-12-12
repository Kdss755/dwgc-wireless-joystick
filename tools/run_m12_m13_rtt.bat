@echo off
chcp 65001 >nul
cd /d "%~dp0"
title DWGC M12/M13 latency (1m RTT)

set "PWSH="
for %%p in (pwsh.exe) do set "PWSH=%%~$PATH:p"
if not defined PWSH if exist "%ProgramFiles%\PowerShell\7\pwsh.exe" set "PWSH=%ProgramFiles%\PowerShell\7\pwsh.exe"

if defined PWSH goto ps7
echo [launcher] Windows PowerShell 5.1
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_m12_m13_rtt.ps1" %*
goto done

:ps7
echo [launcher] %PWSH%
"%PWSH%" -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_m12_m13_rtt.ps1" %*

:done
echo.
echo ---- finished. press any key to close ----
pause >nul
