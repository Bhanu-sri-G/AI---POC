@echo off
REM Setup script for ITK Documentation Scraper (Windows CMD)

echo ================================
echo ITK Documentation Scraper Setup
echo ================================
echo.

REM Check if Python is available
echo Checking Python installation...
where python >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    where py >nul 2>nul
    if %ERRORLEVEL% NEQ 0 (
        echo ERROR: Python is not installed or not in PATH
        echo Please install Python 3.8+ from https://www.python.org/
        exit /b 1
    )
    set PYTHON=py
) else (
    set PYTHON=python
)

echo [OK] Python found
echo.

REM Create virtual environment
echo Creating virtual environment...
if exist venv (
    echo Virtual environment already exists
    set /p RECREATE="Do you want to recreate it? (y/N): "
    if /i "%RECREATE%"=="y" (
        echo Removing old virtual environment...
        rmdir /s /q venv
        %PYTHON% -m venv venv
        echo [OK] Virtual environment recreated
    )
) else (
    %PYTHON% -m venv venv
    echo [OK] Virtual environment created
)
echo.

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat
echo [OK] Virtual environment activated
echo.

REM Install dependencies
echo Installing Python dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt
if %ERRORLEVEL% EQU 0 (
    echo [OK] Dependencies installed
) else (
    echo ERROR: Failed to install dependencies
    exit /b 1
)
echo.

REM Install Playwright
echo Installing Playwright browsers...
echo (This may take a few minutes and download ~300MB)
playwright install chromium
if %ERRORLEVEL% EQU 0 (
    echo [OK] Playwright browsers installed
) else (
    echo Warning: Playwright installation had issues
    echo You can run 'playwright install' manually later
)
echo.

REM Verify
echo Verifying installation...
python -c "from crawl4ai import AsyncWebCrawler; print('Crawl4AI is ready!')"
if %ERRORLEVEL% EQU 0 (
    echo [OK] Installation verified successfully
) else (
    echo Warning: Verification failed
)
echo.

echo ================================
echo Setup Complete!
echo ================================
echo.
echo Next steps:
echo 1. The virtual environment is already active
echo 2. Run: python main.py "https://your-itk-docs-url"
echo 3. See QUICKSTART.md for more examples
echo.
echo To activate venv in future sessions: venv\Scripts\activate.bat
echo To deactivate: deactivate
echo.

pause
