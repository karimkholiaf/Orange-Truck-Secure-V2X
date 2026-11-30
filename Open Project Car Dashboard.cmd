@echo off
cd /d "%~dp0Project_Car_Dashboard"
python launch.py
if errorlevel 1 pause
