@echo off
:: ============================================================
:: Vibe Enterprise Framework - Build Setup
:: Compatibility wrapper for the maintained WPF build script.
:: ============================================================

call "%~dp0vibe-setup-gui-wpf\buildappsetup.bat" %*
exit /b %ERRORLEVEL%
