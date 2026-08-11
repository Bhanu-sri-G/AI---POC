 
"""
Single-Header Crawler: aom_prop.h (tccore) — WITH FULL API DETAILS

PURPOSE:
  1. Fetches aom__prop_8h.html to discover all APIs defined in aom_prop.h
  2. Identifies the group pages (detail pages) linked from aom__prop_8h.html
  3. Fetches each group page and extracts FULL API details:
     - Function signature / prototype
     - Description
     - Parameters (name, direction I/O/OF/IF, description)
     - Return type and return description
     - Notes / restrictions / constraints
  4. Saves enriched outputs separately

OUTPUT FILES (saved in output/ directory):
  - output/tccore_aom_prop_apis.json          — Raw extracted APIs with full details
  - output/tccore_aom_prop_vector_db.json     — Vector DB format
  - output/tccore_aom_prop_graph_db.json      — Graph DB format

Run:
    python crawl_aom_prop.py
"""
import asyncio
import hashlib
import json
import logging
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional, Set
from urllib.parse import urljoin

# Add project root to sys.path so src/ modules are importable when run from crawlers/
sys.path.insert(0, str(Path(__file__).parent.parent))

import yaml
from bs4 import BeautifulSoup, Tag

from src.playwright_scraper import PlaywrightScraper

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

# aom_prop.h is listed under tccore/ in the file index
# The Doxygen URL uses double underscore: aom__prop_8h.html
TARGET_HEADER_URL = BASE_URL + "aom__prop_8h.html"
HEADER_NAME = "aom_prop.h"
MODULE_NAME = "tccore"

OUTPUT_DIR = Path(__file__).parent.parent / "output"

# API prefix pattern for this header (AOM_PROP_ functions)
API_PREFIX_PATTERN = re.compile(r'^(AOM_PROP_|AOM_prop_)', re.IGNORECASE)


# =============================================================================
# DETAIL PAGE PARSER
# =============================================================================

def _generate_id(name: str) -> str:
    """Generate a deterministic ID from API name."""
    return hashlib.md5(name.encode()).hexdigest()[:16]


def discover_detail_links(soup: BeautifulSoup) -> Set[str]:
    """
    Discover all group page URLs linked from the header file page.
    These are the detail pages containing full API documentation.
    """
    group_urls = set()
    for a in soup.find_all("a", href=True):
        href = a["href"]
        # Group pages contain the full docs (e.g. group___a_o_m.html#anchor)
        if href.startswith("group_") and ".html" in href:
            # Strip the anchor to get the page URL
            page_url = href.split("#")[0]
            group_urls.add(page_url)
    return group_urls


def parse_detail_page(soup: BeautifulSoup, page_url: str) -> List[Dict[str, Any]]:
    """
    Parse a Doxygen group page and extract full API details from each memitem.

    Each memitem div contains:
      - memproto: function signature/prototype
      - memdoc: description, parameters table, return info, notes
    """
    apis = []
    memitems = soup.find_all("div", class_="memitem")

    for mi in memitems:
        api = _parse_single_memitem(mi, page_url)
        if api:
            apis.append(api)

    return apis


def _parse_single_memitem(mi: Tag, page_url: str) -> Optional[Dict[str, Any]]:
    """Parse a single memitem div into a structured API dict."""
    # Extract function prototype/signature
    proto_table = mi.find("table", class_="memname")
    if not proto_table:
        return None

    prototype = proto_table.get_text(" ", strip=True)
    # Extract function name from prototype
    func_name = _extract_function_name(prototype)
    if not func_name:
        return None

    # Get the memdoc section
    memdoc = mi.find("div", class_="memdoc")
    if not memdoc:
        return {
            "id": _generate_id(func_name),
            "name": func_name,
            "type": _classify_type(prototype),
            "module": MODULE_NAME.upper(),
            "header_file": HEADER_NAME,
            "url": page_url,
            "prototype": prototype,
            "description": "",
            "parameters": [],
            "return_type": _extract_return_type(prototype),
            "return_description": None,
            "constraints": [],
            "notes": [],
            "code_snippet": prototype,
            "related_links": [],
            "tags": [],
            "metadata": {},
            "deprecated": False,
        }

    # Extract description (top-level <p> tags before params)
    description_parts = []
    for p in memdoc.find_all("p", recursive=False):
        text = p.get_text(strip=True)
        if text and "Definition at line" not in text:
            description_parts.append(text)
    description = " ".join(description_parts)

    # Extract parameters from params table
    parameters = _extract_parameters(memdoc)

    # Extract return description
    return_desc = _extract_return_description(memdoc)

    # Extract notes/restrictions/constraints
    notes = _extract_notes(memdoc)

    # Check deprecated
    deprecated = "deprecated" in description.lower() or any(
        "deprecated" in n.lower() for n in notes
    )

    return {
        "id": _generate_id(func_name),
        "name": func_name,
        "type": _classify_type(prototype),
        "module": MODULE_NAME.upper(),
        "header_file": HEADER_NAME,
        "url": page_url,
        "prototype": prototype,
        "description": description,
        "parameters": parameters,
        "return_type": _extract_return_type(prototype),
        "return_description": return_desc,
        "constraints": notes,
        "notes": notes,
        "code_snippet": prototype,
        "related_links": [],
        "tags": [],
        "metadata": {},
        "deprecated": deprecated,
    }


def _extract_function_name(prototype: str) -> Optional[str]:
    """Extract the function/macro name from a Doxygen prototype string."""
    # Pattern for AOM_PROP_ or AOM_ functions
    # ... TCCORE_API int AOM_PROP_ask_... ( tag_t ... )
    # Or: #define AOM_PROP_...
    
    # Try AOM_PROP_ function pattern first (more specific)
    match = re.search(r'\b(AOM_PROP_\w+)\s*\(', prototype, re.IGNORECASE)
    if match:
        return match.group(1)
    
    # Try AOM_ function pattern
    match = re.search(r'\b(AOM_\w+)\s*\(', prototype)
    if match:
        return match.group(1)
    
    # Try #define pattern for AOM_PROP_
    match = re.search(r'#define\s+(AOM_PROP_\w+)', prototype, re.IGNORECASE)
    if match:
        return match.group(1)
    
    # Try #define pattern for AOM_
    match = re.search(r'#define\s+(AOM_\w+)', prototype)
    if match:
        return match.group(1)
    
    # Try typedef / enum / struct
    match = re.search(r'\b(AOM_PROP_\w+|AOM_\w+)', prototype)
    if match:
        return match.group(1)
    return None


def _classify_type(prototype: str) -> str:
    """Classify the API element type from its prototype."""
    if "#define" in prototype:
        return "macro"
    if "enum" in prototype.lower():
        return "enum"
    if "struct" in prototype.lower() or "typedef struct" in prototype.lower():
        return "struct"
    if "typedef" in prototype.lower():
        return "typedef"
    return "function"


def _extract_return_type(prototype: str) -> Optional[str]:
    """Extract return type from prototype."""
    # Pattern: TCCORE_API <return_type> <func_name>(
    match = re.search(r'TCCORE_API\s+(\w+)\s+(AOM_PROP_|AOM_)', prototype)
    if match:
        return match.group(1)
    # Simple pattern: <type> AOM_PROP_ or AOM_
    match = re.search(r'\b(int|void|logical|char\s*\*|tag_t)\s+(AOM_PROP_|AOM_)', prototype)
    if match:
        return match.group(1)
    return None


def _extract_parameters(memdoc: Tag) -> List[Dict[str, Any]]:
    """Extract parameters from the params table in memdoc."""
    params = []
    params_table = memdoc.find("table", class_="params")
    if not params_table:
        return params

    for row in params_table.find_all("tr"):
        cells = row.find_all("td")
        if len(cells) >= 2:
            # Cells can be: [name, description] or [direction, name, description]
            if len(cells) == 3:
                direction_cell = cells[0].get_text(strip=True)
                name_cell = cells[1].get_text(strip=True)
                desc_cell = cells[2].get_text(strip=True)
            else:
                name_cell = cells[0].get_text(strip=True)
                desc_cell = cells[1].get_text(strip=True)
                direction_cell = ""

            # Parse direction from description if not in separate cell
            # Format often: "(I) description" or "(OF) description"
            direction = direction_cell
            if not direction:
                dir_match = re.match(r'\(([IO]F?)\)\s*(.*)', desc_cell, re.DOTALL)
                if dir_match:
                    direction = dir_match.group(1)
                    desc_cell = dir_match.group(2).strip()

            # Parse type hint from name (e.g., "n_objects" suggests int)
            param_type = _infer_param_type(name_cell, desc_cell)

            params.append({
                "name": name_cell,
                "type": param_type,
                "direction": direction if direction else None,
                "description": desc_cell,
            })

    return params


def _infer_param_type(name: str, description: str) -> Optional[str]:
    """Infer parameter type from naming conventions."""
    # Common ITK patterns
    if name.startswith("n_") or "number of" in description.lower():
        return "int"
    if name.endswith("_tag") or name.endswith("_tags"):
        return "tag_t"
    if "tag_t" in description:
        return "tag_t"
    if "prop" in name.lower() or "property" in description.lower():
        return "char*"
    return None


def _extract_return_description(memdoc: Tag) -> Optional[str]:
    """Extract return value description from dl/dt/dd elements."""
    for dl in memdoc.find_all("dl"):
        dt = dl.find("dt")
        dd = dl.find("dd")
        if dt and dd:
            label = dt.get_text(strip=True).lower()
            if "return" in label:
                return dd.get_text(strip=True)
    return None


def _extract_notes(memdoc: Tag) -> List[str]:
    """Extract notes, restrictions, and constraints."""
    notes = []

    # Look for Note: sections in dl/dt/dd
    for dl in memdoc.find_all("dl"):
        dt = dl.find("dt")
        dd = dl.find("dd")
        if dt and dd:
            label = dt.get_text(strip=True).lower()
            if "note" in label or "restriction" in label or "warning" in label:
                notes.append(dd.get_text(strip=True))

    # Look for list items that might be constraints
    for note_div in memdoc.find_all("dl", class_="section note"):
        dd = note_div.find("dd")
        if dd:
            notes.append(dd.get_text(strip=True))

    return notes


# =============================================================================
# OUTPUT BUILDERS
# =============================================================================

def build_vector_db(apis_data: List[Dict]) -> Dict[str, Any]:
    """Build vector DB format with full API details in content."""
    vector_docs = []
    for api in apis_data:
        content_parts = [f"API: {api['name']}"]
        if api.get("type"):
            content_parts.append(f"Type: {api['type']}")
        content_parts.append(f"Module: {MODULE_NAME}")
        content_parts.append(f"Header: {HEADER_NAME}")
        if api.get("prototype"):
            content_parts.append(f"Signature: {api['prototype']}")
        if api.get("description"):
            content_parts.append(f"Description: {api['description']}")
        if api.get("parameters"):
            param_lines = []
            for p in api["parameters"]:
                direction = f"({p['direction']})" if p.get("direction") else ""
                param_lines.append(
                    f"  {p['name']} {direction}: {p.get('description', '')}"
                )
            content_parts.append("Parameters:\n" + "\n".join(param_lines))
        if api.get("return_type"):
            content_parts.append(f"Return Type: {api['return_type']}")
        if api.get("return_description"):
            content_parts.append(f"Returns: {api['return_description']}")
        if api.get("constraints"):
            content_parts.append(
                "Constraints/Notes: " + "; ".join(api["constraints"])
            )

        vector_docs.append({
            "id": api.get("id", ""),
            "content": "\n".join(content_parts),
            "metadata": {
                "name": api.get("name"),
                "type": api.get("type"),
                "module": MODULE_NAME,
                "header_file": HEADER_NAME,
                "url": api.get("url"),
                "has_parameters": bool(api.get("parameters")),
                "return_type": api.get("return_type"),
            },
        })

    return {
        "format": "vector_db",
        "source_header": f"{MODULE_NAME}/{HEADER_NAME}",
        "total_documents": len(vector_docs),
        "documents": vector_docs,
    }


def build_graph_db(apis_data: List[Dict]) -> Dict[str, Any]:
    """Build graph DB format from API data."""
    nodes = []
    edges = []

    # Module node
    module_id = f"module_{MODULE_NAME.upper()}"
    nodes.append({
        "id": module_id,
        "label": MODULE_NAME.upper(),
        "type": "Module",
        "properties": {"header_file": HEADER_NAME},
    })

    # Header file node
    header_id = f"header_{HEADER_NAME.replace('.', '_')}"
    nodes.append({
        "id": header_id,
        "label": HEADER_NAME,
        "type": "HeaderFile",
        "properties": {"module": MODULE_NAME},
    })

    # Edge: Header belongs to module
    edges.append({
        "source": header_id,
        "target": module_id,
        "type": "BELONGS_TO_MODULE",
        "properties": {},
    })

    for api in apis_data:
        api_id = api.get("id")

        # API node
        nodes.append({
            "id": api_id,
            "label": api.get("name"),
            "type": "API",
            "properties": {
                "api_type": api.get("type"),
                "module": MODULE_NAME,
                "header_file": HEADER_NAME,
                "prototype": api.get("prototype", ""),
                "description": (api.get("description", "") or "")[:300],
                "return_type": api.get("return_type"),
                "return_description": api.get("return_description"),
                "url": api.get("url"),
            },
        })

        # Edge: API belongs to header
        edges.append({
            "source": api_id,
            "target": header_id,
            "type": "DEFINED_IN",
            "properties": {},
        })

        # Edge: API belongs to module
        edges.append({
            "source": api_id,
            "target": module_id,
            "type": "BELONGS_TO_MODULE",
            "properties": {},
        })

        # Parameter nodes and edges
        for param in api.get("parameters", []):
            param_id = f"{api_id}_param_{param['name']}"
            nodes.append({
                "id": param_id,
                "label": param["name"],
                "type": "Parameter",
                "properties": {
                    "direction": param.get("direction"),
                    "param_type": param.get("type"),
                    "description": param.get("description", ""),
                },
            })
            edges.append({
                "source": param_id,
                "target": api_id,
                "type": "PARAMETER_OF",
                "properties": {"direction": param.get("direction")},
            })

    return {
        "format": "graph_db",
        "source_header": f"{MODULE_NAME}/{HEADER_NAME}",
        "total_nodes": len(nodes),
        "total_edges": len(edges),
        "nodes": nodes,
        "edges": edges,
    }


# =============================================================================
# MAIN CRAWL
# =============================================================================

async def crawl_aom_prop() -> None:
    """
    Crawl tccore/aom_prop.h with full API details.

    Strategy:
      1. Fetch aom__prop_8h.html to discover linked group pages
      2. Fetch each group page (detail page)
      3. Parse full API details (params, returns, description, notes)
      4. Filter to only APIs belonging to aom_prop.h
      5. Save enriched outputs
    """
    # Load config
    config: Dict = {}
    config_path = Path(__file__).parent.parent / "config.yaml"
    if config_path.exists():
        with open(config_path) as f:
            config = yaml.safe_load(f) or {}

    scraper = PlaywrightScraper(config)

    logger.info("=" * 60)
    logger.info("DEEP CRAWL: tccore/aom_prop.h (with full API details)")
    logger.info(f"  Header page: {TARGET_HEADER_URL}")
    logger.info("=" * 60)

    await scraper.initialize()

    try:
        # STEP 1: Fetch header page and discover detail links
        logger.info("STEP 1: Fetching header page to discover detail links...")
        html = await scraper.fetch_page(TARGET_HEADER_URL)
        if not html:
            logger.error(f"Failed to fetch {TARGET_HEADER_URL}")
            logger.error("Check that the URL is accessible and cookies are valid.")
            return

        soup = BeautifulSoup(html, "lxml")

        # Collect API names defined in this header (from the header page)
        # For aom_prop.h, we look for AOM_PROP_ and potentially AOM_ functions
        aom_prop_api_names = set()
        for a in soup.find_all("a", href=True):
            text = a.get_text(strip=True)
            # Prioritize AOM_PROP_ prefixed APIs, but also include AOM_ APIs
            # that are specifically listed on this header page
            if text.startswith("AOM_PROP_") or text.startswith("AOM_"):
                aom_prop_api_names.add(text)
        
        logger.info(f"  Found {len(aom_prop_api_names)} API names in header page")
        
        # Log breakdown by prefix
        prop_apis = [n for n in aom_prop_api_names if n.startswith("AOM_PROP_")]
        other_apis = [n for n in aom_prop_api_names if n.startswith("AOM_") and not n.startswith("AOM_PROP_")]
        logger.info(f"    AOM_PROP_ APIs: {len(prop_apis)}")
        logger.info(f"    Other AOM_ APIs: {len(other_apis)}")

        # Discover group page URLs
        group_pages = discover_detail_links(soup)
        logger.info(f"  Found {len(group_pages)} group pages with details")
        for gp in sorted(group_pages):
            logger.info(f"    → {gp}")

        # STEP 2: Fetch each group page and extract full details
        logger.info("STEP 2: Fetching detail pages for full API documentation...")
        all_apis: List[Dict[str, Any]] = []

        for group_page in sorted(group_pages):
            full_url = urljoin(TARGET_HEADER_URL, group_page)
            logger.info(f"  Fetching: {group_page}")

            detail_html = await scraper.fetch_page(full_url)
            if not detail_html:
                logger.warning(f"    Failed to fetch {group_page}")
                continue

            detail_soup = BeautifulSoup(detail_html, "lxml")
            page_apis = parse_detail_page(detail_soup, full_url)
            logger.info(f"    Extracted {len(page_apis)} API entries")

            all_apis.extend(page_apis)
            await asyncio.sleep(0.5)

        # STEP 3: Filter to only APIs that belong to aom_prop.h
        logger.info("STEP 3: Filtering to aom_prop.h APIs only...")
        # Keep APIs whose name appears in the header page links
        aom_prop_apis = []
        seen_names = set()
        for api in all_apis:
            name = api["name"]
            if name in aom_prop_api_names and name not in seen_names:
                seen_names.add(name)
                aom_prop_apis.append(api)

        logger.info(f"  Matched {len(aom_prop_apis)} APIs belonging to aom_prop.h")
        logger.info(
            f"  (Filtered from {len(all_apis)} total entries across all group pages)"
        )

        if not aom_prop_apis:
            logger.warning("No APIs matched! Saving all extracted APIs instead.")
            aom_prop_apis = all_apis

        # Statistics
        with_params = sum(1 for a in aom_prop_apis if a["parameters"])
        with_returns = sum(1 for a in aom_prop_apis if a["return_description"])

        # Build results
        results = {
            "source": f"{MODULE_NAME}/{HEADER_NAME}",
            "url": TARGET_HEADER_URL,
            "detail_pages_crawled": sorted(group_pages),
            "timestamp": datetime.now().isoformat(),
            "statistics": {
                "total_apis": len(aom_prop_apis),
                "with_parameters": with_params,
                "without_parameters": len(aom_prop_apis) - with_params,
                "with_return_description": with_returns,
                "completion_rate": f"{with_params * 100 // max(len(aom_prop_apis), 1)}%",
            },
            "apis": aom_prop_apis,
        }

        # Save outputs
        OUTPUT_DIR.mkdir(exist_ok=True, parents=True)

        # 1. Raw APIs
        raw_path = OUTPUT_DIR / "tccore_aom_prop_apis.json"
        with open(raw_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        logger.info(f"✓ Saved raw APIs: {raw_path}")

        # 2. Vector DB format
        vector_data = build_vector_db(aom_prop_apis)
        vector_path = OUTPUT_DIR / "tccore_aom_prop_vector_db.json"
        with open(vector_path, "w", encoding="utf-8") as f:
            json.dump(vector_data, f, indent=2, ensure_ascii=False)
        logger.info(f"✓ Saved Vector DB: {vector_path}")

        # 3. Graph DB format
        graph_data = build_graph_db(aom_prop_apis)
        graph_path = OUTPUT_DIR / "tccore_aom_prop_graph_db.json"
        with open(graph_path, "w", encoding="utf-8") as f:
            json.dump(graph_data, f, indent=2, ensure_ascii=False)
        logger.info(f"✓ Saved Graph DB: {graph_path}")

        # Summary
        logger.info("=" * 60)
        logger.info("CRAWL COMPLETE — tccore/aom_prop.h (DEEP)")
        logger.info("=" * 60)
        logger.info(f"  Total APIs:           {len(aom_prop_apis)}")
        logger.info(f"  With parameters:      {with_params}")
        logger.info(f"  With return desc:     {with_returns}")
        logger.info(f"  Completion rate:      {results['statistics']['completion_rate']}")
        logger.info(f"  Detail pages crawled: {len(group_pages)}")
        logger.info("=" * 60)
        logger.info("OUTPUT FILES:")
        logger.info(f"  {raw_path}")
        logger.info(f"  {vector_path}")
        logger.info(f"  {graph_path}")
        logger.info("=" * 60)

    finally:
        await scraper.close()


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    asyncio.run(crawl_aom_prop())
