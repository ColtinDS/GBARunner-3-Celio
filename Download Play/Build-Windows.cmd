@echo off
rem Opens the local sender patcher with bundled Python or Python on PATH.
setlocal
set "ROOT=%~dp0"
if exist "%ROOT%runtime\python.exe" (
  "%ROOT%runtime\python.exe" "%ROOT%build_gui.py"
) else (
  python "%ROOT%build_gui.py"
)
if errorlevel 1 pause
