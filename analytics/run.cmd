@echo off
setlocal
pushd "%~dp0.."
for %%s in (analysis workbook report verify) do (
    py -B analytics\%%s.py
    if errorlevel 1 goto failure
)
echo Review complete. Read "reports\phase7\Student stress findings.pdf" and "reports\phase7\Stress analysis.xlsx".
popd
pause
exit /b 0
:failure
echo Analysis stopped. Keep the last reviewed results until all four steps pass.
popd
pause
exit /b 1
