@echo off
chcp 65001 >nul
cd /d "%~dp0"
title DWGC M14 3-round test (11b/g only)

set "PWSH="
for %%p in (pwsh.exe) do set "PWSH=%%~$PATH:p"
if not defined PWSH if exist "%ProgramFiles%\PowerShell\7\pwsh.exe" set "PWSH=%ProgramFiles%\PowerShell\7\pwsh.exe"

if defined PWSH goto run_ps7
echo [launcher] Windows PowerShell 5.1 fallback
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_m14_3rounds.ps1" %*
goto done

:run_ps7
echo [launcher] %PWSH%
"%PWSH%" -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_m14_3rounds.ps1" %*

:done
echo.
echo ---- finished. press any key to close ----
pause >nul
