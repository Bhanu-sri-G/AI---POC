# Authentication Guide for Protected Documentation

Many ITK documentation sites require authentication (login). This guide shows you how to scrape authenticated content.

## The Problem

If you see output like this:
```
📄 Page Title: Siemens ID
📋 Main Headings: Log in
⚠ No standard ITK patterns found
```

**You're hitting a login page instead of the documentation!**

## Solutions

### Option 1: Export Cookies from Browser (Recommended)

This is the easiest method - use cookies from your authenticated browser session.

#### Step 1: Log in to the documentation site
1. Open the ITK documentation in your browser
2. Log in with your credentials
3. Navigate to a documentation page to confirm you're logged in

#### Step 2: Export cookies using a browser extension

**Chrome/Edge:**
1. Install extension: [Get cookies.txt LOCALLY](https://chrome.google.com/webstore/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc)
2. Click the extension icon on the documentation page
3. Click "Export" → Save as `cookies.txt`

**Firefox:**
1. Install add-on: [cookies.txt](https://addons.mozilla.org/en-US/firefox/addon/cookies-txt/)
2. Click the add-on icon
3. Export cookies for the current site

#### Step 3: Convert cookies.txt to JSON (if needed)

If you have `cookies.txt` format, convert it:

```powershell
# Use the provided conversion script
python convert_cookies.py cookies.txt cookies.json
```

Or manually export as JSON using: [EditThisCookie](https://chrome.google.com/webstore/detail/editthiscookie/fngmhnnpilhplaeedifhccceomclgfbg)
- Click extension → Export → Copy
- Save to `cookies.json`

#### Step 4: Configure the scraper

Edit `config.yaml`:
```yaml
scraper:
  cookies_file: "cookies.json"  # Path to your exported cookies
```

#### Step 5: Run the scraper

```powershell
python main.py "https://your-protected-url"
```

The scraper will now use your authenticated session!

### Option 2: Use Session Headers

If you know your session token:

1. **Find your session cookie:**
   - Open DevTools (F12)
   - Go to Application → Cookies
   - Find cookies like `session_id`, `auth_token`, etc.

2. **Configure in `config.yaml`:**
```yaml
scraper:
  headers:
    Cookie: "session_id=YOUR_SESSION_ID; auth_token=YOUR_TOKEN"
```

### Option 3: Programmatic Login (Advanced)

For sites with simple login forms, you can add login credentials:

**Edit `config.yaml`:**
```yaml
scraper:
  username: "your_username"
  password: "your_password"
  login_url: "https://login-page-url"
```

**Note:** This requires modifying `web_scraper.py` to handle the login flow.

## Cookie Formats

### JSON Format (Recommended)
```json
[
  {
    "name": "session_id",
    "value": "abc123...",
    "domain": ".siemens.com",
    "path": "/",
    "secure": true,
    "httpOnly": true
  }
]
```

### Netscape Format (cookies.txt)
```
# Netscape HTTP Cookie File
.siemens.com    TRUE    /    TRUE    0    session_id    abc123...
```

## Troubleshooting

### Still seeing login page?

1. **Verify cookies are valid:**
   ```powershell
   # Check your cookies file exists
   cat cookies.json
   ```

2. **Check cookie expiration:**
   - Cookies expire after some time
   - Log in again and re-export

3. **Try with JavaScript rendering:**
   ```powershell
   python main.py "https://url" -s
   ```

4. **Check the domain:**
   - Cookies must match the documentation domain
   - Example: cookies for `.siemens.com` work on all Siemens subdomains

### Cookies not loading?

Check the log output:
```
INFO:src.web_scraper:Loaded 5 cookies from cookies.json
```

If you don't see this, check:
- File path is correct in `config.yaml`
- File is valid JSON
- File is not empty

### Session expired?

Re-export cookies:
1. Log in again in your browser
2. Export fresh cookies
3. Replace `cookies.json`
4. Run scraper again

## Security Notes

⚠️ **Important:**
- **Never commit `cookies.json`** to version control
- Cookies contain authentication tokens
- Add to `.gitignore`: `cookies.json`
- Regenerate cookies periodically

## Helper Scripts

### Convert Cookies.txt to JSON

Save this as `convert_cookies.py`:

```python
import json
import sys

def convert_cookies(txt_file, json_file):
    """Convert Netscape cookies.txt to JSON format"""
    cookies = []
    
    with open(txt_file, 'r') as f:
        for line in f:
            if line.startswith('#') or not line.strip():
                continue
            
            parts = line.strip().split('\t')
            if len(parts) >= 7:
                cookie = {
                    'domain': parts[0],
                    'httpOnly': parts[1] == 'TRUE',
                    'path': parts[2],
                    'secure': parts[3] == 'TRUE',
                    'expiry': int(parts[4]) if parts[4] != '0' else None,
                    'name': parts[5],
                    'value': parts[6]
                }
                cookies.append(cookie)
    
    with open(json_file, 'w') as f:
        json.dump(cookies, f, indent=2)
    
    print(f"✓ Converted {len(cookies)} cookies to {json_file}")

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("Usage: python convert_cookies.py cookies.txt cookies.json")
        sys.exit(1)
    
    convert_cookies(sys.argv[1], sys.argv[2])
```

Usage:
```powershell
python convert_cookies.py cookies.txt cookies.json
```

## Quick Reference

### Full Workflow

```powershell
# 1. Log in to docs site in browser
# 2. Export cookies → save as cookies.json
# 3. Configure
notepad config.yaml
# Add: cookies_file: "cookies.json"

# 4. Run scraper
python main.py "https://protected-docs-url"

# 5. Check output
ls output/
# Look for tccore_aom_apis.json, tccore_aom_vector_db.json, etc.
```

### Testing Authentication

```powershell
# Test if authentication works by running a quick crawl
python main.py "https://protected-url"

# Should see documentation content in the output/, NOT an error or login page
```

## Alternative: Public Documentation

Some Siemens ITK documentation may be available publicly:
- Check for public mirrors
- Look for PDF downloads
- Contact Siemens support for public access

## Need Help?

1. Run a test crawl: `python main.py "url"` and check output in `output/`
2. Verify you can access the page in your browser while logged in
3. Check logs in `itk_scraper.log`
4. Re-export cookies if the session has expired: `python tools/refresh_cookies.py`
