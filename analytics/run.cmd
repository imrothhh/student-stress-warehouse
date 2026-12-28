@echo off
setlocal
pushd "%~dp0.."
for %%s in (analysis verify) do (
    py -B analytics\%%s.py
    if errorlevel 1 goto failure
)
echo Analysis complete. Read the verified CSV files in analytics\results.
popd
pause
exit /b 0
:failure
echo Analysis stopped. Keep the last reviewed results until both steps pass.
popd
pause
exit /b 1
