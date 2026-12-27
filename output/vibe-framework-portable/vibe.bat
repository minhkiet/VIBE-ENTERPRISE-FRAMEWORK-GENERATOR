@echo off
setlocal
set "VIBE_PORTABLE_HOME=%~dp0"
set "VIBE_PORTABLE_HOME=%VIBE_PORTABLE_HOME:~0,-1%"
python "%VIBE_PORTABLE_HOME%\portable.py" %*
exit /b %ERRORLEVEL%
