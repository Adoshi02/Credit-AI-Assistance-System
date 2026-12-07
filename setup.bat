@echo off
rem First-time setup: creates the .venv folder and installs everything the app needs.
cd /d "%~dp0"
echo Setting up the Credit Underwriting Assistant. The first run takes a few minutes...

py -3.12 -m venv .venv
if errorlevel 1 (
    echo.
    echo Could not find Python 3.12. Install it from https://www.python.org/downloads/ and run this again.
    pause
    exit /b 1
)

.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo Installing packages failed. Check your internet connection and run this again.
    pause
    exit /b 1
)

if not exist .env copy .env.example .env >nul

echo.
echo Setup finished.
echo Next: open the .env file and paste your Anthropic API key after ANTHROPIC_API_KEY=
echo Then double-click run.bat to start the app.
pause
