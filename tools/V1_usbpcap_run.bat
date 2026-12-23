@echo off
setlocal
title DWGC v0.9.57 V-1 USBPcap
set "PS=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
set "SCRIPT=D:\DWGC\tools\v1_usbpcap_capture.ps1"

if not exist "%SCRIPT%" (
  echo [error] script not found: %SCRIPT%
  pause
  exit /b 2
)

:menu
echo ================================================================
echo  DWGC v0.9.57  V-1 HID refresh-rate capture (USBPcap + tshark)
echo ----------------------------------------------------------------
echo   [1] C1  BOTH + client : PC Wi-Fi on DWGC-AP, DWGC_Host.exe running
echo   [2] C2  BOTH, no client
echo   [3] C3  HID only
echo   [4] Compare C1/C2/C3 (moving P95 spread at most 1 ms)
echo   [5] Self test (no hardware needed)
echo   [0] Exit
echo ================================================================
set "ch="
set /p "ch=Type 1-5 or 0, then press Enter: "
if "%ch%"=="1" goto run_c1
if "%ch%"=="2" goto run_c2
if "%ch%"=="3" goto run_c3
if "%ch%"=="4" goto run_cmp
if "%ch%"=="5" goto run_self
if "%ch%"=="0" goto end
echo Invalid choice.
echo.
goto menu

:run_c1
"%PS%" -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" -Mode C1
goto after

:run_c2
"%PS%" -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" -Mode C2
goto after

:run_c3
"%PS%" -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" -Mode C3
goto after

:run_cmp
"%PS%" -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" -Compare
goto after

:run_self
"%PS%" -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" -SelfTest
goto after

:after
echo.
echo [exit code = %ERRORLEVEL%]  0=PASS  1=FAIL  2=usage/param  3=USBPcap not active (reboot Windows)  4=no capture/reports
echo.
pause
goto menu

:end
exit /b 0