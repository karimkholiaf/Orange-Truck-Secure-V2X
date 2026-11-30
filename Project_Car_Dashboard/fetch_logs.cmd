@echo off
cd /d "%~dp0"
scp -r -o BatchMode=yes autonomous-project-car:/home/uav/grad/project-car-dashboard/logs results\pi_logs > results\fetch_logs.txt 2>&1
echo exit=%errorlevel% >> results\fetch_logs.txt
