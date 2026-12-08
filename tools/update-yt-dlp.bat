@echo off
rem Updates plugin\yt-dlp\yt_dlp to the latest release (or VERSION), then yt_dlp_ejs and certifi.
rem Usage: update-yt-dlp.bat [VERSION] [--force] [--no-deps]
setlocal
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 "%~dp0update-yt-dlp.py" %*
) else (
    python "%~dp0update-yt-dlp.py" %*
)
exit /b %errorlevel%
