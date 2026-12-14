@echo off
chcp 437 >nul
setlocal
set OUTDIR=D:\DWGC\_t
set TAG=%1
if "%TAG%"=="" set TAG=m14_%RANDOM%
set SEC=%2
if "%SEC%"=="" set SEC=120
echo === before link === >> "%OUTDIR%\%TAG%_link.txt"
"C:\Windows\System32\netsh.exe" wlan show interfaces >> "%OUTDIR%\%TAG%_link.txt" 2>&1
echo === capture %SEC% s === >> "%OUTDIR%\%TAG%_link.txt"
python D:\DWGC\tools\udp_recv.py "%OUTDIR%\%TAG%.csv" --sec %SEC%
echo === after link === >> "%OUTDIR%\%TAG%_link.txt"
"C:\Windows\System32\netsh.exe" wlan show interfaces >> "%OUTDIR%\%TAG%_link.txt" 2>&1
echo.
echo DONE. tag = %TAG%
echo   %OUTDIR%\%TAG%_link.txt
echo   %OUTDIR%\%TAG%.csv
echo Now switch back to CQUST, then tell Doubao the tag.
pause