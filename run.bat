@echo off
rem Starts the app and opens it in your browser. Close this window to stop the app.
cd /d "%~dp0"
if not exist .venv\Scripts\streamlit.exe (
    echo The app isn't set up yet. Double-click setup.bat first.
    pause
    exit /b 1
)
.venv\Scripts\streamlit run app.py
