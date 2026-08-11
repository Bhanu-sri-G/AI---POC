"""
Header-First Crawler for ITK API Documentation

APPROACH COMPARISON:
====================
OLD APPROACH (recursive_crawler.py):
  - Starts from globals.html (alphabetical API index)
  - Detects each API name, then follows link to its header file
  - Same header file (e.g., aom_8h.html) gets visited N times for N APIs
  - Inefficient: redundant page fetches

NEW APPROACH (this file - header_first_crawler.py):
  - Starts from files.html (header file index)
  - Discovers ALL header files in one pass
  - Visits each header file ONCE
  - Extracts ALL APIs from that header file in a single pass
  - Efficient: each page visited only once

WHY THIS IS BETTER:
  - If aom.h has 50 APIs, old approach visits aom_8h.html 50 times
  - This approach visits aom_8h.html ONCE and extracts all 50 APIs

OUTPUT FILES (distinct names for comparison):
  - output/header_first_apis_<timestamp>.json
  - output/header_first_final.json

Run:
    python header_first_crawler.py
    python header_first_crawler.py --max-pages 200
"""
 
import asyncio
import json
import logging
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Set, Optional, Any
from urllib.parse import urljoin, urlparse
from collections import defaultdict

# Add project root to sys.path so src/ modules are importable when run from crawlers/
sys.path.insert(0, str(Path(__file__).parent.parent))

import yaml
from bs4 import BeautifulSoup

from src.playwright_scraper import PlaywrightScraper
from src.api_parser import APIParser
from src.models import APIElement, APIType, Parameter


# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


# =============================================================================
# CONFIGURATION
# =============================================================================
BASE_URL = (
    "https://docs.sw.siemens.com/documentation/external/"
    "PL20221031256707711/en-US/tcrefs/ITKFunction/"
)

# KEY DIFFERENCE: We start from the FILES INDEX, not the API index
FILES_INDEX_URL = BASE_URL + "files.html"

OUTPUT_DIR = Path(__file__).parent.parent / "output"


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def is_header_file_page(url: str) -> bool:
    """
    Check if URL is a Doxygen header file reference page.
    
    Header file pages end in _8h.html (e.g., aom_8h.html for aom.h)
    We EXCLUDE _8h_source.html which is raw source code, not API docs.
    """
    path = urlparse(url).path
    # Exclude source viewer pages
    if re.search(r'_8h_source\.html$', path, re.IGNORECASE):
        return False
    return bool(re.search(r'_8h\.html$', path, re.IGNORECASE))


def normalize_url(url: str) -> str:
    """Remove fragments and normalize URL for comparison."""
    parsed = urlparse(url)
    return parsed._replace(fragment="").geturl()


def extract_header_name_from_url(url: str) -> Optional[str]:
    """
    Extract the header file name from a Doxygen URL.
    
    e.g., 'aom_8h.html' -> 'aom.h'
    """
    match = re.search(r'/([^/]+)_8h\.html', url)
    if match:
        # Convert underscore encoding back to actual name
        name = match.group(1)
        # Doxygen encodes underscores as _8 sometimes, handle common cases
        return f"{name}.h"
    return None


# =============================================================================
# MAIN CRAWLER CLASS
# =============================================================================

class HeaderFirstCrawler:
    """
    Header-file-first approach crawler.
    
    STRATEGY:
    1. Fetch files.html to get list of all header files
    2. For each header file page (*_8h.html):
       - Visit it ONCE
       - Extract ALL APIs defined in that header
    3. Group APIs by their header file for organized output
    """
    
    def __init__(self, config: Dict):
        """
        Initialize the header-first crawler.
        
        Args:
            config: Configuration dictionary from config.yaml
        """
        self.config = config
        self.scraper = PlaywrightScraper(config)
        self.parser = APIParser(config)
        
        # Tracking
        self.visited_urls: Set[str] = set()
        self.header_files_discovered: List[str] = []  # List of header file URLs
        self.apis_by_header: Dict[str, List[APIElement]] = defaultdict(list)
        self.all_apis: List[APIElement] = []
        
        # Statistics
        self.stats = {
            "pages_fetched": 0,
            "header_files_processed": 0,
            "total_apis_extracted": 0,
            "apis_with_params": 0,
            "apis_without_params": 0,
        }
        
        # Output directory
        OUTPUT_DIR.mkdir(exist_ok=True, parents=True)
    
    async def discover_header_files(self) -> List[str]:
        """
        STEP 1: Discover all header files from the files.html index.
        
        This is the KEY DIFFERENCE from the old approach.
        Instead of finding APIs and then their headers, we find
        ALL headers first.
        
        Returns:
            List of header file page URLs (e.g., aom_8h.html)
        """
        logger.info("=" * 60)
        logger.info("STEP 1: DISCOVERING ALL HEADER FILES")
        logger.info(f"  Fetching: {FILES_INDEX_URL}")
        logger.info("=" * 60)
        
        html = await self.scraper.fetch_page(FILES_INDEX_URL)
        if not html:
            logger.error("Failed to fetch files.html index!")
            return []
        
        self.stats["pages_fetched"] += 1
        soup = BeautifulSoup(html, "lxml")
        
        header_urls = []
        
        # Find all links to header file pages
        for link in soup.find_all("a", href=True):
            href = link.get("href", "")
            absolute_url = urljoin(FILES_INDEX_URL, href)
            
            if is_header_file_page(absolute_url):
                normalized = normalize_url(absolute_url)
                if normalized not in self.visited_urls:
                    header_urls.append(absolute_url)
                    header_name = extract_header_name_from_url(absolute_url)
                    logger.debug(f"  Found header: {header_name} -> {absolute_url}")
        
        # Remove duplicates while preserving order
        seen = set()
        unique_headers = []
        for url in header_urls:
            norm = normalize_url(url)
            if norm not in seen:
                seen.add(norm)
                unique_headers.append(url)
        
        self.header_files_discovered = unique_headers
        logger.info(f"✓ Discovered {len(unique_headers)} header files")
        
        return unique_headers
    
    async def process_header_file(self, header_url: str) -> List[APIElement]:
        """
        STEP 2: Process a single header file page and extract ALL APIs.
        
        This visits the header file page ONCE and extracts every API
        defined in that header.
        
        Args:
            header_url: URL of the header file page (e.g., aom_8h.html)
            
        Returns:
            List of APIElement objects extracted from this header
        """
        normalized = normalize_url(header_url)
        
        # Skip if already visited
        if normalized in self.visited_urls:
            return []
        
        self.visited_urls.add(normalized)
        header_name = extract_header_name_from_url(header_url) or "unknown.h"
        
        logger.info(f"  Processing: {header_name}")
        
        html = await self.scraper.fetch_page(header_url)
        if not html:
            logger.warning(f"    Failed to fetch: {header_url}")
            return []
        
        self.stats["pages_fetched"] += 1
        self.stats["header_files_processed"] += 1
        
        soup = BeautifulSoup(html, "lxml")
        
        # Extract ALL APIs from this page using the existing parser
        # The parser's _parse_doxygen_function_detail method extracts
        # all memitem divs (each containing one API)
        apis = self.parser.parse_page(soup, header_url)
        
        # Tag each API with its header file
        for api in apis:
            if not api.module or api.module == "_":
                api.module = header_name.replace(".h", "").upper()
            # Store in our header-grouped dictionary
            self.apis_by_header[header_name].append(api)
        
        logger.info(f"    ✓ Extracted {len(apis)} APIs from {header_name}")
        
        return apis
    
    async def crawl(self, max_pages: int = 100) -> Dict[str, Any]:
        """
        Main crawl method - implements header-first approach.
        
        Args:
            max_pages: Maximum number of header file pages to process
            
        Returns:
            Results dictionary with all extracted APIs
        """
        logger.info("=" * 60)
        logger.info("HEADER-FIRST CRAWLER STARTED")
        logger.info("=" * 60)
        logger.info(f"  Max pages: {max_pages}")
        logger.info(f"  Output: {OUTPUT_DIR}/header_first_*.json")
        logger.info("=" * 60)
        
        # Initialize browser
        await self.scraper.initialize()
        
        try:
            # STEP 1: Discover all header files
            header_urls = await self.discover_header_files()
            
            if not header_urls:
                logger.error("No header files discovered!")
                return {"error": "No header files found"}
            
            # STEP 2: Process each header file (up to max_pages)
            logger.info("=" * 60)
            logger.info("STEP 2: PROCESSING HEADER FILES")
            logger.info(f"  Will process up to {max_pages} header files")
            logger.info("=" * 60)
            
            pages_processed = 0
            for i, header_url in enumerate(header_urls):
                if pages_processed >= max_pages:
                    logger.info(f"Reached max pages limit ({max_pages})")
                    break
                
                logger.info(f"[{i+1}/{min(len(header_urls), max_pages)}]")
                
                apis = await self.process_header_file(header_url)
                self.all_apis.extend(apis)
                
                # Update stats
                for api in apis:
                    params = getattr(api, "parameters", []) or []
                    if params:
                        self.stats["apis_with_params"] += 1
                    else:
                        self.stats["apis_without_params"] += 1
                
                pages_processed += 1
                
                # Small delay to be respectful
                await asyncio.sleep(0.5)
            
            self.stats["total_apis_extracted"] = len(self.all_apis)
            
            # Build results
            results = self._build_results()
            
            # Save results
            self._save_results(results)
            
            return results
            
        finally:
            await self.scraper.close()
    
    def _build_results(self) -> Dict[str, Any]:
        """Build the results dictionary."""
        # Convert APIs to serializable format
        apis_data = []
        for api in self.all_apis:
            params = []
            for p in getattr(api, "parameters", []) or []:
                params.append({
                    "name": p.name,
                    "type": p.type,
                    "direction": p.direction,
                    "description": p.description,
                })
            
            apis_data.append({
                "id": getattr(api, "id", ""),
                "name": api.name,
                "type": getattr(api.api_type, "value", "function"),
                "module": getattr(api, "module", None),
                "header_file": self._get_header_for_api(api),
                "url": getattr(api, "url", ""),
                "description": getattr(api, "description", "") or "",
                "parameters": params,
                "return_type": getattr(api, "return_type", None),
                "return_description": getattr(api, "return_description", None),
                "code_snippet": getattr(api, "code_snippet", None),
                "related_links": getattr(api, "related_links", []) or [],
                "tags": getattr(api, "tags", []) or [],
                "metadata": getattr(api, "metadata", {}) or {},
                "deprecated": getattr(api, "deprecated", False),
            })
        
        # Group by header file for comparison
        apis_by_header = defaultdict(list)
        for api in apis_data:
            header = api.get("header_file", "unknown.h")
            apis_by_header[header].append(api)
        
        return {
            "crawler_type": "header_first",
            "approach": "Visit each header file ONCE, extract ALL APIs per file",
            "timestamp": datetime.now().isoformat(),
            "statistics": {
                **self.stats,
                "unique_header_files": len(apis_by_header),
                "completion_rate": f"{self.stats['apis_with_params'] * 100 // max(self.stats['total_apis_extracted'], 1)}%",
            },
            "header_files_processed": list(apis_by_header.keys()),
            "apis_by_header": dict(apis_by_header),  # APIs grouped by header
            "apis": apis_data,  # Flat list for comparison
        }
    
    def _get_header_for_api(self, api: APIElement) -> str:
        """Get the header file name for an API."""
        url = getattr(api, "url", "")
        header = extract_header_name_from_url(url)
        return header or "unknown.h"
    
    def _save_results(self, results: Dict[str, Any]) -> None:
        """Save results with distinct filenames."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save timestamped version
        timestamped_path = OUTPUT_DIR / f"header_first_apis_{timestamp}.json"
        with open(timestamped_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        logger.info(f"✓ Saved: {timestamped_path}")
        
        # Save as 'final' for easy comparison
        final_path = OUTPUT_DIR / "header_first_final.json"
        with open(final_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        logger.info(f"✓ Saved: {final_path}")
        
        # Print summary
        logger.info("=" * 60)
        logger.info("CRAWL COMPLETE - SUMMARY")
        logger.info("=" * 60)
        logger.info(f"  Pages fetched:        {results['statistics']['pages_fetched']}")
        logger.info(f"  Header files:         {results['statistics']['header_files_processed']}")
        logger.info(f"  Total APIs:           {results['statistics']['total_apis_extracted']}")
        logger.info(f"  APIs with params:     {results['statistics']['apis_with_params']}")
        logger.info(f"  APIs without params:  {results['statistics']['apis_without_params']}")
        logger.info(f"  Completion rate:      {results['statistics']['completion_rate']}")
        logger.info("=" * 60)
        logger.info("OUTPUT FILES (compare with existing):")
        logger.info(f"  {timestamped_path}")
        logger.info(f"  {final_path}")
        logger.info("=" * 60)


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

async def main(max_pages: int = 100):
    """Main entry point."""
    # Load config
    config = {}
    config_path = Path(__file__).parent.parent / "config.yaml"
    if config_path.exists():
        with open(config_path) as f:
            config = yaml.safe_load(f) or {}
    
    crawler = HeaderFirstCrawler(config)
    results = await crawler.crawl(max_pages=max_pages)
    
    return results


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Header-First Crawler - Extract APIs by processing each header file once"
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=100,
        help="Maximum number of header file pages to process (default: 100)"
    )
    
    args = parser.parse_args()
    
    asyncio.run(main(max_pages=args.max_pages))
