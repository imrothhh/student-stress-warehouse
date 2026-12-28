@echo off
setlocal
pushd "%~dp0.."
wsl -d Ubuntu-24.04 -u root -- docker compose %*
set result=%errorlevel%
popd
exit /b %result%
