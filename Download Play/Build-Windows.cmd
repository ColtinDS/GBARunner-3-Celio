@echo off
rem Opens the local sender builder with Python installed on this PC.
setlocal
set "ROOT=%~dp0"
if exist "%ROOT%runtime\python.exe" (
  "%ROOT%runtime\python.exe" "%ROOT%build_gui.py"
) else if exist "%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe" (
  "%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe" "%ROOT%build_gui.py"
) else (
  python "%ROOT%build_gui.py"
)
if errorlevel 1 pause
