@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
where pwsh >nul 2>&1
if %ERRORLEVEL% equ 0 (
    pwsh -NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%SCRIPT_DIR%vercel-destroy.ps1" %*
    exit /b %ERRORLEVEL%
)
powershell -NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%SCRIPT_DIR%vercel-destroy.ps1" %*
exit /b %ERRORLEVEL%
