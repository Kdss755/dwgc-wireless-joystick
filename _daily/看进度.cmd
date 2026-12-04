@echo off
title DWGC 每日巡检进度
"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "D:\DWGC\_daily\daily_update.ps1" watch
echo.
echo 监视结束，按任意键关闭窗口。
pause >nul