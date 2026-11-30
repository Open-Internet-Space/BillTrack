@echo off
setlocal
py -3.11 --version >nul 2>&1
if not errorlevel 1 (
    py -3.11 "%~dp0scripts\install_billtrack.py" %*
) else (
    where python >nul 2>&1
    if errorlevel 1 (
        echo Install Python 3.11 first. See docs\SETUP-WINDOWS.md.
        pause
        exit /b 1
    )
    python "%~dp0scripts\install_billtrack.py" %*
)
set "billtrack_result=%errorlevel%"
if "%~1"=="" pause
exit /b %billtrack_result%
