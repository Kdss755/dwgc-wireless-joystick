@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul
if %errorlevel%==0 (
  python "%~dp0t10_vibe_recapture.py" %*
) else (
  py -3 "%~dp0t10_vibe_recapture.py" %*
)
echo.
pause