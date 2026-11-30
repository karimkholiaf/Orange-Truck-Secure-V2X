@echo off
cd /d "%~dp0"
set OUT="%~dp0results\tests_20261112.txt"
echo === %date% %time% > %OUT%
python -m unittest -v test_autonomy test_dashboard >> %OUT% 2>&1
echo exit=%errorlevel% >> %OUT%
