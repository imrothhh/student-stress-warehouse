@echo off
pushd "%~dp0.."
wsl.exe -d Ubuntu-24.04 -u airflow -- bash etl/coverage.sh
set "result=%errorlevel%"
popd
if not "%result%"=="0" echo Check ClickHouse Local and the Phase 5 CURRENT file.
pause
exit /b %result%
