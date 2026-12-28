@echo off
pushd "%~dp0.."
py -m streamlit run app\app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true --browser.gatherUsageStats false
popd
pause
