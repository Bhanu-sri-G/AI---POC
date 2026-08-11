# Specialized Header Crawlers

## Overview

The specialized crawlers (`crawl_aom_tccore.py` and `crawl_aom_prop.py`) are purpose-built scripts for extracting APIs from individual Teamcenter header files. These were originally developed for **testing and validation** of the scraping pipeline, and serve as templates for targeting specific headers when full-site crawling is unnecessary.

### When to Use Specialized Crawlers

| Scenario | Recommended Approach |
|----------|---------------------|
| Need all ITK APIs | Use `header_first_crawler.py` |
| Need APIs from one specific header | Use specialized crawler |
| Testing parser changes | Use specialized crawler |
| Quick validation of scraping flow | Use specialized crawler |
| Incremental updates to specific modules | Use specialized crawler |

---

## Available Specialized Crawlers

| File | Target Header | Module | Description |
|------|---------------|--------|-------------|
| `crawl_aom_tccore.py` | `aom.h` | TCCORE | Application Object Model core APIs |
| `crawl_aom_prop.py` | `aom_prop.h` | TCCORE | AOM Property manipulation APIs |

---

## Architecture & Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    SPECIALIZED CRAWLER FLOW                             │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  1. TARGET HEADER PAGE                                                  │
│     ┌──────────────────────────────────────────────────────────────┐   │
│     │  Fetch: aom_8h.html / aom__prop_8h.html                      │   │
│     │  • Lists all APIs defined in the header                       │   │
│     │  • Contains links to detailed group pages                     │   │
│     └──────────────────────────────────────────────────────────────┘   │
│                              │                                          │
│                              ▼                                          │
│  2. DISCOVER DETAIL LINKS                                               │
│     ┌──────────────────────────────────────────────────────────────┐   │
│     │  discover_detail_links(soup) → Set[URLs]                      │   │
│     │  • Finds all group_*.html links (Doxygen group pages)         │   │
│     │  • These contain full API documentation                       │   │
│     └──────────────────────────────────────────────────────────────┘   │
│                              │                                          │
│                              ▼                                          │
│  3. FETCH & PARSE DETAIL PAGES                                          │
│     ┌──────────────────────────────────────────────────────────────┐   │
│     │  For each group page:                                         │   │
│     │  • parse_detail_page(soup) extracts memitem divs              │   │
│     │  • _parse_single_memitem() extracts:                          │   │
│     │    - Function prototype/signature                             │   │
│     │    - Description                                              │   │
│     │    - Parameters (name, direction, description)                │   │
│     │    - Return type & description                                │   │
│     │    - Notes, constraints, deprecation info                     │   │
│     └──────────────────────────────────────────────────────────────┘   │
│                              │                                          │
│                              ▼                                          │
│  4. OUTPUT GENERATION                                                   │
│     ┌──────────────────────────────────────────────────────────────┐   │
│     │  Three output files:                                          │   │
│     │  • *_apis.json       — Raw API data with full details         │   │
│     │  • *_vector_db.json  — Formatted for vector database          │   │
│     │  • *_graph_db.json   — Nodes & edges for knowledge graph      │   │
│     └──────────────────────────────────────────────────────────────┘   │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Usage

### Crawl aom.h APIs

```bash
# Run from the ITK root folder
python crawlers/crawl_aom_tccore.py
```

**Output files:**
- `output/tccore_aom_apis.json` — Raw extracted APIs
- `output/tccore_aom_vector_db.json` — Vector DB format
- `output/tccore_aom_graph_db.json` — Graph DB format

### Crawl aom_prop.h APIs

```bash
# Run from the ITK root folder
python crawlers/crawl_aom_prop.py
```

**Output files:**
- `output/tccore_aom_prop_apis.json` — Raw extracted APIs
- `output/tccore_aom_prop_vector_db.json` — Vector DB format
- `output/tccore_aom_prop_graph_db.json` — Graph DB format

---

## Key Components

### 1. Configuration Constants

```python
# Target URL (Doxygen-generated header page)
BASE_URL = "https://docs.sw.siemens.com/.../ITKFunction/"
TARGET_HEADER_URL = BASE_URL + "aom_8h.html"  # or aom__prop_8h.html
HEADER_NAME = "aom.h"
MODULE_NAME = "tccore"
```

### 2. Detail Link Discovery

```python
def discover_detail_links(soup: BeautifulSoup) -> Set[str]:
    """Find all group page URLs from the header page."""
    group_urls = set()
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.startswith("group_") and ".html" in href:
            page_url = href.split("#")[0]  # Strip anchor
            group_urls.add(page_url)
    return group_urls
```

### 3. API Extraction (memitem parsing)

```python
def _parse_single_memitem(mi: Tag, page_url: str) -> Optional[Dict]:
    """Parse a Doxygen memitem div into structured API data."""
    # Extract prototype from memname table
    proto_table = mi.find("table", class_="memname")
    prototype = proto_table.get_text(" ", strip=True)
    
    # Extract memdoc section (description, params, returns)
    memdoc = mi.find("div", class_="memdoc")
    
    return {
        "id": _generate_id(func_name),
        "name": func_name,
        "type": _classify_type(prototype),
        "module": MODULE_NAME,
        "header_file": HEADER_NAME,
        "prototype": prototype,
        "description": description,
        "parameters": params,
        "return_type": return_type,
        "return_description": return_desc,
        "constraints": constraints,
        "notes": notes,
        ...
    }
```

### 4. Output Builders

```python
def build_vector_db(apis: List[Dict]) -> Dict:
    """Convert APIs to vector database format."""
    # Creates searchable text content with metadata

def build_graph_db(apis: List[Dict]) -> Dict:
    """Build knowledge graph with nodes and edges."""
    # Creates API nodes, module nodes, parameter edges
```

---

## Creating New Specialized Crawlers

To target a different header file, copy an existing crawler and modify:

### Step 1: Copy Template
```bash
cp crawlers/crawl_aom_tccore.py crawlers/crawl_myheader.py
```

### Step 2: Update Configuration
```python
# Change these constants:
TARGET_HEADER_URL = BASE_URL + "myheader_8h.html"  # Note: Doxygen uses _8h.html suffix
HEADER_NAME = "myheader.h"
MODULE_NAME = "mymodule"
```

### Step 3: Adjust API Prefix (if needed)
```python
# If your header has a specific API prefix pattern:
API_PREFIX_PATTERN = re.compile(r'^(MYPREFIX_)', re.IGNORECASE)
```

### Step 4: Run
```bash
python crawlers/crawl_myheader.py
```

---

## Comparison with Full Crawlers

| Feature | Specialized Crawler | header_first_crawler.py |
|---------|---------------------|-------------------------|
| **Scope** | Single header file | All headers in index |
| **Speed** | ~10-30 seconds | ~5-30 minutes |
| **Use case** | Targeted extraction | Complete documentation |
| **Output** | 3 files per header | Consolidated outputs |
| **Testing** | Ideal for validation | Production crawling |

---

## Sample Output

### API Entry (tccore_aom_apis.json)

```json
{
  "id": "a1b2c3d4e5f6g7h8",
  "name": "AOM_save",
  "type": "function",
  "module": "TCCORE",
  "header_file": "aom.h",
  "url": "https://docs.../group___a_o_m.html",
  "prototype": "int AOM_save ( tag_t object )",
  "description": "Saves the specified object to the database.",
  "parameters": [
    {
      "name": "object",
      "direction": "I",
      "type": "tag_t",
      "description": "Tag of the object to save"
    }
  ],
  "return_type": "int",
  "return_description": "ITK_ok on success, error code on failure",
  "constraints": ["Object must be loaded"],
  "notes": [],
  "deprecated": false
}
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| No APIs extracted | Check if `cookies.json` is valid and not expired |
| Missing detail pages | Verify `discover_detail_links()` finds group URLs |
| Incomplete parameters | Check if Doxygen format changed; update parsing |
| Wrong module name | Update `MODULE_NAME` constant |

---

## Related Documentation

- [HEADER_FIRST_GUIDE.md](HEADER_FIRST_GUIDE.md) — Full header-first crawling strategy
- [AUTHENTICATION.md](AUTHENTICATION.md) — Cookie authentication setup
- [ITK_COMPLETE_DOCUMENTATION.md](ITK_COMPLETE_DOCUMENTATION.md) — Complete system documentation
