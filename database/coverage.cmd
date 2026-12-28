@echo off
wsl.exe -d Ubuntu-24.04 -u airflow -- psql -X -d stress_oltp -P pager=off -c "SELECT release_id,received,eligible,pending,excluded,cells FROM survey.coverage ORDER BY 1"
if errorlevel 1 echo Check that PostgreSQL 16 is running in Ubuntu-24.04.
pause
