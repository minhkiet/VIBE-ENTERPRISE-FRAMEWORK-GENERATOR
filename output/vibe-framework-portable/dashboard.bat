@echo off
setlocal
set "VIBE_PORTABLE_HOME=%~dp0"
set "VIBE_PORTABLE_HOME=%VIBE_PORTABLE_HOME:~0,-1%"
set "TARGET_PROJECT=%~1"
if "%TARGET_PROJECT%"=="" set "TARGET_PROJECT=%CD%"
echo Starting Vibe Portable Dashboard for: %TARGET_PROJECT%
echo Open: http://127.0.0.1:8765
python "%VIBE_PORTABLE_HOME%\portable.py" --project "%TARGET_PROJECT%" serve --host 127.0.0.1 --port 8765
exit /b %ERRORLEVEL%
