@echo off
rem Updates plugin\yt-dlp\yt_dlp_ejs to the version the bundled yt-dlp expects.
rem Usage: update-ejs.bat [--force]
setlocal
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 "%~dp0update-ejs.py" %*
) else (
    python "%~dp0update-ejs.py" %*
)
exit /b %errorlevel%
