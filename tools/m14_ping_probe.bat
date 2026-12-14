@echo off
chcp 437 >nul
setlocal
set OUTDIR=D:\DWGC\_t
set TAG=%1
if "%TAG%"=="" set TAG=m14p_%RANDOM%
set SEC=%2
if "%SEC%"=="" set SEC=60
echo === before link === >> "%OUTDIR%\%TAG%_probe.txt"
"C:\Windows\System32\netsh.exe" wlan show interfaces >> "%OUTDIR%\%TAG%_probe.txt" 2>&1
echo === my ip === >> "%OUTDIR%\%TAG%_probe.txt"
ipconfig | findstr /C:"192.168.4" >> "%OUTDIR%\%TAG%_probe.txt" 2>&1
echo === ping AP .1 (60) === >> "%OUTDIR%\%TAG%_probe.txt"
ping -n 60 -w 2000 192.168.4.1 >> "%OUTDIR%\%TAG%_probe.txt" 2>&1
echo === capture %SEC% s === >> "%OUTDIR%\%TAG%_probe.txt"
python D:\DWGC\tools\udp_recv.py "%OUTDIR%\%TAG%.csv" --sec %SEC%
echo === after link === >> "%OUTDIR%\%TAG%_probe.txt"
"C:\Windows\System32\netsh.exe" wlan show interfaces >> "%OUTDIR%\%TAG%_probe.txt" 2>&1
echo.
echo DONE. tag = %TAG%
pause