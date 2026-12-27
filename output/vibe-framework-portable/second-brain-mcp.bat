@echo off
setlocal
set "VIBE_PORTABLE_HOME=%~dp0"
set "VIBE_PORTABLE_HOME=%VIBE_PORTABLE_HOME:~0,-1%"
set "PYTHONPATH=%VIBE_PORTABLE_HOME%"
python "%VIBE_PORTABLE_HOME%\mcp\second_brain_server.py" %*
exit /b %ERRORLEVEL%
