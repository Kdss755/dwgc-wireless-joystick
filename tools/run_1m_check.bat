@echo off
chcp 65001 >nul
cd /d "%~dp0"
title DWGC 1m control run (120s) - M14 quick check

set "PWSH="
for %%p in (pwsh.exe) do set "PWSH=%%~$PATH:p"
if not defined PWSH if exist "%ProgramFiles%\PowerShell\7\pwsh.exe" set "PWSH=%ProgramFiles%\PowerShell\7\pwsh.exe"

if defined PWSH goto ps7
echo [launcher] Windows PowerShell 5.1 fallback
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_5m_loss_test.ps1" -Seconds 120
goto done

:ps7
echo [launcher] %PWSH%
"%PWSH%" -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_5m_loss_test.ps1" -Seconds 120

:done
echo.
echo ---- finished. press any key to close ----
pause >nul
