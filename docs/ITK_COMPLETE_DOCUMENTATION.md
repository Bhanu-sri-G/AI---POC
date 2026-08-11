# ITK API Documentation Scraper & Agentic AI System

## Complete Technical Documentation

A comprehensive Python-based system for extracting Siemens Teamcenter ITK API documentation, building knowledge graphs, and providing an intelligent AI assistant for ITK code generation.

---

## Table of Contents

1. [Overview](#overview)
2. [System Architecture](#system-architecture)
3. [Project Structure](#project-structure)
4. [Phase A: Data Acquisition Pipeline](#phase-a-data-acquisition-pipeline)
5. [Phase B: Database Layer](#phase-b-database-layer)
6. [Phase C: Agentic AI Layer](#phase-c-agentic-ai-layer)
7. [Data Models](#data-models)
8. [Configuration](#configuration)
9. [Installation & Setup](#installation--setup)
10. [Usage Guide](#usage-guide)
11. [Quick Query Testing](#quick-query-testing-test_querypy)
12. [Flow Diagrams](#flow-diagrams)
13. [Troubleshooting](#troubleshooting)
14. [Documentation Reference](#documentation-reference)

---

## Overview

### What is this System?

This system is a **two-part application** designed to:

1. **Scrape and Extract**: Automatically crawl Siemens Teamcenter ITK documentation websites, extract API information (functions, parameters, return types, descriptions), and build structured knowledge graphs.

2. **Intelligent Code Generation**: Provide an AI-powered assistant that understands natural language queries about ITK development and generates production-ready C/C++ code.

### Key Features

| Feature | Description |
|---------|-------------|
| 🌐 **Web Scraping** | Automated crawling with authentication support (cookies) |
| 📄 **Header-First Strategy** | Efficient crawling that visits each header file once |
| 🔍 **API Extraction** | Intelligent parsing of Doxygen-generated documentation |
| 🕸️ **Knowledge Graphs** | Automatic relationship mapping between APIs |
| 🗄️ **ChromaDB Storage** | Structured storage with keyword-based retrieval |
| 🤖 **Multi-Agent AI** | 5 specialized agents for query processing |
| ⚡ **Code Generation** | Production-quality C/C++ with few-shot prompting |
| 🔌 **Multi-LLM Support** | Groq, OpenAI, Azure OpenAI, Anthropic |

### High-Level Flow Summary

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              SYSTEM OVERVIEW                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  DATA PIPELINE (Phase A):                                                   │
│  URLs → Web Scraper → HTML Parser → API Extractor → Graph Builder → JSON   │
│                                                                             │
│  DATABASE (Phase B):                                                        │
│  JSON Files → Data Ingester → ChromaDB (3 Collections)                     │
│                                                                             │
│  AGENTIC AI (Phase C):                                                      │
│  User Query → Intent → API Finder → Context → Code Generator → C/C++ Code  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## System Architecture

### Three-Phase Architecture

The system is organized into three main phases that work together:

```
┌────────────────────────────────────────────────────────────────────────────┐
│                        PHASE A: DATA ACQUISITION                           │
│                                                                            │
│  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌─────────────┐ │
│  │    Input     │   │   Scraping   │   │   Parsing    │   │   Output    │ │
│  │              │   │              │   │              │   │             │ │
│  │ • URLs       │──▶│ • Playwright │──▶│ • BeautifulSp│──▶│ • JSON      │ │
│  │ • Config     │   │ • Crawl4AI   │   │ • Doxygen    │   │ • Vector DB │ │
│  │ • Cookies    │   │ • Auth       │   │ • API Parser │   │ • Graph DB  │ │
│  └──────────────┘   └──────────────┘   └──────────────┘   └─────────────┘ │
└────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                        PHASE B: DATABASE LAYER                             │
│                                                                            │
│  ┌──────────────┐   ┌──────────────────────────────────────────────────┐  │
│  │  Ingestion   │   │                   ChromaDB                        │  │
│  │              │   │  ┌────────────┐ ┌────────────┐ ┌────────────┐    │  │
│  │ • Load JSON  │──▶│  │  itk_apis  │ │api_keywords│ │code_pattern│    │  │
│  │ • Parse APIs │   │  │ (metadata) │ │ (inverted  │ │ (few-shot  │    │  │
│  │ • Index      │   │  │            │ │   index)   │ │  examples) │    │  │
│  └──────────────┘   │  └────────────┘ └────────────┘ └────────────┘    │  │
│                     └──────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                        PHASE C: AGENTIC AI LAYER                           │
│                                                                            │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                          ORCHESTRATOR                                │  │
│  │                                                                      │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐            │  │
│  │  │  Intent  │  │   API    │  │ Context  │  │   Code   │            │  │
│  │  │  Agent   │─▶│  Finder  │─▶│ Builder  │─▶│Generator │            │  │
│  │  │          │  │  Agent   │  │  Agent   │  │  Agent   │            │  │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘            │  │
│  │       │              │             │             │                  │  │
│  │       ▼              ▼             ▼             ▼                  │  │
│  │  ┌──────────────────────────────────────────────────────────────┐  │  │
│  │  │                    LLM Interface                              │  │  │
│  │  │         (Groq / OpenAI / Azure / Anthropic)                   │  │  │
│  │  └──────────────────────────────────────────────────────────────┘  │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────────┘
```

### Component Summary

| Phase | Component | Purpose |
|-------|-----------|---------|
| **A** | main.py | Main scraping orchestrator |
| **A** | src/playwright_scraper.py | Authenticated web scraping |
| **A** | crawlers/header_first_crawler.py | Efficient bulk crawling |
| **A** | crawlers/crawl_aom_*.py | Specialized single-header crawlers |
| **A** | src/api_parser.py | API extraction from HTML |
| **A** | src/graph_builder.py | Knowledge graph construction |
| **B** | itk_agent/database.py | ChromaDB operations |
| **B** | itk_agent/ingestion.py | Data ingestion pipeline |
| **C** | itk_agent/agents/orchestrator.py | Agent coordination |
| **C** | itk_agent/agents/intent_agent.py | Query classification |
| **C** | itk_agent/agents/api_finder_agent.py | API retrieval |
| **C** | itk_agent/agents/context_builder_agent.py | Context assembly |
| **C** | itk_agent/agents/code_generator_agent.py | C/C++ generation |

---

## Project Structure

```
ITK/
│
├── 📄 Root (entry points & config)
│   ├── main.py                     # Main scraping orchestrator
│   ├── config.yaml                 # Central configuration
│   ├── cookies.json                # Authentication cookies
│   ├── requirements.txt            # Python dependencies
│   ├── .env.example                # Environment variable template
│   ├── setup.bat / setup.ps1       # Automated setup scripts
│   └── README.md                   # Project overview & quick start
│
├── 📁 src/                         # Core library modules
│   ├── __init__.py
│   ├── playwright_scraper.py       # Browser automation (cookie auth)
│   ├── web_scraper.py              # Crawl4AI web scraper
│   ├── api_parser.py               # API extraction from HTML
│   ├── graph_builder.py            # Knowledge graph construction
│   ├── json_formatter.py           # Output formatting
│   ├── models.py                   # Shared data models
│   └── utils.py                    # Utility functions
│
├── 📁 crawlers/                    # Crawler scripts
│   ├── header_first_crawler.py     # Main production crawler ⭐
│   ├── crawl_aom_tccore.py         # Specialized: aom.h APIs
│   └── crawl_aom_prop.py           # Specialized: aom_prop.h APIs
│
├── 📁 tools/                       # Utility & maintenance scripts
│   ├── post_process.py             # Deduplicate crawl output
│   ├── format_for_db.py            # Convert APIs to DB formats
│   ├── refresh_cookies.py          # Re-authenticate & save cookies
│   └── test_query.py               # Quick agent query test
│
├── 📁 itk_agent/                   # Agentic AI subsystem
│   ├── __init__.py
│   ├── main.py                     # Agent CLI entry point
│   ├── config.py                   # Agent configuration
│   ├── database.py                 # ChromaDB operations
│   ├── ingestion.py                # Data ingestion pipeline
│   ├── models.py                   # Agent data models
│   ├── few_shot_examples.py        # Few-shot prompting manager
│   ├── requirements.txt            # Agent-specific dependencies
│   │
│   └── 📁 agents/
│       ├── __init__.py
│       ├── base_agent.py           # Base class + LLM interface
│       ├── orchestrator.py         # Agent coordinator
│       ├── intent_agent.py         # Query intent classification
│       ├── api_finder_agent.py     # API search & retrieval
│       ├── context_builder_agent.py # Context assembly
│       └── code_generator_agent.py  # C/C++ code generation 
│
├── 📁 output/                      # Generated crawl outputs
│   ├── tccore_aom_apis.json        # aom.h raw API data
│   ├── tccore_aom_vector_db.json   # aom.h vector DB format
│   ├── tccore_aom_graph_db.json    # aom.h graph DB format
│   ├── tccore_aom_prop_apis.json   # aom_prop.h raw API data
│   ├── tccore_aom_prop_vector_db.json # aom_prop.h vector DB format
│   └── tccore_aom_prop_graph_db.json  # aom_prop.h graph DB format
│
├── 📁 chroma_db/                   # Vector database (single source of truth)
│   ├── chroma.sqlite3              # Main SQLite database
│   └── [UUID folders]/             # ChromaDB collection data
│
├── 📁 examples/                    # Sample C/C++ reference code
│   └── 📁 Sample ITK Codes/
│
└── 📁 docs/                        # All project documentation
    ├── ITK_COMPLETE_DOCUMENTATION.md  # ← You are here
    ├── QUICKSTART.md               # Fast setup & first run
    ├── INSTALLATION.md             # Detailed installation steps
    ├── AUTHENTICATION.md           # Cookie & auth setup
    ├── HEADER_FIRST_GUIDE.md       # Header-first crawler guide
    ├── SPECIALIZED_CRAWLERS.md     # aom.h / aom_prop.h crawlers
    └── VENV_GUIDE.md               # Virtual environment reference
```

---

## Phase A: Data Acquisition Pipeline

### Overview

The data acquisition pipeline scrapes ITK documentation websites and extracts structured API information.

### Step-by-Step Process

#### Step A1: Configuration & Initialization

```python
# main.py - ITKDocumentationScraper.__init__()

self.config = self._load_config("config.yaml")

# Key configuration sections:
# - scraper: cookies, timeout, retries, user_agent
# - parser: api_patterns to detect
# - crawler: max_depth, max_pages
# - output: output directory, formats
```

#### Step A2: Scraper Selection

The system automatically selects the appropriate scraper:

```python
if cookies_file and PLAYWRIGHT_AVAILABLE:
    self.scraper = PlaywrightScraper(self.config)  # Authenticated
    self.use_async = True
else:
    self.scraper = WebScraper(self.config)          # Public
    self.use_async = False
```

| Scraper | Use Case | Features |
|---------|----------|----------|
| `PlaywrightScraper` | Authenticated sites | Cookie support, JS rendering |
| `WebScraper` | Public sites | Crawl4AI, automatic browser |
| `HeaderFirstCrawler` | Bulk crawling | Most efficient approach |

#### Step A3: Web Scraping Strategies

**Strategy 1: Single URL (main.py)**
```bash
python main.py "https://docs.../aom_8h.html"
```
- Processes one page
- Good for testing

**Strategy 2: Header-First Crawler** ⭐ Recommended
```bash
python crawlers/header_first_crawler.py --max-pages 200
```
- Starts from `files.html` (header index)
- Visits each header file exactly **once**
- Extracts all APIs from each header in one pass
- Much faster and more efficient

**Strategy 3: Specialized Single-Header Crawlers**
```bash
python crawlers/crawl_aom_tccore.py    # Crawl aom.h only
python crawlers/crawl_aom_prop.py      # Crawl aom_prop.h only
```
- Targets a **single header file** for focused extraction
- Ideal for testing, validation, or incremental updates
- Much faster (~10-30 sec) than full crawls
- See [SPECIALIZED_CRAWLERS.md](SPECIALIZED_CRAWLERS.md) for details

#### Step A4: HTML Parsing

The `APIParser` uses multiple parsing strategies:

```python
def parse_page(self, soup: BeautifulSoup, url: str) -> List[APIElement]:
    api_elements = []
    
    # Strategy 1: Doxygen memitem divs (most common)
    api_elements.extend(self._parse_doxygen_function_detail(soup, url))
    
    # Strategy 2: Doxygen list format
    api_elements.extend(self._parse_doxygen_list(soup, url))
    
    # Strategy 3: Function tables
    api_elements.extend(self._parse_function_tables(soup, url))
    
    # Strategy 4: Code blocks
    api_elements.extend(self._parse_code_blocks(soup, url))
    
    # Strategy 5: Definition lists
    api_elements.extend(self._parse_definition_lists(soup, url))
    
    # Remove duplicates
    return self._deduplicate_apis(api_elements)
```

**Extracted API Information:**

| Field | Description | Example |
|-------|-------------|---------|
| `name` | API function name | `AOM_save` |
| `type` | API type | `function` |
| `module` | Parent module | `TCCORE` |
| `header_file` | Source header | `tccore/aom.h` |
| `prototype` | Full signature | `int AOM_save(tag_t obj)` |
| `description` | Documentation | "Saves the object..." |
| `parameters` | Parameter list | `[{name, type, direction, desc}]` |
| `return_type` | Return type | `int` |
| `url` | Documentation URL | `https://...` |

#### Step A5: Knowledge Graph Construction

The `GraphBuilder` creates relationships:

```python
def build_graph(self, api_elements, links) -> KnowledgeGraph:
    relationships = []
    
    # Build different relationship types
    relationships.extend(self._build_module_relationships(api_elements))
    relationships.extend(self._build_parameter_relationships(api_elements))
    relationships.extend(self._build_return_type_relationships(api_elements))
    relationships.extend(self._build_call_relationships(api_elements))
    relationships.extend(self._build_reference_relationships(api_elements, links))
    relationships.extend(self._build_similarity_relationships(api_elements))
    
    return KnowledgeGraph(nodes=api_elements, edges=relationships)
```

**Relationship Types:**

| Type | Description | Example |
|------|-------------|---------|
| `BELONGS_TO_MODULE` | API → Module | AOM_save → TCCORE |
| `PARAMETER_OF` | Parameter → Function | obj_tag → AOM_save |
| `RETURNS` | Function → Return Type | AOM_save → int |
| `CALLS` | Function calls another | save_with_ext → save |
| `REFERENCES` | Documentation link | AOM_save → AOM_refresh |
| `RELATED_TO` | Similar pattern | AOM_save → AOM_delete |

#### Step A6: Output Generation

Three output formats are generated:

**1. Combined JSON** (`*_combined.json`)
```json
{
  "url": "https://docs.../aom_8h.html",
  "title": "aom.h File Reference",
  "extraction_timestamp": "2026-06-05T10:30:00",
  "statistics": {
    "num_apis": 50,
    "num_relationships": 120
  },
  "api_elements": [...],
  "knowledge_graph": {...}
}
```

**2. Vector DB Format** (`*_vector_db.json`)
```json
{
  "documents": [
    {
      "id": "aom_save_001",
      "content": "API: AOM_save\nType: function\nModule: TCCORE\nDescription: Saves...",
      "metadata": {"name": "AOM_save", "module": "TCCORE", "header_file": "tccore/aom.h"}
    }
  ]
}
```

**3. Graph DB Format** (`*_graph_db.json`)
```json
{
  "nodes": [
    {"id": "aom_save_001", "label": "AOM_save", "type": "API", "properties": {...}}
  ],
  "edges": [
    {"source": "aom_save_001", "target": "module_tccore", "type": "BELONGS_TO_MODULE"}
  ]
}
```

---

## Phase B: Database Layer

### ChromaDB Architecture

ChromaDB provides **structured storage with keyword-based retrieval** (no embeddings required).

```
┌────────────────────────────────────────────────────────────┐
│                        ChromaDB                            │
├────────────────────────────────────────────────────────────┤
│                                                            │
│  Collection: itk_apis                                      │
│  ├── Purpose: Primary API storage with full metadata       │
│  ├── Fields: name, type, module, header_file, prototype    │
│  │           description, parameters_json, return_type     │
│  └── Count: ~500+ APIs                                     │
│                                                            │
│  Collection: api_keywords                                  │
│  ├── Purpose: Inverted keyword index for fast lookup       │
│  └── Structure: keyword → [api_id_1, api_id_2, ...]       │
│                                                            │
│  Collection: code_patterns                                 │
│  ├── Purpose: Few-shot code examples                       │
│  └── Categories: action_handler, bom_operation, etc.       │
│                                                            │
└────────────────────────────────────────────────────────────┘
```

### Ingestion Process

```python
# itk_agent/ingestion.py

class DataIngester:
    def ingest_file(self, file_path: str) -> int:
        """
        1. Load JSON file
        2. Parse into ITKApi objects
        3. Extract keywords for each API
        4. Store in ChromaDB collections
        """
        
    def _extract_keywords(self, api: ITKApi) -> List[str]:
        """Extract searchable keywords from API"""
        # From name: AOM_bulk_save → ["aom", "bulk", "save"]
        # From description: key verbs and nouns
        # From parameters/return: type names
```

### Database Operations

```python
# itk_agent/database.py

class ITKDatabase:
    # Add APIs
    def add_api(self, api: ITKApi) -> None
    def add_apis_bulk(self, apis: List[ITKApi]) -> int
    
    # Search
    def search_by_keywords(self, keywords, limit, type_filter, module_filter)
    def get_api_by_name(self, name: str) -> Optional[ITKApi]
    def get_related_apis(self, api: ITKApi) -> List[ITKApi]
    
    # Persistence
    def persist(self) -> None  # Save to disk
```

### Ingestion Commands

```bash
# Ingest from directory (all JSON files)
python itk_agent/main.py ingest --path output/
```
```

---

## Phase C: Agentic AI Layer

### Agent Architecture Overview

The system uses **5 specialized agents** coordinated by an orchestrator:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              ORCHESTRATOR                                    │
│                                                                              │
│   User Query: "How do I save multiple objects in a single transaction?"     │
│                                      │                                       │
│                                      ▼                                       │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │ Step 1: INTENT AGENT                                                   │  │
│  │ Input:  User query                                                     │  │
│  │ Output: StructuredIntent { intent_type, operations, keywords, ... }   │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                      │                                       │
│                                      ▼                                       │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │ Step 2: API FINDER AGENT                                               │  │
│  │ Input:  StructuredIntent                                               │  │
│  │ Output: List[ScoredAPI] - ranked by relevance                         │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                      │                                       │
│                                      ▼                                       │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │ Step 3: CONTEXT BUILDER AGENT                                          │  │
│  │ Input:  ScoredAPIs                                                     │  │
│  │ Output: ContextPackage { apis, headers, call_sequence, cleanup }      │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                      │                                       │
│                                      ▼                                       │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │ Step 4: CODE GENERATOR AGENT                                           │  │
│  │ Input:  ContextPackage                                                 │  │
│  │ Output: GeneratedCode { code, apis_used, headers, warnings }          │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                      │                                       │
│                                      ▼                                       │
│                          FINAL RESPONSE TO USER                              │
│                  (Explanation + C/C++ Code + API References)                 │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Agent 1: Intent Agent

**Purpose**: Classify user query and extract structured information.

**Two-Stage Processing:**

```python
def process(self, user_query: str) -> StructuredIntent:
    # Stage 1: Rule-based extraction (fast, no LLM)
    rule_based = self._rule_based_extraction(user_query)
    
    # Stage 2: LLM classification (for complex queries)
    if self._needs_llm_classification(rule_based, user_query):
        llm_intent = self._llm_classification(user_query)
        return self._merge_intents(rule_based, llm_intent)
    
    return rule_based
```

**Rule-Based Patterns:**

| Category | Detected Patterns |
|----------|-------------------|
| Operations | save, delete, load, create, modify, lock, unlock, refresh, freeze, bulk |
| Object Types | item, dataset, folder, BOM, revision, object, user, property, form |
| API Names | AOM_*, ITEM_*, BOM_*, EPM_*, PS_*, FL_* patterns |
| Constraints | bulk, with_extensions, partial_errors |

**Intent Types:**

| Type | When Used | Example |
|------|-----------|---------|
| `API_LOOKUP` | Finding specific API | "What does AOM_save do?" |
| `TASK_COMPLETION` | Need code for a task | "How do I save an item?" |
| `EXPLANATION` | Understanding concepts | "Explain save vs refresh" |
| `COMPARISON` | Comparing approaches | "AOM_save vs bulk_save" |

### Agent 2: API Finder Agent

**Purpose**: Retrieve relevant APIs from ChromaDB.

**Multi-Stage Retrieval:**

```python
def process(self, intent: StructuredIntent) -> List[ScoredAPI]:
    results = []
    
    # Stage 1: Direct name lookup (if specific API mentioned)
    if intent.api_names:
        results.extend(self._find_by_names(intent.api_names))
    
    # Stage 2: Keyword search
    if intent.keywords:
        results.extend(self._find_by_keywords(intent))
    
    # Stage 3: Operation-based search
    if intent.operations:
        results.extend(self._find_by_operations(intent))
    
    # Merge, score, and rank
    merged = self._merge_results(results)
    scored = self._apply_intent_scoring(merged, intent)
    
    return scored[:self.config.retrieval.max_results]
```

**Scoring Factors:**

| Factor | Weight | Description |
|--------|--------|-------------|
| Keyword Match | 0.6 | How many keywords match |
| Name Match | 0.3 | Partial name similarity |
| Description Match | 0.1 | Description relevance |
| Bulk Bonus | +0.2 | If "bulk" in query, prefer bulk APIs |
| Extensions Bonus | +0.1 | If customization implied |

### Agent 3: Context Builder Agent

**Purpose**: Build execution context with dependencies.

**Known Dependencies (Cross-Header Awareness):**

```python
_dependencies = {
    # Modify operations need lock first (from aom.h)
    "AOM_save": ["AOM_refresh"],
    "AOM_set_ownership": ["AOM_refresh", "AOM_save"],
    
    # Property modification needs lock + save (aom_prop.h → aom.h)
    "AOM_set_value_string": ["AOM_refresh", "AOM_save"],
    "AOM_set_value_int": ["AOM_refresh", "AOM_save"],
    
    # Read operations - no dependencies
    "AOM_ask_value_string": [],
    
    # Bulk operations are self-contained
    "AOM_bulk_save_instances": [],
}
```

**Header Mapping:**

```python
_header_map = {
    "AOM": "tccore/aom.h",
    "AOM_PROP": "tccore/aom_prop.h",
    "ITEM": "tccore/item.h",
    "BOM": "bom/bom.h",
    "EPM": "epm/epm.h",
    "PS": "ps/ps.h",
}
```

**Output: ContextPackage**

```python
ContextPackage(
    primary_apis=[AOM_bulk_save_instances],
    supporting_apis=[],  # bulk ops are self-contained
    headers=["tccore/aom.h", "tc/tc.h", "tc/emh.h"],
    call_sequence=["AOM_bulk_save_instances"],
    prerequisites=["Objects must be loaded in memory"],
    cleanup_required=["MEM_free for allocated tag arrays"],
    constraints=["Handle partial failures if any object fails"]
)
```

### Agent 4: Code Generator Agent

**Purpose**: Generate production-quality C/C++ code.

**Critical Rules (Enforced):**
1. Generate **ONLY** C/C++ code - never Python/Java/pseudocode
2. Use **ONLY** APIs from context - never hallucinate new APIs
3. **ALWAYS** include error handling (`CHECK_FAIL` or `if (ifail != ITK_ok)`)
4. **ALWAYS** include memory cleanup (`MEM_free`)
5. Follow patterns from real ITK code examples

**Few-Shot Example Categories:**

| Category | Description | Keywords |
|----------|-------------|----------|
| `ACTION_HANDLER` | EPM Action Handlers | _AH_, action_handler |
| `RULE_HANDLER` | EPM Rule Handlers | _RH_, rule_handler |
| `BOM_OPERATION` | BOM/PS operations | BOM_, PS_, bom_line |
| `PROPERTY_OPERATION` | Property get/set | AOM_ask_value, AOM_set_value |
| `ITEM_OPERATION` | Item operations | ITEM_, item_rev |
| `QUERY_OPERATION` | Query/Search | QRY_, query, search |

**Code Generation Flow:**

```
1. Match user intent to example categories
2. Load relevant examples from Sample ITK Codes/
3. Build prompt with:
   - System context (ITK coding rules)
   - Relevant examples (few-shot)
   - Available APIs from context
   - User query
4. Call LLM (Groq/OpenAI)
5. Validate: is it C/C++? does it use only provided APIs?
6. Return GeneratedCode
```

### Example: Complete Processing Flow

**User Query:** "How do I save multiple objects in a single transaction?"

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ INTENT AGENT OUTPUT:                                                        │
│                                                                             │
│ StructuredIntent {                                                          │
│   intent_type: TASK_COMPLETION,                                             │
│   operations: ["save"],                                                     │
│   object_types: ["object"],                                                 │
│   keywords: ["save", "multiple", "objects", "transaction", "bulk"],        │
│   constraints: ["bulk operation", "single transaction"]                     │
│ }                                                                           │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ API FINDER OUTPUT:                                                          │
│                                                                             │
│ [                                                                           │
│   ScoredAPI(api=AOM_bulk_save_instances, score=0.95, reason="bulk+save"),  │
│   ScoredAPI(api=AOM_save_with_extensions, score=0.72),                     │
│   ScoredAPI(api=AOM_save, score=0.68)                                      │
│ ]                                                                           │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ CONTEXT BUILDER OUTPUT:                                                     │
│                                                                             │
│ ContextPackage {                                                            │
│   primary_apis: [AOM_bulk_save_instances],                                 │
│   supporting_apis: [],                                                      │
│   headers: ["tccore/aom.h"],                                               │
│   call_sequence: ["AOM_bulk_save_instances"],                              │
│   prerequisites: ["Objects must be loaded"],                               │
│   cleanup_required: ["MEM_free for tag arrays"]                            │
│ }                                                                           │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ CODE GENERATOR OUTPUT:                                                      │
│                                                                             │
│ GeneratedCode {                                                             │
│   code: ```c                                                                │
│   /**                                                                       │
│    * Bulk save multiple objects in a single transaction                     │
│    * @param count Number of objects to save                                 │
│    * @param objects Array of object tags                                    │
│    * @return ITK_ok on success, error code on failure                       │
│    */                                                                       │
│   int bulk_save_objects(int count, tag_t* objects)                          │
│   {                                                                         │
│       int ifail = ITK_ok;                                                   │
│       TC_write_syslog("Entering bulk_save_objects with %d objects\n",count);│
│                                                                             │
│       ifail = AOM_bulk_save_instances(count, objects, TRUE);                │
│       CHECK_FAIL(ifail, "AOM_bulk_save_instances failed");                  │
│                                                                             │
│       TC_write_syslog("Exiting bulk_save_objects\n");                       │
│       return ifail;                                                         │
│   }                                                                         │
│   ```,                                                                      │
│   apis_used: ["AOM_bulk_save_instances"],                                  │
│   headers: ["tccore/aom.h"],                                               │
│   warnings: []                                                              │
│ }                                                                           │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Data Models

### Scraping Layer Models (src/models.py)

```python
class APIElement(BaseModel):
    id: str                          # Unique identifier
    name: str                        # API name (e.g., "AOM_save")
    api_type: APIType                # function, method, class, etc.
    module: Optional[str]            # Parent module (TCCORE)
    description: Optional[str]       # What the API does
    parameters: List[Parameter]      # Parameter list
    return_type: Optional[str]       # Return type
    url: Optional[str]               # Documentation URL
    code_snippet: Optional[str]      # Usage example
    related_links: List[str]         # Related API links
    tags: List[str]                  # Searchable tags
    deprecated: bool                 # Deprecation flag

class Parameter(BaseModel):
    name: str                        # Parameter name
    type: Optional[str]              # Data type (tag_t, int, char*)
    direction: Optional[str]         # I (Input), O (Output), OF, IF
    description: Optional[str]       # What the parameter is for
    required: bool = True

class KnowledgeGraph(BaseModel):
    nodes: List[APIElement]          # API nodes
    edges: List[Relationship]        # Relationships between APIs
    metadata: Dict[str, Any]         # Graph statistics
```

### Agent Layer Models (itk_agent/models.py)

```python
class ITKApi:
    id: str
    name: str
    type: str                        # function, macro, struct
    module: str
    header_file: str
    prototype: str                   # Full function signature
    description: str
    parameters: List[APIParameter]
    return_type: Optional[str]
    constraints: List[str]
    notes: List[str]
    deprecated: bool

class StructuredIntent:
    intent_type: IntentType          # API_LOOKUP, TASK_COMPLETION, etc.
    operations: List[str]            # save, delete, load, etc.
    object_types: List[str]          # item, dataset, folder, etc.
    modules: List[str]               # TCCORE, ITEM, BOM, etc.
    keywords: List[str]              # Extracted keywords
    api_names: List[str]             # Specific API names mentioned
    constraints: List[str]
    confidence: float

class ContextPackage:
    primary_apis: List[ITKApi]       # Main APIs to use
    supporting_apis: List[ITKApi]    # Prerequisite/helper APIs
    headers: List[str]               # Required header files
    call_sequence: List[str]         # Order of API calls
    prerequisites: List[str]         # What must be done first
    cleanup_required: List[str]      # Memory/resource cleanup

class GeneratedCode:
    code: str                        # The C/C++ code
    apis_used: List[str]             # APIs used in code
    headers: List[str]               # Headers to include
    warnings: List[str]              # Any warnings
```

---

## Configuration

### Main Configuration (config.yaml)

```yaml
# Web Scraping Settings
scraper:
  cookies_file: "cookies.json"       # Authentication cookies
  user_agent: "Mozilla/5.0 ..."      # Browser identity
  timeout: 60                         # Request timeout (seconds)
  max_retries: 3                      # Retry attempts
  delay_between_requests: 1           # Rate limiting (seconds)

# API Parser Settings
parser:
  api_patterns:                       # Patterns to detect as APIs
    - "ITK_"
    - "AOM_"
    - "POM_"
    - "WSOM_"
    - "ITEM_"
    - "BOM_"
    - "EMH_"
    - "GRM_"
  target_elements:
    - "function"
    - "method"
    - "class"

# Crawler Settings
crawler:
  max_depth: 30                       # How deep to follow links
  max_pages: 1000                     # Maximum pages
  same_domain_only: true              # Stay on same domain
  delay_between_pages: 2              # Delay between pages

# Output Settings
output:
  vector_db_format: "json"
  graph_db_format: "json"
  output_dir: "output"
  chunk_size: 512
  chunk_overlap: 50
```

### Agent Configuration (itk_agent/config.py)

```python
@dataclass
class LLMConfig:
    provider: str = "groq"                    # groq, openai, azure, anthropic
    model_name: str = "llama-3.3-70b-versatile"
    temperature: float = 0.1                  # Low for consistent code
    max_tokens: int = 4096
    api_key: Optional[str] = None             # From environment
    groq_api_key: Optional[str] = None

@dataclass
class ChromaDBConfig:
    persist_directory: str = str(Path(__file__).parent.parent / "chroma_db")  # project root: chroma_db/
    collection_apis: str = "itk_apis"
    collection_keywords: str = "api_keywords"
    collection_patterns: str = "code_patterns"

@dataclass
class RetrievalConfig:
    max_results: int = 10
    keyword_weight: float = 0.6
    name_match_weight: float = 0.3
    description_match_weight: float = 0.1
    min_score_threshold: float = 0.1
```

### Environment Variables

```bash
# For Groq (recommended - free tier available)
export GROQ_API_KEY="gsk_your_key_here"

# For OpenAI
export OPENAI_API_KEY="sk-your_key_here"

# For Azure OpenAI
export AZURE_OPENAI_ENDPOINT="https://your-resource.openai.azure.com/"
export AZURE_OPENAI_DEPLOYMENT="your-deployment-name"
```

---

## Installation & Setup

### Prerequisites

- Python 3.8 or higher
- pip package manager
- Internet connection for crawling
- LLM API key (Groq recommended - free tier)

### Step-by-Step Installation

#### Step 1: Clone/Download Repository

```bash
cd your-workspace
git clone <repository-url>
cd ITK
```

#### Step 2: Create Virtual Environment

```bash
# Windows
python -m venv .venv
.\.venv\Scripts\activate

# Linux/Mac
python -m venv .venv
source .venv/bin/activate
```

#### Step 3: Install Dependencies

```bash
# Install main dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install

# Install agent dependencies
pip install -r itk_agent/requirements.txt
```

#### Step 4: Configure Authentication (Optional)

For authenticated documentation pages:

1. Log into the documentation site in your browser
2. Install browser extension "EditThisCookie" or similar
3. Export cookies as JSON
4. Save to `cookies.json` in project root

#### Step 5: Set Up LLM API Key

```bash
# For Groq (recommended - fast and free tier)
# Windows PowerShell
$env:GROQ_API_KEY="gsk_your_key_here"

# Windows CMD
set GROQ_API_KEY=gsk_your_key_here

# Linux/Mac
export GROQ_API_KEY="gsk_your_key_here"
```

Get a free Groq API key at: https://console.groq.com/

#### Step 6: Verify Installation

```bash
# Test scraping
python main.py --version

# Test agent
python itk_agent/main.py --help

# Run quick agent query test
python tools/test_query.py
```

---

## Usage Guide

### Scraping Commands

#### Single URL Processing

```bash
python main.py "https://docs.example.com/itk/aom_8h.html"
```

#### Batch URL Processing

```bash
# Pass a list of URLs via a text file (one URL per line)
python main.py -f my_urls.txt
```

#### Header-First Crawling (Recommended)

```bash
# Crawl all headers efficiently
python crawlers/header_first_crawler.py

# Limit pages
python crawlers/header_first_crawler.py --max-pages 200
```

#### Custom Output

```bash
python main.py "URL" -o custom_name -c my_config.yaml
```

### Database Commands

#### Ingest Data

```bash
# From directory (all JSON files in output/)
python itk_agent/main.py ingest --path output/
```

#### Verify Database

```bash
# Check database contents and collection sizes
python itk_agent/main.py search -k "AOM" -l 5

# Or view a specific API
python itk_agent/main.py info AOM_save
```

### Agent Commands

#### Interactive Chat

```bash
python itk_agent/main.py chat
```

**Example Session:**
```
ITK Agentic AI System - Interactive Chat
=========================================
Database loaded with 500 APIs.

You: How do I save multiple objects efficiently?

Processing...
Assistant: To save multiple objects efficiently, use **AOM_bulk_save_instances()**.
This saves all objects in a single database transaction, which is much faster
than calling AOM_save() on each object individually.

## Generated C/C++ Code

```c
/**
 * Bulk save multiple objects in a single transaction
 * @param count Number of objects to save
 * @param objects Array of object tags
 * @return ITK_ok on success, error code on failure
 */
int bulk_save_objects(int count, tag_t* objects)
{
    int ifail = ITK_ok;
    
    TC_write_syslog("Entering bulk_save_objects with %d objects\n", count);
    
    ifail = AOM_bulk_save_instances(count, objects, TRUE);
    CHECK_FAIL(ifail, "AOM_bulk_save_instances failed");
    
    TC_write_syslog("Exiting bulk_save_objects\n");
    return ifail;
}
```

### Warnings:
- Ensure all objects are loaded before calling bulk save

You: quit
Goodbye!
```

#### Direct API Search (No LLM Required)

```bash
# Search by keywords
python itk_agent/main.py search -k "save,object,bulk"

# Filter by module
python itk_agent/main.py search -k "save" -m TCCORE

# Filter by type
python itk_agent/main.py search -k "property" -t function

# Limit results
python itk_agent/main.py search -k "delete" -l 5
```

#### Get API Information (No LLM Required)

```bash
python itk_agent/main.py info AOM_save
```

**Output:**
```
============================================================
API: AOM_save
============================================================
Type: function
Module: TCCORE
Header: tccore/aom.h

Prototype:
  int AOM_save(tag_t object)

Description:
  Saves the specified object to the database. The object must
  have been locked for modification using AOM_refresh with
  lock_for_modify set to TRUE.

Parameters:
  - object (tag_t) [I]: Tag of the object to save

Returns: int
  ITK_ok on success, error code on failure
============================================================
```

---

### Quick Query Testing (`tools/test_query.py`)

`tools/test_query.py` is the fastest way to test the ITK agent without the interactive chat loop. Edit one variable, run one command, and get the full output immediately.

#### File Location

```
ITK/
└── tools/
    └── test_query.py   ← edit QUERY here
```

#### How It Works

```
QUERY string
    │
    ▼
Orchestrator.chat(QUERY)
    │
    ├── Intent Agent      → classifies the query type
    ├── API Finder Agent  → retrieves relevant ITK APIs from ChromaDB
    ├── Context Builder   → assembles API context
    └── Code Generator    → generates C/C++ code (for task queries)
    │
    ▼
print() → terminal output
```

#### The Script

```python
# Simple ITK Agent Query Test - Final Output Only
import warnings
warnings.filterwarnings('ignore')

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from itk_agent.agents import Orchestrator
from itk_agent.config import AgentConfig

# ============================================
# CHANGE YOUR QUERY HERE
# ============================================
# QUERY = "I want to find the owner of a business object, and i want the value of object_name property of owning user."
# QUERY = "I want to find the owner of a business object, also i want to gets its export information"
# QUERY = "I want to sort by the properties"
# QUERY = "I want to see the value of a property of a business object"
QUERY = "I want to find the name(property name is :object_name) of a owning user from a business object. assume the Input is the business object's tag, passed into the main function."
# ============================================

config = AgentConfig()
orchestrator = Orchestrator(config)
print(orchestrator.chat(QUERY))
```

#### Run It

```powershell
# From the ITK root folder (with .venv activated)
& ".venv\Scripts\python.exe" tools\test_query.py
```

Or pass a query directly without editing the file:

```powershell
& ".venv\Scripts\python.exe" tools\test_query.py "How do I lock an object for modification?"
```

#### Changing the Query

1. Open `test_query.py`
2. Edit line with `QUERY = "..."` — replace the string with your question
3. Re-run the command above

**Tips for good queries:**

| Query Type | Example | What you get |
|---|---|---|
| Task / code request | `"I want to find the owner of a business object"` | Explanation + generated C/C++ code |
| API lookup | `"What does AOM_save do?"` | API description + usage notes |
| Property access | `"Get the value of object_name from a business object"` | Code showing `AOM_ask_value_*` pattern |
| Sorting | `"I want to sort by the properties"` | Relevant sorting APIs + sample code |

#### Example Output

```
Query: I want to find the name of an owning user from a business object

[EXPLANATION]
Here's how to accomplish your task using ITK APIs:
  - AOM_ask_owning_user  → retrieves the owning user tag
  - AOM_ask_value_string → reads the object_name string property

[GENERATED CODE]
Function : get_owning_user_name
Headers  : tccore/aom.h, tc/emh.h
----------------------------------------
int get_owning_user_name(tag_t business_object, char** user_name)
{
    int ifail = ITK_ok;
    tag_t owning_user = NULLTAG;

    ITKCALL(AOM_ask_owning_user(business_object, &owning_user));
    ITKCALL(AOM_ask_value_string(owning_user, "object_name", user_name));

    return ifail;
}

[TOP APIs REFERENCED]
  1. AOM_ask_owning_user
  2. AOM_ask_value_string
  3. AOM_refresh
```

#### Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: itk_agent` | Run from the `ITK/` folder, not a subdirectory |
| `No APIs found` | Database may be empty — run `python itk_agent/main.py ingest --path output/` first |
| `GROQ_API_KEY` error | Key is embedded in `itk_agent/config.py`; check it hasn't expired |
| Slow response | Normal — Groq LLM call takes 5–20 seconds depending on query complexity |

---

## Flow Diagrams

### Complete System Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         COMPLETE SYSTEM FLOW                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    PHASE A: DATA ACQUISITION                         │   │
│  │                                                                      │   │
│  │  ┌───────────┐    ┌───────────┐    ┌───────────┐    ┌───────────┐  │   │
│  │  │   URLs    │───▶│  Scraper  │───▶│  Parser   │───▶│  Output   │  │   │
│  │  │           │    │           │    │           │    │           │  │   │
│  │  │ • Single  │    │ •Playwright│    │ • Doxygen │    │ • JSON    │  │   │
│  │  │ • Batch   │    │ • Crawl4AI│    │ • Tables  │    │ • Vector  │  │   │
│  │  │ • Crawl   │    │ • Cookies │    │ • Code    │    │ • Graph   │  │   │
│  │  └───────────┘    └───────────┘    └───────────┘    └─────┬─────┘  │   │
│  │                                                           │        │   │
│  └───────────────────────────────────────────────────────────│────────┘   │
│                                                              │            │
│                                                              ▼            │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    PHASE B: DATABASE LAYER                          │   │
│  │                                                                      │   │
│  │  ┌───────────┐    ┌─────────────────────────────────────────────┐  │   │
│  │  │ Ingester  │───▶│              ChromaDB                        │  │   │
│  │  │           │    │  ┌──────────┐ ┌──────────┐ ┌──────────┐     │  │   │
│  │  │ • Parse   │    │  │ itk_apis │ │ keywords │ │ patterns │     │  │   │
│  │  │ • Index   │    │  └──────────┘ └──────────┘ └──────────┘     │  │   │
│  │  └───────────┘    └─────────────────────┬───────────────────────┘  │   │
│  │                                         │                          │   │
│  └─────────────────────────────────────────│──────────────────────────┘   │
│                                            │                              │
│                                            ▼                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    PHASE C: AGENTIC AI LAYER                        │   │
│  │                                                                      │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐            │   │
│  │  │  Intent  │─▶│   API    │─▶│ Context  │─▶│   Code   │            │   │
│  │  │  Agent   │  │  Finder  │  │ Builder  │  │Generator │            │   │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘            │   │
│  │       │                                          │                  │   │
│  │       └─────────────────┬────────────────────────┘                  │   │
│  │                         ▼                                           │   │
│  │                 ┌──────────────┐                                    │   │
│  │                 │  LLM (Groq)  │                                    │   │
│  │                 └──────┬───────┘                                    │   │
│  │                        │                                            │   │
│  └────────────────────────│────────────────────────────────────────────┘   │
│                           │                                                │
│                           ▼                                                │
│                  ┌────────────────┐                                        │
│                  │  C/C++ Code +  │                                        │
│                  │  Explanation   │                                        │
│                  └────────────────┘                                        │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Agent Processing Pipeline

```
User Query: "How do I set a string property on an item?"
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           INTENT AGENT                                       │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │ Rule-Based Extraction:                                               │    │
│  │   • Operations: ["set"]                                             │    │
│  │   • Object Types: ["property", "item"]                              │    │
│  │   • Keywords: ["set", "string", "property", "item"]                 │    │
│  │                                                                      │    │
│  │ LLM Classification (if needed):                                      │    │
│  │   • Intent Type: TASK_COMPLETION                                     │    │
│  │   • Confidence: 0.92                                                │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                                                              │
│  Output: StructuredIntent                                                    │
└────────────────────────────────────┬────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         API FINDER AGENT                                     │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │ Stage 1: Keyword Search                                              │    │
│  │   • Query: ["set", "string", "property"]                            │    │
│  │   • Results: 15 candidate APIs                                       │    │
│  │                                                                      │    │
│  │ Stage 2: Scoring                                                     │    │
│  │   • AOM_set_value_string: 0.92 (exact match)                        │    │
│  │   • AOM_UIF_set_value: 0.78                                         │    │
│  │   • AOM_set_value_strings: 0.75 (plural variant)                    │    │
│  │                                                                      │    │
│  │ Stage 3: Ranking & Filtering                                         │    │
│  │   • Return top 5 APIs                                               │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                                                              │
│  Output: List[ScoredAPI]                                                     │
└────────────────────────────────────┬────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                       CONTEXT BUILDER AGENT                                  │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │ Dependency Resolution:                                               │    │
│  │   • AOM_set_value_string requires:                                  │    │
│  │     - AOM_refresh (lock before modify)                              │    │
│  │     - AOM_save (persist after modify)                               │    │
│  │                                                                      │    │
│  │ Header Mapping:                                                      │    │
│  │   • AOM_set_value_string → tccore/aom_prop.h                        │    │
│  │   • AOM_refresh, AOM_save → tccore/aom.h                            │    │
│  │                                                                      │    │
│  │ Call Sequence:                                                       │    │
│  │   1. AOM_refresh(object, TRUE)  // Lock                             │    │
│  │   2. AOM_set_value_string(...)  // Modify                           │    │
│  │   3. AOM_save(object)           // Persist                          │    │
│  │   4. AOM_refresh(object, FALSE) // Unlock                           │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                                                              │
│  Output: ContextPackage                                                      │
└────────────────────────────────────┬────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                       CODE GENERATOR AGENT                                   │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │ Few-Shot Example Selection:                                          │    │
│  │   • Category: PROPERTY_OPERATION                                     │    │
│  │   • Examples loaded: 3 relevant patterns                            │    │
│  │                                                                      │    │
│  │ Prompt Construction:                                                 │    │
│  │   • System: ITK coding rules + examples                             │    │
│  │   • Context: APIs, headers, sequence                                │    │
│  │   • Query: User's original question                                 │    │
│  │                                                                      │    │
│  │ LLM Generation (Groq llama-3.3-70b):                                │    │
│  │   • Generate C/C++ code                                             │    │
│  │   • Validate: uses only provided APIs                               │    │
│  │   • Validate: includes error handling                               │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                                                              │
│  Output: GeneratedCode                                                       │
└────────────────────────────────────┬────────────────────────────────────────┘
                                     │
                                     ▼
                          ┌──────────────────┐
                          │  Final Response  │
                          │  • Explanation   │
                          │  • C/C++ Code    │
                          │  • API Refs      │
                          └──────────────────┘
```

### Data Flow Diagram

```
                        ┌─────────────────┐
                        │   ITK Docs URL  │
                        └────────┬────────┘
                                 │
                    ┌────────────▼────────────┐
                    │      Web Scraper        │
                    │  (Playwright/Crawl4AI)  │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │       Raw HTML          │
                    └────────────┬────────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              │                  │                  │
    ┌─────────▼─────────┐ ┌──────▼──────┐ ┌────────▼────────┐
    │  Metadata Extract │ │ API Parser  │ │  Link Extractor │
    │  (title, desc)    │ │ (Doxygen)   │ │  (hyperlinks)   │
    └─────────┬─────────┘ └──────┬──────┘ └────────┬────────┘
              │                  │                  │
              └──────────────────┼──────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │    List[APIElement]     │
                    │    (parsed APIs)        │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │     Graph Builder       │
                    │  (relationships)        │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │    KnowledgeGraph       │
                    │  (nodes + edges)        │
                    └────────────┬────────────┘
                                 │
         ┌───────────────────────┼───────────────────────┐
         │                       │                       │
┌────────▼────────┐   ┌──────────▼──────────┐   ┌───────▼───────┐
│ Combined JSON   │   │  Vector DB JSON     │   │ Graph DB JSON │
│ (all data)      │   │  (for RAG)          │   │ (for Neo4j)   │
└────────┬────────┘   └──────────┬──────────┘   └───────┬───────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │     Data Ingester       │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │        ChromaDB         │
                    │  ┌───────┬───────┐      │
                    │  │ APIs  │ Keys  │      │
                    │  └───────┴───────┘      │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │     Agentic System      │
                    │  (Query Processing)     │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │    Generated C/C++      │
                    │    Code + Explanation   │
                    └─────────────────────────┘
```

---

## Troubleshooting

### Common Issues and Solutions

#### Issue 1: Playwright Browser Not Installed

**Symptom:**
```
playwright._impl._errors.Error: Executable doesn't exist
```

**Solution:**
```bash
playwright install
# Or specifically:
playwright install chromium
```

#### Issue 2: Cookie Authentication Failing

**Symptom:**
```
Error: 401 Unauthorized or 403 Forbidden
```

**Solutions:**
1. Re-export cookies from browser (they may have expired)
2. Verify cookie format in `cookies.json`:
```json
[
  {
    "name": "session_id",
    "value": "abc123...",
    "domain": ".example.com",
    "path": "/",
    "secure": true,
    "httpOnly": true
  }
]
```
3. Check if the documentation site changed authentication method

#### Issue 3: No APIs Found During Scraping

**Symptom:**
```
Warning: No API elements found on URL
```

**Solutions:**
1. Verify URL points to actual API documentation page
2. Check if page uses different HTML structure (may need custom parser)
3. Enable JavaScript rendering:
```bash
python main.py "URL" --selenium
```
4. Inspect page source to identify API patterns

#### Issue 4: ChromaDB Connection Error

**Symptom:**
```
Error: Failed to connect to ChromaDB
```

**Solutions:**
1. Ensure `chroma_db/` directory exists at the project root and is writable
2. Delete corrupted database and re-ingest:
```bash
Remove-Item -Recurse -Force chroma_db
python itk_agent/main.py ingest --path output/
```
3. Check available disk space

#### Issue 5: LLM API Key Error

**Symptom:**
```
Error: Invalid API key or Authentication failed
```

**Solutions:**
1. Verify environment variable is set:
```bash
# Windows PowerShell
echo $env:GROQ_API_KEY

# Linux/Mac
echo $GROQ_API_KEY
```
2. Check key validity at provider's console
3. Ensure no extra whitespace in key

#### Issue 6: Memory Error During Crawling

**Symptom:**
```
MemoryError or process killed
```

**Solutions:**
1. Reduce `max_pages` in config.yaml
2. Use header-first crawler instead of recursive
3. Process in batches:
```bash
python crawlers/header_first_crawler.py --max-pages 100
# Then continue with remaining
```

#### Issue 7: Code Generation Returns Python/Pseudocode

**Symptom:**
Agent returns Python code instead of C/C++

**Solutions:**
1. Ensure few-shot examples are loaded:
```bash
ls examples/Sample\ ITK\ Codes/
```
2. Check that examples contain C/C++ patterns
3. Verify LLM temperature is low (0.1 recommended)

#### Issue 8: Slow Query Performance

**Symptom:**
Agent takes >30 seconds to respond

**Solutions:**
1. Check network latency to LLM provider
2. Use Groq (faster inference) instead of OpenAI
3. Reduce `max_results` in retrieval config
4. Ensure ChromaDB has keyword index populated

### Debug Mode

Enable debug logging for detailed diagnostics:

```bash
# Set log level
python itk_agent/main.py chat --log-level DEBUG

# Or in code:
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Useful Diagnostic Commands

```bash
# Test API search without LLM
python itk_agent/main.py search -k "save" -l 5

# View specific API details
python itk_agent/main.py info AOM_save

# Quick end-to-end agent test
python tools/test_query.py
```

---

## Quick Reference Card

### Entry Points

| Command | Description |
|---------|-------------|
| `python main.py "URL"` | Scrape single URL |
| `python main.py -f my_urls.txt` | Scrape batch URLs from a file |
| `python crawlers/header_first_crawler.py` | Efficient crawl |
| `python itk_agent/main.py ingest --path output/` | Ingest to DB |
| `python itk_agent/main.py chat` | Interactive AI |
| `python itk_agent/main.py search -k "keyword"` | Search APIs |
| `python itk_agent/main.py info API_NAME` | API details |

### Key Files

| File | Purpose |
|------|---------|
| `config.yaml` | Main configuration |
| `cookies.json` | Authentication |
| `output/*.json` | Scraped data |
| `chroma_db/` | Database storage (project root) |
| `examples/Sample ITK Codes/` | Few-shot examples |

### Environment Variables

| Variable | Purpose |
|----------|---------|
| `GROQ_API_KEY` | Groq LLM access |
| `OPENAI_API_KEY` | OpenAI access |
| `AZURE_OPENAI_ENDPOINT` | Azure endpoint |
| `AZURE_OPENAI_DEPLOYMENT` | Azure deployment |

---

---

## Documentation Reference

All documentation lives in the `docs/` folder. Below is a summary of every file and what it covers:

| Document | Purpose |
|----------|---------|
| [ITK_COMPLETE_DOCUMENTATION.md](ITK_COMPLETE_DOCUMENTATION.md) | **This file** — full technical reference for the entire system |
| [QUICKSTART.md](QUICKSTART.md) | Fast setup & first-run guide (start here for new installs) |
| [INSTALLATION.md](INSTALLATION.md) | Detailed step-by-step installation instructions |
| [VENV_GUIDE.md](VENV_GUIDE.md) | Virtual environment creation and management reference |
| [AUTHENTICATION.md](AUTHENTICATION.md) | Cookie-based authentication setup for Siemens docs |
| [HEADER_FIRST_GUIDE.md](HEADER_FIRST_GUIDE.md) | How the header-first crawling strategy works |
| [SPECIALIZED_CRAWLERS.md](SPECIALIZED_CRAWLERS.md) | Single-header crawlers for `aom.h` and `aom_prop.h` |

---

## License & Credits

This tool is designed for internal use with Siemens Teamcenter ITK documentation.

**Dependencies:**
- Playwright / Crawl4AI for web scraping
- BeautifulSoup4 for HTML parsing
- ChromaDB for database storage
- Groq / OpenAI for LLM inference
- NetworkX for graph operations

---
