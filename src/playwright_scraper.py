"""
Alternative scraper using Playwright directly with cookie support
This bypasses Crawl4AI to have full control over cookies
"""
import asyncio
import json
import logging
import time
from pathlib import Path
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from bs4 import BeautifulSoup
from typing import Optional, Dict, List
from urllib.parse import urljoin
import requests as _requests


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PlaywrightScraper:
    """Direct Playwright scraper with full cookie control and persistent browser"""
    
    def __init__(self, config: Dict):
        self.config = config.get('scraper', {})
        self.timeout = self.config.get('timeout', 30) * 1000  # ms
        self.delay = self.config.get('delay_between_requests', 1)
        self.cookies = self._load_cookies()
        
        # Persistent browser instances (kept for compatibility; fetch_page uses requests)
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self._session = None
        
    def _load_cookies(self) -> Optional[List[Dict]]:
        """Load cookies from file"""
        cookies_file = self.config.get('cookies_file')
        if not cookies_file or not Path(cookies_file).exists():
            return None
            
        try:
            with open(cookies_file, 'r') as f:
                cookies = json.load(f)
            logger.info(f"Loaded {len(cookies)} cookies from {cookies_file}")
            return cookies
        except Exception as e:
            logger.error(f"Error loading cookies: {e}")
            return None
    
    async def initialize(self):
        """Initialize persistent browser instance"""
        if self.browser is not None:
            return  # Already initialized
        
        logger.info("Initializing persistent browser...")
        self.playwright = await async_playwright().start()
        
        # Launch browser
        self.browser = await self.playwright.chromium.launch(
            headless=True,
            args=['--disable-blink-features=AutomationControlled']
        )
        
        # Create context with cookies
        context_options = {
            'viewport': {'width': 1920, 'height': 1080},
            'user_agent': self.config.get('user_agent', 'Mozilla/5.0')
        }
        
        self.context = await self.browser.new_context(**context_options)
        
        # Add cookies if available
        if self.cookies:
            logger.info(f"Adding {len(self.cookies)} cookies to browser context")
            pw_cookies = []
            for cookie in self.cookies:
                pw_cookie = {
                    'name': cookie.get('name'),
                    'value': cookie.get('value'),
                    'domain': cookie.get('domain', ''),
                    'path': cookie.get('path', '/'),
                    'secure': cookie.get('secure', False),
                    'httpOnly': cookie.get('httpOnly', False),
                }
                if cookie.get('expiry'):
                    pw_cookie['expires'] = cookie['expiry']
                pw_cookies.append(pw_cookie)
            
            await self.context.add_cookies(pw_cookies)
        
        logger.info("✓ Browser initialized and ready")
    
    async def close(self):
        """Close browser and cleanup"""
        try:
            if self.context:
                await self.context.close()
                self.context = None
            if self.browser:
                await self.browser.close()
                self.browser = None
            if self.playwright:
                await self.playwright.stop()
                self.playwright = None
            logger.info("✓ Browser closed successfully")
        except Exception as e:
            logger.error(f"Error closing browser: {e}")
    
    def _build_requests_session(self) -> _requests.Session:
        """Build a requests.Session with cookies and headers."""
        session = _requests.Session()
        if self.cookies:
            for c in self.cookies:
                session.cookies.set(
                    c['name'], c['value'],
                    domain=c.get('domain', ''),
                    path=c.get('path', '/')
                )
        session.headers.update({
            'User-Agent': self.config.get(
                'user_agent',
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            ),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
        })
        return session

    async def fetch_page(self, url: str, retries: int = 3) -> Optional[str]:
        """Fetch page using requests (fast, cookie-auth friendly). Static Doxygen site — no JS needed."""
        # Build session lazily once per scraper instance
        if not hasattr(self, '_session') or self._session is None:
            self._session = self._build_requests_session()

        timeout_s = max(30, self.timeout // 1000)

        for attempt in range(1, retries + 1):
            try:
                logger.info(f"GET {url} (attempt {attempt}/{retries})")
                resp = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: self._session.get(url, timeout=timeout_s, allow_redirects=True)
                )

                html = resp.text

                if resp.status_code != 200:
                    logger.warning(f"HTTP {resp.status_code} for {url}")
                    if resp.status_code in (401, 403):
                        logger.error("⚠️  Auth error — run: python tools/refresh_cookies.py")
                        return None

                if not html or len(html) < 500:
                    logger.warning(f"Attempt {attempt}/{retries} — too short ({len(html) if html else 0} chars)")
                elif 'log in' in html[:2000].lower() or 'siemens id' in html[:2000].lower():
                    logger.warning("⚠️  Redirected to login page — run: python tools/refresh_cookies.py")
                    return None
                else:
                    logger.info(f"✓ Got {len(html):,} chars (HTTP {resp.status_code})")
                    return html

            except Exception as e:
                logger.warning(f"Attempt {attempt}/{retries} failed for {url}: {e}")

            if attempt < retries:
                wait_sec = attempt * 3
                logger.info(f"Retrying in {wait_sec}s...")
                await asyncio.sleep(wait_sec)

        logger.error(f"All {retries} attempts failed for {url}")
        return None

    
    def parse_html(self, html: str) -> BeautifulSoup:
        """Parse HTML"""
        return BeautifulSoup(html, 'lxml')
    
    def extract_links(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, str]]:
        """Extract links"""
        links = []
        for link in soup.find_all('a', href=True):
            href = link.get('href')
            links.append({
                'text': link.get_text(strip=True),
                'href': href,
                'absolute_url': urljoin(base_url, href),
                'title': link.get('title', '')
            })
        return links
    
    def extract_metadata(self, soup: BeautifulSoup) -> Dict[str, str]:
        """Extract metadata"""
        metadata = {}
        title_tag = soup.find('title')
        if title_tag:
            metadata['title'] = title_tag.get_text(strip=True)
        
        h1_tags = soup.find_all('h1')
        if h1_tags:
            metadata['main_heading'] = h1_tags[0].get_text(strip=True)
        
        return metadata


async def test_auth(url: str, cookies_file: str):
    """Test if authentication works"""
    config = {
        'scraper': {
            'cookies_file': cookies_file,
            'timeout': 30,
            'delay_between_requests': 1
        }
    }
    
    scraper = PlaywrightScraper(config)
    html = await scraper.fetch_page(url)
    
    if html:
        soup = scraper.parse_html(html)
        title = soup.find('title')
        h1 = soup.find('h1')
        
        print("\n" + "="*60)
        print("Authentication Test Results")
        print("="*60)
        print(f"Title: {title.get_text(strip=True) if title else 'N/A'}")
        print(f"H1: {h1.get_text(strip=True) if h1 else 'N/A'}")
        
        # Check for ITK patterns
        text = soup.get_text()
        itk_count = text.count('ITK_')
        print(f"ITK_ patterns found: {itk_count}")
        
        if 'log in' in text.lower() or 'siemens id' in text.lower():
            print("\n❌ FAILED - Still on login page")
            print("Your cookies are not working. Try:")
            print("1. Log in to the site in your browser")
            print("2. Export fresh cookies")
            print("3. Make sure you're on the docs page when exporting")
        else:
            print("\n✓ SUCCESS - Authentication worked!")
            if itk_count > 0:
                print(f"✓ Found {itk_count} ITK functions on the page")
        
        print("="*60)


if __name__ == '__main__':
    import sys
    if len(sys.argv) < 2:
        print("Usage: python playwright_scraper.py <url> [cookies.json]")
        sys.exit(1)
    
    url = sys.argv[1]
    cookies_file = sys.argv[2] if len(sys.argv) > 2 else 'cookies.json'
    
    asyncio.run(test_auth(url, cookies_file))
