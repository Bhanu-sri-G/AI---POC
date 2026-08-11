"""
Cookie refresh helper — opens a visible browser so you can log in,
then saves ALL cookies (including HttpOnly session tokens) to cookies.json.

Run: python refresh_cookies.py
"""
import json
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

TARGET_URL = (
    "https://docs.sw.siemens.com/documentation/external/"
    "PL20221031256707711/en-US/tcrefs/ITKFunction/globals.html#index_a"
)
# Resolve cookies.json relative to project root regardless of where the script is run from
COOKIES_FILE = Path(__file__).parent.parent / "cookies.json"


async def main():
    print("=" * 60)
    print("  ITK Documentation - Cookie Refresh")
    print("=" * 60)
    print(f"\nOpening browser to:\n  {TARGET_URL}\n")
    print("Steps:")
    print("  1. A Chrome window will open")
    print("  2. Log in with your Siemens ID if prompted")
    print("  3. Wait until the ITK function list is fully visible")
    print("  4. Come back here and press Enter")
    print("=" * 60)

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=False,
            args=["--start-maximized"]
        )
        ctx = await browser.new_context(
            viewport=None,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )

        # Pre-load existing cookies to help with auto-login
        if Path(COOKIES_FILE).exists():
            try:
                with open(COOKIES_FILE) as f:
                    old_cookies = json.load(f)
                pw_cookies = []
                for c in old_cookies:
                    pw_cookie = {
                        "name":   c["name"],
                        "value":  c["value"],
                        "domain": c.get("domain", ""),
                        "path":   c.get("path", "/"),
                    }
                    if c.get("expiry"):
                        pw_cookie["expires"] = int(c["expiry"])
                    pw_cookies.append(pw_cookie)
                await ctx.add_cookies(pw_cookies)
                print(f"\n[Info] Pre-loaded {len(pw_cookies)} existing cookies.")
            except Exception as e:
                print(f"[Warn] Could not pre-load cookies: {e}")

        page = await ctx.new_page()
        try:
            await page.goto(TARGET_URL, wait_until="domcontentloaded", timeout=90000)
        except Exception as e:
            print(f"[Info] Page load note: {e}")
            print("(The page may still be loading — check the browser window)")

        print("\n>>> A browser window should now be open.")
        print(">>> Log in if needed, then wait for the ITK function list to load.")
        input(">>> Press Enter when the page is fully loaded... ")

        # Capture ALL cookies — including HttpOnly session tokens
        cookies = await ctx.cookies()

        with open(COOKIES_FILE, "w", encoding="utf-8") as f:
            json.dump(cookies, f, indent=2)

        print(f"\n✓ Saved {len(cookies)} cookies to {COOKIES_FILE}")

        # Validation
        try:
            title = await page.title()
            current_url = page.url
            print(f"✓ Page title : {title}")
            print(f"✓ Current URL: {current_url}")

            if "log in" in title.lower() or "siemens id" in title.lower():
                print("\n⚠  WARNING: Still on login page — make sure you are logged in before pressing Enter.")
            else:
                print("\n✓ Cookies look valid! Run the crawler with:")
                print(
                    '  python crawlers/header_first_crawler.py'
                    ' --max-pages 200'
                )
        except Exception:
            pass

        await browser.close()


if __name__ == "__main__":
    import sys
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    asyncio.run(main())
