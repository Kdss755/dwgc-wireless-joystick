@echo off
chcp 65001 >nul
cd /d "%~dp0"
title DWGC soft-metric batch (M3 M4 M5 M18 M19 M20)

set "PWSH="
for %%p in (pwsh.exe) do set "PWSH=%%~$PATH:p"
if not defined PWSH if exist "%ProgramFiles%\PowerShell\7\pwsh.exe" set "PWSH=%ProgramFiles%\PowerShell\7\pwsh.exe"

if defined PWSH goto run_ps7
echo [launcher] Windows PowerShell 5.1 fallback
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0m_soft_batch.ps1" %*
goto done

:run_ps7
echo [launcher] %PWSH%
"%PWSH%" -NoProfile -ExecutionPolicy Bypass -File "%~dp0m_soft_batch.ps1" %*

:done
echo.
echo ---- finished. press any key to close ----
pause >nul
