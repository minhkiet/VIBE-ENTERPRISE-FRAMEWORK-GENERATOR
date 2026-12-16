@echo off
setlocal
rem dashboard.bat [port] [project directory]
set "PORT=%~1"
if not defined PORT set "PORT=8765"
set "PROJECT_ROOT=%~f2"
if not defined PROJECT_ROOT set "PROJECT_ROOT=%CD%"
if /I "%PROJECT_ROOT%\"=="%~dp0" for %%I in ("%~dp0..") do set "PROJECT_ROOT=%%~fI"
if not exist "%PROJECT_ROOT%\." (
    echo Project directory not found.
    exit /b 1
)
pushd "%~dp0.." || exit /b 1
echo Project "%PROJECT_ROOT%"
echo Open http://127.0.0.1:%PORT%
python -m vibe_framework serve --root "%PROJECT_ROOT%" --port "%PORT%"
set "RESULT=%ERRORLEVEL%"
popd
exit /b %RESULT%
