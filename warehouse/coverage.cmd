@echo off
wsl.exe -d Ubuntu-24.04 -u airflow -- /mnt/d/student-stress-warehouse/.runtime/stress-ch/bin/clickhouse local --path /mnt/d/student-stress-warehouse/.runtime/stress-ch/warehouse --max_threads 2 --query "SELECT release_id, retained, submissions, excluded, cells, valid_answers FROM stress_dw.v_coverage ORDER BY release_id FORMAT PrettyCompact"
if errorlevel 1 echo Warehouse unavailable. Close other ClickHouse Local sessions using this path and retry.
pause
