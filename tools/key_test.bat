@echo off
chcp 65001 >nul
setlocal
set "PS1=%~dp0key_test.ps1"
where pwsh >nul 2>nul
if %errorlevel%==0 (
  pwsh -NoProfile -ExecutionPolicy Bypass -File "%PS1%" %*
) else (
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%PS1%" %*
)
echo.
pause
