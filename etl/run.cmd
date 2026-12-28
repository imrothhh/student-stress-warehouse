@echo off
pushd "%~dp0.."
wsl.exe -d Ubuntu-24.04 -u airflow -- ./.runtime/stress-p3/bin/python -B etl/run.py
set "result=%errorlevel%"
popd
if not "%result%"=="0" echo ETL failed. See etl\reports\runs.jsonl for the last step.
pause
exit /b %result%
