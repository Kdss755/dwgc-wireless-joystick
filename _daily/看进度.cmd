@echo off
chcp 936 >nul
title DWGC 每日巡检进度
"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "D:\DWGC\_daily\daily_update.ps1" watch
echo.
echo 按任意键关闭窗口。
pause >nul
