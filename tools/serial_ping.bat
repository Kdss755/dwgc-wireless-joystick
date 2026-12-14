@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File D:\DWGC\tools\serial_ping.ps1 > D:\DWGC\_t\serial_ping_run.txt 2>&1
echo done
type D:\DWGC\_t\serial_ping_run.txt
pause