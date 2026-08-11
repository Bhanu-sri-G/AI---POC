# Virtual Environment Quick Reference

## Why Use a Virtual Environment?

A virtual environment (venv) keeps your project dependencies isolated from:
- Other Python projects on your system
- Your system-wide Python installation
- Potential version conflicts

## Creating a Virtual Environment

### Windows PowerShell
```powershell
python -m venv venv
```

### Windows CMD
```cmd
python -m venv venv
```

### Linux/Mac
```bash
python3 -m venv venv
```

## Activating the Virtual Environment

**You must activate the venv before installing or using packages!**

### Windows PowerShell
```powershell
.\venv\Scripts\Activate.ps1
```

If you get an execution policy error:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
.\venv\Scripts\Activate.ps1
```

### Windows CMD
```cmd
venv\Scripts\activate.bat
```

### Linux/Mac
```bash
source venv/bin/activate
```

### Success Indicator
When activated, you'll see `(venv)` at the start of your command prompt:
```
(venv) PS C:\Users\...\ITK_CODE_GEN>
```

## Installing Packages in Virtual Environment

**Always activate first, then install:**

```bash
# Activate venv (see above)
# Then install
pip install -r requirements.txt
```

## Deactivating

When you're done working:
```bash
deactivate
```

## Common Commands

```bash
# Check which Python you're using
where python          # Windows
which python          # Linux/Mac

# Check which pip you're using
where pip             # Windows  
which pip             # Linux/Mac

# List installed packages in venv
pip list

# Check if a package is installed
pip show crawl4ai
```

## Daily Workflow

### Starting Work
```powershell
# 1. Navigate to project
cd "C:\Users\s.prabakaran.g\Desktop\New folder\ITK_CODE_GEN"

# 2. Activate venv
.\venv\Scripts\Activate.ps1

# 3. Work on your project
python main.py "https://url"
```

### Ending Work
```bash
# Deactivate when done
deactivate
```

## Troubleshooting

### "Cannot activate - file not found"
- Make sure you're in the project directory
- Check if `venv` folder exists
- Recreate if needed: `python -m venv venv`

### "Permission denied" or "Execution policy error"
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### "pip installs to wrong location"
- Make sure venv is activated (check for `(venv)` in prompt)
- Use `python -m pip install` instead of `pip install`

### "ModuleNotFoundError" when running script
- Activate venv first!
- Reinstall packages: `pip install -r requirements.txt`

### Starting Fresh
```powershell
# Deactivate
deactivate

# Delete old venv
Remove-Item -Recurse -Force venv  # PowerShell
# or
rmdir /s /q venv                  # CMD

# Create new venv
python -m venv venv

# Activate and reinstall
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Automated Setup

Instead of doing this manually, use the setup scripts:

**Windows PowerShell:**
```powershell
.\setup.ps1
```

**Windows CMD:**
```cmd
setup.bat
```

These scripts:
- ✅ Create virtual environment
- ✅ Activate it
- ✅ Install all dependencies
- ✅ Install Playwright browsers
- ✅ Verify installation

## Additional Resources

- [INSTALLATION.md](INSTALLATION.md) - Full installation guide
- [Python venv docs](https://docs.python.org/3/library/venv.html)
- [QUICKSTART.md](QUICKSTART.md) - Quick start guide
