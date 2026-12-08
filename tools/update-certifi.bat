@echo off
rem Updates plugin\yt-dlp\certifi to the latest release (or VERSION).
rem Usage: update-certifi.bat [VERSION] [--force]
setlocal
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 "%~dp0update-certifi.py" %*
) else (
    python "%~dp0update-certifi.py" %*
)
exit /b %errorlevel%
