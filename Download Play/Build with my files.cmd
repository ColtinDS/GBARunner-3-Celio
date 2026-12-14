@echo off
cd /d "%~dp0"
python build_gui.py
if errorlevel 1 pause
