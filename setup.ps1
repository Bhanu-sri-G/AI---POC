# Setup script for ITK Documentation Scraper
# Run this script to set up your development environment

Write-Host "================================" -ForegroundColor Cyan
Write-Host "ITK Documentation Scraper Setup" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""

# Check if Python is available
Write-Host "Checking Python installation..." -ForegroundColor Yellow
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    $pythonCmd = Get-Command py -ErrorAction SilentlyContinue
    if (-not $pythonCmd) {
        Write-Host "ERROR: Python is not installed or not in PATH" -ForegroundColor Red
        Write-Host "Please install Python 3.8+ from https://www.python.org/" -ForegroundColor Red
        exit 1
    }
    $python = "py"
} else {
    $python = "python"
}

Write-Host "✓ Python found: $python" -ForegroundColor Green

# Check Python version
$version = & $python --version
Write-Host "  Version: $version" -ForegroundColor Gray
Write-Host ""

# Create virtual environment
Write-Host "Creating virtual environment..." -ForegroundColor Yellow
if (Test-Path "venv") {
    Write-Host "  Virtual environment already exists" -ForegroundColor Gray
    $response = Read-Host "Do you want to recreate it? (y/N)"
    if ($response -eq "y" -or $response -eq "Y") {
        Write-Host "  Removing old virtual environment..." -ForegroundColor Gray
        Remove-Item -Recurse -Force venv
        & $python -m venv venv
        Write-Host "✓ Virtual environment recreated" -ForegroundColor Green
    }
} else {
    & $python -m venv venv
    Write-Host "✓ Virtual environment created" -ForegroundColor Green
}
Write-Host ""

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
$activateScript = ".\venv\Scripts\Activate.ps1"

# Check execution policy
try {
    & $activateScript
    Write-Host "✓ Virtual environment activated" -ForegroundColor Green
} catch {
    Write-Host "! Execution policy prevents activation" -ForegroundColor Yellow
    Write-Host "  Updating execution policy..." -ForegroundColor Yellow
    Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force
    & $activateScript
    Write-Host "✓ Virtual environment activated" -ForegroundColor Green
}
Write-Host ""

# Install dependencies
Write-Host "Installing Python dependencies..." -ForegroundColor Yellow
& pip install --upgrade pip
& pip install -r requirements.txt
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Dependencies installed" -ForegroundColor Green
} else {
    Write-Host "ERROR: Failed to install dependencies" -ForegroundColor Red
    exit 1
}
Write-Host ""

# Install Playwright browsers
Write-Host "Installing Playwright browsers..." -ForegroundColor Yellow
Write-Host "  (This may take a few minutes and download ~300MB)" -ForegroundColor Gray
& playwright install chromium
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Playwright browsers installed" -ForegroundColor Green
} else {
    Write-Host "! Warning: Playwright installation had issues" -ForegroundColor Yellow
    Write-Host "  You can run 'playwright install' manually later" -ForegroundColor Gray
}
Write-Host ""

# Verify installation
Write-Host "Verifying installation..." -ForegroundColor Yellow
& python -c "from crawl4ai import AsyncWebCrawler; print('Crawl4AI is ready!')"
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Installation verified successfully" -ForegroundColor Green
} else {
    Write-Host "! Verification failed, but you can try running the scraper" -ForegroundColor Yellow
}
Write-Host ""

# Success message
Write-Host "================================" -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Green
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. To use the scraper, make sure venv is activated:" -ForegroundColor White
Write-Host "   .\venv\Scripts\Activate.ps1" -ForegroundColor Gray
Write-Host ""
Write-Host "2. Run the scraper:" -ForegroundColor White
Write-Host "   python main.py `"https://your-itk-docs-url`"" -ForegroundColor Gray
Write-Host ""
Write-Host "3. See QUICKSTART.md for more examples" -ForegroundColor White
Write-Host ""
Write-Host "The virtual environment is currently ACTIVE (venv)" -ForegroundColor Green
Write-Host "To deactivate later, run: deactivate" -ForegroundColor Gray
Write-Host ""
