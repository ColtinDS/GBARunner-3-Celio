@echo off
setlocal
title GBARunner 3 Celio
pushd "%~dp0" || exit /b 1
if not exist "index.html" (
    echo Extract the whole handoff ZIP first.
    pause
    exit /b 1
)

if exist ".venv\Scripts\python.exe" goto dependencies
echo Setting up the bridge in this folder ...
py -3 -c "import sys; sys.exit(not sys.version_info[:2] >= (3, 10))" >nul 2>&1
if not errorlevel 1 (
    py -3 -m venv ".venv"
    goto check_setup
)
python -c "import sys; sys.exit(not sys.version_info[:2] >= (3, 10))" >nul 2>&1
if not errorlevel 1 (
    python -m venv ".venv"
    goto check_setup
)
echo Install Python 3.10 or newer from https://www.python.org/downloads/windows/
echo Then open this start file again.
pause
exit /b 1

:check_setup
if errorlevel 1 goto failed

:dependencies
fc /b "requirements.txt" ".venv\installed-requirements.txt" >nul 2>&1
if not errorlevel 1 goto run
echo Installing the serial and Celio libraries. Internet access is needed the first time.
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r "requirements.txt"
if errorlevel 1 goto failed
copy /y "requirements.txt" ".venv\installed-requirements.txt" >nul
if errorlevel 1 goto failed

:run
".venv\Scripts\python.exe" -B "bridge.py" %*
if errorlevel 1 goto failed
popd
exit /b 0

:failed
echo The bridge could not start. Check the message above, then try again.
pause
popd
exit /b 1
