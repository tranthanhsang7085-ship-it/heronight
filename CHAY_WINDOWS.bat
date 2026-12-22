@echo off
setlocal
cd /d "%~dp0"
title A16 OTP Lab
py -3 -c "import sys;sys.exit(sys.version_info[:2] < (3,10))" >nul 2>&1
if not errorlevel 1 (
    py -3 app.py
    goto finish
)
python -c "import sys;sys.exit(sys.version_info[:2] < (3,10))" >nul 2>&1
if not errorlevel 1 (
    python app.py
    goto finish
)
echo Please install Python 3.12 or newer from https://www.python.org/downloads/windows/
echo Enable Add python.exe to PATH. Then open this file again.
:finish
pause
