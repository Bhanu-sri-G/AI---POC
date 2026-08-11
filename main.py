"""
Main orchestrator for ITK API documentation extraction
"""
import os
import sys
import yaml
import argparse
import logging
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any
from dotenv import load_dotenv

from src.web_scraper import WebScraper
from src.api_parser import APIParser
from src.graph_builder import GraphBuilder
from src.json_formatter import JSONFormatter

# Import Playwright scraper for authenticated sessions
try:
    from src.playwright_scraper import PlaywrightScraper
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    PlaywrightScraper = None


# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('itk_scraper.log')
    ]
)
logger = logging.getLogger(__name__)


class ITKDocumentationScraper:
    """Main orchestrator for scraping ITK API documentation"""
    
    def __init__(self, config_path: str = "config.yaml"):
        """
        Initialize the scraper
        
        Args:
            config_path: Path to configuration file
        """
        self.config = self._load_config(config_path)
        
        # Use PlaywrightScraper if cookies are configured, otherwise use WebScraper
        cookies_file = self.config.get('scraper', {}).get('cookies_file')
        if cookies_file and PLAYWRIGHT_AVAILABLE:
            logger.info("Using PlaywrightScraper for authenticated session")
            self.scraper = PlaywrightScraper(self.config)
            self.use_async = True
        else:
            logger.info("Using WebScraper (Crawl4AI)")
            self.scraper = WebScraper(self.config)
            self.use_async = False
        
        self.parser = APIParser(self.config)
        self.graph_builder = GraphBuilder(self.config)
        self.formatter = JSONFormatter(self.config)
        self.output_dir = Path(self.config.get('output', {}).get('output_dir', 'output'))
        self.output_dir.mkdir(exist_ok=True, parents=True)
        
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from YAML file"""
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            logger.info(f"Loaded configuration from {config_path}")
            return config
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            # Return default configuration
            return {
                'scraper': {},
                'parser': {},
                'graph': {},
                'output': {'output_dir': 'output'}
            }
    
    def process_url(self, url: str, use_selenium: bool = False) -> Dict[str, Any]:
        """
        Process a single documentation URL
        
        Args:
            url: URL of the documentation page
            use_selenium: Whether to use Selenium for dynamic content
            
        Returns:
            Dictionary with extraction results
        """
        logger.info(f"Processing URL: {url}")
        
        try:
            # Step 1: Fetch the page
            logger.info("Step 1: Fetching page content...")
            if self.use_async:
                # Use async fetch for Playwright
                html_content = asyncio.run(self.scraper.fetch_page(url))
            else:
                # Use sync fetch for Crawl4AI
                html_content = self.scraper.fetch_page(url, use_selenium=use_selenium)
            
            if not html_content:
                logger.error(f"Failed to fetch content from {url}")
                return {'error': 'Failed to fetch page content'}
            
            # Step 2: Parse HTML
            logger.info("Step 2: Parsing HTML...")
            soup = self.scraper.parse_html(html_content)
            
            # Step 3: Extract metadata and links
            logger.info("Step 3: Extracting metadata and links...")
            metadata = self.scraper.extract_metadata(soup)
            links = self.scraper.extract_links(soup, url)
            
            # Step 4: Parse API elements
            logger.info("Step 4: Extracting API elements...")
            api_elements = self.parser.parse_page(soup, url)
            
            if not api_elements:
                logger.warning(f"No API elements found on {url}")
                return {
                    'url': url,
                    'metadata': metadata,
                    'api_elements': [],
                    'warning': 'No API elements found'
                }
            
            # Step 5: Build knowledge graph
            logger.info("Step 5: Building knowledge graph...")
            knowledge_graph = self.graph_builder.build_graph(api_elements, links)
            
            # Step 6: Format outputs
            logger.info("Step 6: Formatting outputs...")
            vector_db_docs = self.formatter.format_for_vector_db(api_elements, knowledge_graph)
            graph_db_data = self.formatter.format_for_graph_db(knowledge_graph)
            
            # Create combined output
            result = self.formatter.format_combined_output(
                url=url,
                title=metadata.get('title', 'Unknown'),
                api_elements=api_elements,
                knowledge_graph=knowledge_graph
            )
            
            logger.info(f"Successfully processed {url}")
            logger.info(f"Found {len(api_elements)} API elements and {len(knowledge_graph.edges)} relationships")
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing {url}: {e}", exc_info=True)
            return {'error': str(e), 'url': url}
    
    def save_results(self, results: Dict[str, Any], output_name: str = "output"):
        """
        Save results to files
        
        Args:
            results: Results dictionary
            output_name: Base name for output files
        """
        try:
            # Save combined output
            combined_path = self.output_dir / f"{output_name}_combined.json"
            self.formatter.save_to_file(results, str(combined_path))
            
            # Save vector DB documents separately
            if 'vector_db_documents' in results:
                vector_path = self.output_dir / f"{output_name}_vector_db.json"
                self.formatter.save_to_file(results['vector_db_documents'], str(vector_path))
            
            # Save graph DB data separately
            if 'graph_db_data' in results:
                graph_path = self.output_dir / f"{output_name}_graph_db.json"
                self.formatter.save_to_file(results['graph_db_data'], str(graph_path))
            
            logger.info(f"Results saved to {self.output_dir}")
            
        except Exception as e:
            logger.error(f"Error saving results: {e}")
            raise
    
    def process_multiple_urls(self, urls: list, use_selenium: bool = False) -> list:
        """
        Process multiple URLs
        
        Args:
            urls: List of URLs to process
            use_selenium: Whether to use Selenium
            
        Returns:
            List of results
        """
        results = []
        for i, url in enumerate(urls, 1):
            logger.info(f"Processing URL {i}/{len(urls)}")
            result = self.process_url(url, use_selenium)
            results.append(result)
            
            # Save individual result
            output_name = f"url_{i}"
            self.save_results(result, output_name)
        
        return results
    
    def close(self):
        """Cleanup resources"""
        if hasattr(self.scraper, 'close'):
            self.scraper.close()


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Extract ITK API documentation using Crawl4AI and create knowledge graphs for RAG',
        epilog='First-time setup: Run "playwright install" to install browser binaries'
    )
    parser.add_argument(
        'url',
        nargs='?',
        help='URL of the ITK documentation page to scrape'
    )
    parser.add_argument(
        '-f', '--file',
        help='File containing list of URLs (one per line)'
    )
    parser.add_argument(
        '-c', '--config',
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    parser.add_argument(
        '-o', '--output',
        default='output',
        help='Output name for result files (default: output)'
    )
    parser.add_argument(
        '-s', '--selenium',
        action='store_true',
        help='Enable JavaScript rendering for dynamic content (uses Crawl4AI with longer wait times)'
    )
    parser.add_argument(
        '--version',
        action='version',
        version='ITK Documentation Scraper 1.0.0'
    )
    
    args = parser.parse_args()
    
    # Load environment variables
    load_dotenv()
    
    # Validate inputs
    if not args.url and not args.file:
        parser.error("Either URL or --file must be provided")
    
    # Initialize scraper
    scraper = ITKDocumentationScraper(args.config)
    
    try:
        if args.file:
            # Process multiple URLs from file
            with open(args.file, 'r') as f:
                urls = [line.strip() for line in f if line.strip()]
            logger.info(f"Processing {len(urls)} URLs from {args.file}")
            scraper.process_multiple_urls(urls, use_selenium=args.selenium)
        else:
            # Process single URL
            result = scraper.process_url(args.url, use_selenium=args.selenium)
            scraper.save_results(result, args.output)
            
            # Print summary
            if 'error' not in result:
                print("\n" + "="*50)
                print("EXTRACTION SUMMARY")
                print("="*50)
                print(f"URL: {args.url}")
                print(f"API Elements Found: {result.get('statistics', {}).get('num_apis', 0)}")
                print(f"Relationships: {result.get('statistics', {}).get('num_relationships', 0)}")
                print(f"Vector DB Documents: {result.get('statistics', {}).get('num_vector_documents', 0)}")
                print(f"Output saved to: {scraper.output_dir}")
                print("="*50)
            else:
                print(f"\nError: {result['error']}")
                sys.exit(1)
    
    finally:
        scraper.close()


if __name__ == "__main__":
    main()
