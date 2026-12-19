@echo off
setlocal
pushd "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv
    if errorlevel 1 goto fallo
)
".venv\Scripts\python.exe" -c "import streamlit, folium, streamlit_folium, plotly, pandas, pyarrow, requests" >nul 2>&1
if errorlevel 1 (
   ".venv\Scripts\python.exe" -m pip install -r requirements.txt
   if errorlevel 1 goto fallo
)
".venv\Scripts\python.exe" -m streamlit run app.py --server.address=127.0.0.1
if errorlevel 1 goto fallo
popd
exit /b 0
:fallo
echo Revisa Python 3.12, la conexion para la instalacion y el mensaje anterior.
pause
popd
exit /b 1
