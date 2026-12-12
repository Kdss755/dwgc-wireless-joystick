@echo off
chcp 65001 >nul
cd /d "%~dp0"
title DWGC set wifi roam low
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0set_roam_low.ps1" %*
echo.
pause >nul
