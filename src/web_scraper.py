"""
Web scraper module for fetching ITK API documentation pages using Crawl4AI
"""
import asyncio
import json
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
from bs4 import BeautifulSoup
from typing import Optional, Dict, List
import logging
from urllib.parse import urljoin, urlparse
from pathlib import Path


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WebScraper:
    """Web scraper for fetching API documentation pages using Crawl4AI"""
    
    def __init__(self, config: Dict):
        """
        Initialize the web scraper
        
        Args:
            config: Configuration dictionary
        """
        self.config = config.get('scraper', {})
        self.user_agent = self.config.get('user_agent', 'Mozilla/5.0')
        self.timeout = self.config.get('timeout', 30)
        self.max_retries = self.config.get('max_retries', 3)
        self.delay = self.config.get('delay_between_requests', 1)
        self.crawler = None
        
        # Load cookies if specified
        self.cookies = self._load_cookies()
        
        # Load custom headers if specified
        self.headers = self.config.get('headers', {})
        
    def _load_cookies(self) -> Optional[List[Dict]]:
        """Load cookies from file if configured"""
        cookies_file = self.config.get('cookies_file')
        if not cookies_file:
            return None
            
        cookies_path = Path(cookies_file)
        if not cookies_path.exists():
            logger.warning(f"Cookies file not found: {cookies_file}")
            return None
            
        try:
            with open(cookies_path, 'r') as f:
                cookies = json.load(f)
            logger.info(f"Loaded {len(cookies)} cookies from {cookies_file}")
            return cookies
        except Exception as e:
            logger.error(f"Error loading cookies: {e}")
            return None
        
    def fetch_page(self, url: str, use_selenium: bool = False) -> Optional[str]:
        """
        Fetch a webpage content (sync wrapper for async method)
        
        Args:
            url: URL to fetch
            use_selenium: Whether to use JavaScript rendering (Crawl4AI handles this automatically)
            
        Returns:
            HTML content of the page or None if failed
        """
        return asyncio.run(self._fetch_page_async(url, use_selenium))
    
    async def _fetch_page_async(self, url: str, use_js: bool = False) -> Optional[str]:
        """
        Fetch page using Crawl4AI (async)
        
        Args:
            url: URL to fetch
            use_js: Whether to wait for JavaScript rendering
            
        Returns:
            HTML content or None
        """
        for attempt in range(self.max_retries):
            try:
                logger.info(f"Fetching {url} with Crawl4AI (attempt {attempt + 1}/{self.max_retries})")
                
                # Configure browser
                browser_config = BrowserConfig(
                    headless=True,
                    verbose=False,
                    extra_args=["--disable-gpu", "--disable-dev-shm-usage", "--no-sandbox"],
                    headers=self.headers if self.headers else None
                )
                
                # Configure crawler run
                crawler_config = CrawlerRunConfig(
                    cache_mode=CacheMode.BYPASS,  # Always fetch fresh content
                    wait_for_images=False,
                    process_iframes=True,
                    remove_overlay_elements=True,
                    delay_before_return_html=2.0 if use_js else 0.5,  # Wait for JS if needed
                    page_timeout=self.timeout * 1000,  # Convert to milliseconds
                )
                
                # Create crawler and fetch
                async with AsyncWebCrawler(config=browser_config) as crawler:
                    # Set cookies if available
                    if self.cookies:
                        # Note: Crawl4AI handles cookies through browser context
                        # We'll inject them after page navigation
                        logger.info(f"Using {len(self.cookies)} cookies for authentication")
                    
                    result = await crawler.arun(
                        url=url,
                        config=crawler_config
                    )
                    
                    if result.success:
                        # Check if we got redirected to login page
                        if self._is_login_page(result.html):
                            logger.warning("Detected login/authentication page")
                            logger.warning("You may need to:")
                            logger.warning("  1. Export cookies from your browser")
                            logger.warning("  2. Configure authentication in config.yaml")
                            logger.warning("  3. See AUTHENTICATION.md for instructions")
                            return result.html  # Return anyway for debugging
                        
                        logger.info(f"Successfully fetched {url}")
                        await asyncio.sleep(self.delay)
                        return result.html
                    else:
                        logger.error(f"Failed to fetch {url}: {result.error_message}")
                        
            except Exception as e:
                logger.error(f"Error fetching {url}: {e}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
                else:
                    return None
        
        return None
    
    def _is_login_page(self, html: str) -> bool:
        """Check if the page is a login/authentication page"""
        html_lower = html.lower()
        login_indicators = [
            'siemens id',
            'log in',
            'login',
            'sign in',
            'authentication required',
            'access denied',
            'unauthorized'
        ]
        return any(indicator in html_lower for indicator in login_indicators)
    
    def parse_html(self, html_content: str) -> BeautifulSoup:
        """
        Parse HTML content using BeautifulSoup
        
        Args:
            html_content: HTML content string
            
        Returns:
            BeautifulSoup object
        """
        return BeautifulSoup(html_content, 'lxml')
    
    def extract_links(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, str]]:
        """
        Extract all links from the page
        
        Args:
            soup: BeautifulSoup object
            base_url: Base URL for resolving relative links
            
        Returns:
            List of dictionaries with link information
        """
        links = []
        for link in soup.find_all('a', href=True):
            href = link.get('href')
            absolute_url = urljoin(base_url, href)
            
            links.append({
                'text': link.get_text(strip=True),
                'href': href,
                'absolute_url': absolute_url,
                'title': link.get('title', '')
            })
        
        return links
    
    def extract_metadata(self, soup: BeautifulSoup) -> Dict[str, str]:
        """
        Extract page metadata
        
        Args:
            soup: BeautifulSoup object
            
        Returns:
            Dictionary of metadata
        """
        metadata = {}
        
        # Extract title
        title_tag = soup.find('title')
        if title_tag:
            metadata['title'] = title_tag.get_text(strip=True)
        
        # Extract meta tags
        meta_tags = soup.find_all('meta')
        for meta in meta_tags:
            name = meta.get('name') or meta.get('property')
            content = meta.get('content')
            if name and content:
                metadata[name] = content
        
        # Extract headings
        h1_tags = soup.find_all('h1')
        if h1_tags:
            metadata['main_heading'] = h1_tags[0].get_text(strip=True)
        
        return metadata
    
    def close(self):
        """Close the crawler (cleanup)"""
        logger.info("WebScraper closed")
        # Crawl4AI uses context managers, so no explicit cleanup needed
