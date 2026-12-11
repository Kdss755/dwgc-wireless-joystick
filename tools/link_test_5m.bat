@echo off
cd /d D:\DWGC
powershell -NoProfile -ExecutionPolicy Bypass -File "D:\DWGC\tools\link_test.ps1" -Seconds 70 -Tag 5m
if errorlevel 1 pause