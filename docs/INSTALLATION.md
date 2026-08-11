# Installation Guide for ITK Documentation Scraper

This guide will help you set up the ITK Documentation Scraper with Crawl4AI.

## Quick Start (Windows PowerShell)

**Option 1: Automated Setup (Recommended)**
```powershell
# Run the setup script
.\setup.ps1
```

**Option 2: Manual Setup**
```powershell
# 1. Create and activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Install Playwright browsers
playwright install

# 4. Test
python main.py "https://example.com"
```

**For Windows CMD users:**
```cmd
setup.bat
```

## Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

## Step-by-Step Installation

### 1. Create a Virtual Environment (Recommended)

Creating a virtual environment keeps your project dependencies isolated from other Python projects.

#### Windows PowerShell:
```powershell
# Navigate to the project directory
cd "C:\Users\s.prabakaran.g\Desktop\New folder\ITK_CODE_GEN"

# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\Activate.ps1

# If you get execution policy error, run:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
# Then try activating again:
.\venv\Scripts\Activate.ps1
```

#### Windows CMD:
```cmd
python -m venv venv
venv\Scripts\activate.bat
```

#### Linux/Mac:
```bash
python3 -m venv venv
source venv/bin/activate
```

You'll see `(venv)` in your prompt when the virtual environment is active.

### 2. Install Python Dependencies

**Make sure your virtual environment is activated** (you should see `(venv)` in your prompt).

```bash
pip install -r requirements.txt
```

This will install all required packages including:
- crawl4ai (AI-optimized web scraping)
- playwright (browser automation)
- beautifulsoup4 (HTML parsing)
- pydantic (data validation)
- networkx (graph processing)
- and more...

### 3. Install Playwright Browsers

Crawl4AI uses Playwright for browser automation. After installing the Python packages, install the browser binaries:

```bash
playwright install
```

Or install a specific browser:

```bash
# Install only Chromium (recommended)
playwright install chromium

# Or install all browsers (takes more space)
playwright install
```

### 4. Verify Installation

Test if everything is installed correctly:

```bash
python -c "from crawl4ai import AsyncWebCrawler; print('Crawl4AI is ready!')"
```

If you see "Crawl4AI is ready!" without errors, you're good to go!

### 5. Optional: Set Up Environment Variables

Copy the example environment file:

```bash
# Windows PowerShell
Copy-Item .env.example .env

# Linux/Mac
cp .env.example .env
```

Edit `.env` if you need to configure:
- API credentials
- Database URLs
- API keys

### 6. First Run

Try scraping a test URL:

```bash
python main.py "https://example.com"
```

For ITK documentation:

```bash
python main.py "https://docs.plm.automation.siemens.com/tdoc/itk_api/latest/"
```

## Working with Virtual Environment

### Every Time You Open a New Terminal

You need to activate the virtual environment:

**Windows PowerShell:**
```powershell
cd "C:\Users\s.prabakaran.g\Desktop\New folder\ITK_CODE_GEN"
.\venv\Scripts\Activate.ps1
```

**Windows CMD:**
```cmd
venv\Scripts\activate.bat
```

**Linux/Mac:**
```bash
source venv/bin/activate
```

### To Deactivate

When you're done working:
```bash
deactivate
```

### To Delete Virtual Environment

If you need to start fresh:

**Windows:**
```powershell
deactivate  # First deactivate
Remove-Item -Recurse -Force venv  # Delete the folder
```

**Linux/Mac:**
```bash
deactivate
rm -rf venv
```

Then recreate: `python -m venv venv`

## Common Installation Issues

### Issue: "Execution Policy Error" on Windows

**Error**: `cannot be loaded because running scripts is disabled on this system`

**Solution**:
```powershell
# Run this command in PowerShell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Then activate again
.\venv\Scripts\Activate.ps1
```

### Issue: "pip is not recognized"

**Solution**: Make sure Python is in your PATH, or use:
```powershell
python -m pip install -r requirements.txt
```

### Issue: "python is not recognized"

**Solution**: 
1. Install Python from https://www.python.org/
2. During installation, check "Add Python to PATH"
3. Or use `py` instead of `python`:
```powershell
py -m venv venv
```

### Issue: "playwright executable doesn't exist"

**Solution**: Install Playwright browsers:
```bash
playwright install
```

### Issue: "ModuleNotFoundError: No module named 'crawl4ai'"

**Solution**: Install requirements:
```bash
pip install -r requirements.txt
```

### Issue: Slow installation

**Solution**: Playwright downloads browser binaries (~300MB). This is normal and only happens once.

### Issue: Permission errors on Windows

**Solution**: Run PowerShell as Administrator:
```bash
# Right-click PowerShell → Run as Administrator
pip install -r requirements.txt
playwright install
```

### Issue: SSL certificate errors

**Solution**: Update certifi:
```bash
pip install --upgrade certifi
```

## Platform-Specific Notes

### Windows
- PowerShell or CMD works fine
- May need to run as Administrator for Playwright installation
- Use quotes around URLs: `python main.py "https://url"`

### Linux
- May need to install system dependencies:
  ```bash
  # Ubuntu/Debian
  sudo apt-get install libnss3 libnspr4 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libpango-1.0-0 libcairo2 libasound2
  ```

### macOS
- Should work out of the box
- If issues with permissions, use:
  ```bash
  pip install --user -r requirements.txt
  ```

## Testing Your Installation

Run a quick agent query test:

```bash
python tools/test_query.py
```

Edit the `QUERY` variable inside that file to try different questions.

## Next Steps

1. ✅ Installation complete
2. 📝 Read [QUICKSTART.md](QUICKSTART.md) for usage examples
3. 📚 Check [README.md](README.md) for full documentation
4. 🚀 Start scraping ITK documentation!

## Updating

To update to the latest versions:

```bash
# Update Python packages
pip install --upgrade -r requirements.txt

# Update Playwright browsers
playwright install
```

## Uninstalling

To completely remove:

```bash
# Uninstall Python packages
pip uninstall -r requirements.txt -y

# Remove Playwright browsers (optional)
# Windows
rmdir /s %USERPROFILE%\AppData\Local\ms-playwright

# Linux/Mac
rm -rf ~/Library/Caches/ms-playwright
```

## Getting Help

- Check logs in `itk_scraper.log`
- Review [README.md](README.md) troubleshooting section
- Check Crawl4AI docs: https://crawl4ai.com/
- Check Playwright docs: https://playwright.dev/

Happy scraping! 🚀
