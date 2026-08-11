# Header-First Crawler - Approach Comparison Guide

## What Changed and Why

### New File Created: `header_first_crawler.py`

This is a **new crawler** that implements the header-file-first approach you requested.

---

## Approach Comparison

### OLD Approach (superseded — no longer in codebase)

The old recursive crawler started from the globals API index and followed each API link to its header file individually. This meant the same header file was visited N times for N APIs.

```
┌─────────────────┐
│   globals.html  │  ← Start here (API alphabetical index)
│   (API Index)   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐
│ API_A → aom.h   │────▶│   aom_8h.html   │  ← Visit #1
└─────────────────┘     └─────────────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐
│ API_B → aom.h   │────▶│   aom_8h.html   │  ← Visit #2 (DUPLICATE!)
└─────────────────┘     └─────────────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐
│ API_C → aom.h   │────▶│   aom_8h.html   │  ← Visit #3 (DUPLICATE!)
└─────────────────┘     └─────────────────┘
```

**Problem**: Same header file visited N times for N APIs.

---

### NEW Approach (`header_first_crawler.py`)

```
┌─────────────────┐
│   files.html    │  ← Start here (Header file index)
│ (Header Index)  │
└────────┬────────┘
         │
         ├─────────────────────────────────────┐
         │                                     │
         ▼                                     ▼
┌─────────────────┐                   ┌─────────────────┐
│   aom_8h.html   │  ← Visit ONCE     │   pom_8h.html   │  ← Visit ONCE
└────────┬────────┘                   └────────┬────────┘
         │                                     │
         ▼                                     ▼
┌─────────────────┐                   ┌─────────────────┐
│ Extract ALL     │                   │ Extract ALL     │
│ APIs in aom.h:  │                   │ APIs in pom.h:  │
│ - AOM_api_1     │                   │ - POM_api_1     │
│ - AOM_api_2     │                   │ - POM_api_2     │
│ - AOM_api_3     │                   │ - ...           │
│ - ...           │                   └─────────────────┘
└─────────────────┘
```

**Solution**: Each header file visited exactly ONCE, all APIs extracted in one pass.

---

## How to Run

### Run the header-first crawler:

```bash
# Default: process up to 100 header files (run from ITK root)
python crawlers/header_first_crawler.py

# Process more header files
python crawlers/header_first_crawler.py --max-pages 200
```

### Output files:

| File | Description |
|------|-------------|
| `output/tccore_aom_vector_db.json` | Vector DB format (run specialized crawlers first) |
| `output/tccore_aom_graph_db.json` | Graph DB format (run specialized crawlers first) |

---

## How to Compare Outputs

### 1. Compare API counts:

```python
import json

# Load crawl results
with open("output/tccore_aom_vector_db.json") as f:
    new_data = json.load(f)

print(f"APIs extracted: {len(new_data.get('apis', []))}")
```

### 2. Compare completeness (APIs with parameters):

The new output includes statistics:
```json
{
  "statistics": {
    "total_apis_extracted": 1234,
    "apis_with_params": 800,
    "apis_without_params": 434,
    "completion_rate": "65%"
  }
}
```

### 3. Compare by header file:

The new output groups APIs by header file:
```json
{
  "apis_by_header": {
    "aom.h": [/* all AOM APIs */],
    "pom.h": [/* all POM APIs */],
    ...
  }
}
```

---

## Key Code Changes Explained

### 1. Starting Point Changed

| Old | New |
|-----|-----|
| `globals.html` (API index) | `files.html` (Header file index) |

### 2. Discovery Logic

**Old approach**:
```python
# Follows links from API names to their header files
# Each API link leads to the same header file multiple times
```

**New** (`header_first_crawler.py`):
```python
async def discover_header_files(self):
    """Discover ALL header files from files.html index."""
    # Visit files.html ONCE
    # Extract all *_8h.html links
    # Return list of unique header file URLs
```

### 3. Processing Logic

**Old approach**:
```python
# For each API detected:
#   1. Follow link to header file
#   2. Extract just that API's data
#   3. Repeat (same file visited again for next API)
```

**New**:
```python
async def process_header_file(self, header_url):
    """Visit header file ONCE, extract ALL APIs."""
    # Visit header file page
    # parser.parse_page() extracts ALL memitem divs
    # Each memitem = one API function
    # All APIs from this header extracted in ONE visit
```

### 4. Output Structure

**New output includes**:
- `apis_by_header`: APIs grouped by their header file
- `header_files_processed`: List of all header files
- Better statistics for comparison

---

## File Structure After Running

```
output/
├── tccore_aom_apis.json
├── tccore_aom_vector_db.json
├── tccore_aom_graph_db.json
├── tccore_aom_prop_apis.json
├── tccore_aom_prop_vector_db.json
└── tccore_aom_prop_graph_db.json
```

---

## Expected Benefits

| Metric | Old Approach | New Approach |
|--------|-------------|--------------|
| Page visits for 50 APIs in aom.h | 50 | 1 |
| Network requests | High | Low |
| Processing time | Longer | Shorter |
| Data completeness | May miss some | Comprehensive |
