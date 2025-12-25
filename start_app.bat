@echo off
echo 🌊 FloatChat Startup Script
echo ================================

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python is not installed or not in PATH
    echo Please install Python and try again
    pause
    exit /b 1
)

REM Check if virtual environment exists
if not exist "floatchat_env" (
    echo ⚠️  Virtual environment not found
    echo Please run: python -m venv floatchat_env
    echo Then activate it and install requirements
    pause
    exit /b 1
)

REM Activate virtual environment
echo 🔧 Activating virtual environment...
call floatchat_env\Scripts\activate.bat

REM Start the application
echo 🚀 Starting FloatChat...
python start_app.py

pause
