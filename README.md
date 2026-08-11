# ITK API Documentation Scraper & Agentic AI System

A Python system for scraping Siemens Teamcenter ITK API documentation, building knowledge graphs, and providing an AI assistant for ITK code generation.

---

## Quick Start

```powershell
# Automated setup (Windows)
.\setup.ps1

# Or manual
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install
```

See [docs/QUICKSTART.md](docs/QUICKSTART.md) for full details.

---

## Project Structure

```
ITK/
├── main.py                      # Main scraping orchestrator
├── config.yaml                  # Central configuration
├── cookies.json                 # Authentication cookies
├── requirements.txt             # Python dependencies
├── setup.bat / setup.ps1        # Automated setup scripts
│
├── src/                         # Core library modules
│   ├── playwright_scraper.py    # Browser automation (cookie auth)
│   ├── api_parser.py            # API extraction from HTML
│   ├── graph_builder.py         # Knowledge graph construction
│   ├── json_formatter.py        # Output formatting
│   ├── web_scraper.py           # Crawl4AI web scraper
│   ├── models.py                # Shared data models
│   └── utils.py                 # Utility functions
│
├── crawlers/                    # Crawler scripts
│   ├── header_first_crawler.py  # Main production crawler (recommended)
│   ├── crawl_aom_tccore.py      # Specialized: aom.h APIs
│   └── crawl_aom_prop.py        # Specialized: aom_prop.h APIs
│
├── tools/                       # Utility & maintenance scripts
│   ├── post_process.py          # Deduplicate crawl output
│   ├── format_for_db.py         # Convert APIs to DB formats
│   ├── refresh_cookies.py       # Re-authenticate & save cookies
│   └── test_query.py            # Quick agent query test
│
├── itk_agent/                   # Agentic AI subsystem
│   ├── main.py                  # Agent CLI entry point
│   └── agents/                  # 5 specialized agents
│
├── chroma_db/               # Vector database (single source of truth)
│
├── output/                      # Generated crawl outputs
├── examples/                    # Usage examples & sample code
└── docs/                        # All documentation
```

---

## Key Commands

### Data Pipeline (Phase A)

```bash
# Crawl all ITK header files (recommended)
python crawlers/header_first_crawler.py --max-pages 200

# Crawl a specific header only
python crawlers/crawl_aom_tccore.py      # aom.h
python crawlers/crawl_aom_prop.py        # aom_prop.h

# Scrape a single URL
python main.py "https://docs.sw.siemens.com/.../aom_8h.html"

# Post-process and deduplicate results
python tools/post_process.py
```

### AI Agent (Phase C)

```bash
# Ingest scraped data into the agent database
python itk_agent/main.py ingest --path output/

# Start interactive chat
python itk_agent/main.py chat

# Search for an API
python itk_agent/main.py search -k "AOM_save"

# Quick query test
python tools/test_query.py
```

### Maintenance

```bash
# Refresh authentication cookies (when session expires)
python tools/refresh_cookies.py

# Convert APIs to vector/graph DB formats
python tools/format_for_db.py
```

---

## Documentation

All documentation is in the `docs/` folder:

| Document | Description |
|----------|-------------|
| [QUICKSTART.md](docs/QUICKSTART.md) | Fast setup & first-run guide |
| [INSTALLATION.md](docs/INSTALLATION.md) | Detailed installation steps |
| [VENV_GUIDE.md](docs/VENV_GUIDE.md) | Virtual environment reference |
| [AUTHENTICATION.md](docs/AUTHENTICATION.md) | Cookie authentication setup |
| [HEADER_FIRST_GUIDE.md](docs/HEADER_FIRST_GUIDE.md) | Header-first crawling strategy |
| [SPECIALIZED_CRAWLERS.md](docs/SPECIALIZED_CRAWLERS.md) | aom.h / aom_prop.h crawlers |
| [ITK_COMPLETE_DOCUMENTATION.md](docs/ITK_COMPLETE_DOCUMENTATION.md) | Full technical reference |

---

## Configuration

Edit `config.yaml` to adjust scraping behavior:

```yaml
scraper:
  timeout: 30
  max_retries: 3

parser:
  api_patterns:
    - "ITK_"
    - "AOM_"
    - "POM_"

output:
  output_dir: "output"
  chunk_size: 512
```

Set your LLM API key in a `.env` file (copy from `.env.example`):

```
GROQ_API_KEY=your_key_here
```