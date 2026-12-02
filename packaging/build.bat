@echo off
REM One-click desktop build (wraps build.ps1)
REM Usage:
REM   build.bat              -> onedir folder
REM   build.bat -OneFile     -> single-file exe (recommended)
REM   build.bat -Console     -> with console window (for debugging)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build.ps1" %*
if errorlevel 1 (
    echo.
    echo Build FAILED. See the error messages above.
    pause
)