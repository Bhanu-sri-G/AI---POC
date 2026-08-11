# Quick Start Guide

## Installation & First Run

### 1. Install Dependencies

**Option A: Automated Setup (Windows)**

```powershell
# Run setup script - does everything for you!
.\setup.ps1
```

**Option B: Manual Setup**

```bash
# Create and activate virtual environment
python -m venv venv

# Windows PowerShell
.\venv\Scripts\Activate.ps1

# Linux/Mac
source venv/bin/activate

# Install packages
pip install -r requirements.txt
playwright install  # Install browser binaries
```

For detailed installation, see [INSTALLATION.md](INSTALLATION.md)

### 2. Basic Usage

#### Process a single ITK documentation page:

```bash
python main.py "https://your-itk-documentation-url"
```

#### Check the output:

```bash
ls output/
# You'll find files like:
# - tccore_aom_apis.json          (aom.h raw API data)
# - tccore_aom_vector_db.json     (aom.h vector DB format)
# - tccore_aom_graph_db.json      (aom.h graph DB format)
# - tccore_aom_prop_apis.json     (aom_prop.h raw API data)
# - tccore_aom_prop_vector_db.json
# - tccore_aom_prop_graph_db.json
```

### 3. View Results

```python
import json

# Load vector DB format (example: aom.h APIs)
with open('output/tccore_aom_vector_db.json', 'r') as f:
    docs = json.load(f)
    print(f"Found {len(docs)} documents for vector DB")
    print(docs[0])  # First document

# Load graph DB format
with open('output/tccore_aom_graph_db.json', 'r') as f:
    graph = json.load(f)
    print(f"Nodes: {len(graph['nodes'])}")
    print(f"Edges: {len(graph['edges'])}")
```

## Common Commands

### Process multiple URLs from a file:
```bash
# Pass a text file with one URL per line
python main.py -f my_urls.txt
```

### Use Selenium for JavaScript-heavy pages:
```bash
python main.py "https://url" -s
```

### Custom output name:
```bash
python main.py "https://url" -o my_apis
```

### Use custom configuration:
```bash
python main.py "https://url" -c my_config.yaml
```

## What Gets Extracted?

For each API, the tool extracts:
- ✅ API name
- ✅ Type (function, method, class, etc.)
- ✅ Description
- ✅ Parameters with types
- ✅ Return type
- ✅ Code examples
- ✅ Related APIs
- ✅ Module/namespace
- ✅ Documentation URL

## Output Structure

### Vector DB Format (for RAG)
```json
{
  "id": "unique_id",
  "content": "Formatted text for embedding",
  "metadata": {
    "name": "API_NAME",
    "type": "function",
    "parameters": [...],
    ...
  }
}
```

### Graph DB Format (for relationships)
```json
{
  "nodes": [
    {"id": "...", "label": "API", "properties": {...}}
  ],
  "edges": [
    {"source": "id1", "target": "id2", "type": "calls"}
  ]
}
```

## Integration Examples

### With LangChain:
```python
from langchain.vectorstores import Chroma
from langchain.embeddings import OpenAIEmbeddings
import json

# Load documents
with open('output/tccore_aom_vector_db.json', 'r') as f:
    docs = json.load(f)

# Create text and metadata
texts = [doc['content'] for doc in docs]
metadatas = [doc['metadata'] for doc in docs]

# Create vector store
vectorstore = Chroma.from_texts(
    texts=texts,
    metadatas=metadatas,
    embedding=OpenAIEmbeddings()
)

# Query
results = vectorstore.similarity_search("How to create an item?")
```

### With Neo4j:
```python
from neo4j import GraphDatabase
import json

driver = GraphDatabase.driver("bolt://localhost:7687")

with open('output/tccore_aom_graph_db.json', 'r') as f:
    graph = json.load(f)

with driver.session() as session:
    # Create nodes
    for node in graph['nodes']:
        session.run(
            "CREATE (n:API {id: $id, name: $name})",
            id=node['id'],
            name=node['properties']['name']
        )
    
    # Create relationships
    for edge in graph['edges']:
        session.run(
            "MATCH (a:API {id: $source}), (b:API {id: $target}) "
            "CREATE (a)-[r:RELATES {type: $type}]->(b)",
            source=edge['source'],
            target=edge['target'],
            type=edge['type']
        )
```

## Troubleshooting

### "No API elements found"
- Verify the URL contains ITK API documentation
- Try with `-s` flag for JavaScript content
- Check `config.yaml` - adjust `api_patterns`

### Connection timeout
- Increase timeout in `config.yaml`
- Check internet connection
- Try with `-s` flag

### Crawl4AI errors
- Install Playwright browsers: `playwright install`
- Update: `pip install --upgrade crawl4ai`

## Next Steps

1. ✅ Run on your ITK documentation
2. ✅ Load outputs into your vector DB
3. ✅ Load outputs into your graph DB
4. ✅ Build your RAG application
5. ✅ Query using semantic search + graph relationships

Happy scraping! 🚀
