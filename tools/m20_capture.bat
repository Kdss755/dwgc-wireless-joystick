@echo off
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0m20_capture.ps1" %*
echo.
echo ---- press any key to close ----
pause >nul
