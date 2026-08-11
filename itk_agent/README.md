# ITK Agentic AI System

A multi-agent AI system for Teamcenter ITK API discovery and C/C++ code generation (CDEs).

## Features

- **Natural Language Queries**: Ask questions about Teamcenter ITK development in plain English
- **API Discovery**: Find relevant ITK APIs based on your requirements
- **Code Generation**: Generate working ITK C/C++ skeleton code
- **No Embeddings**: Uses structured keyword search and metadata filtering (ChromaDB without vectors)
- **Multiple LLM Support**: Works with OpenAI, Azure OpenAI, Ollama, and Anthropic

## Architecture

```
┌─────────────────────┐
│   User Interface    │
└──────────┬──────────┘
           │
┌──────────▼──────────┐
│    Orchestrator     │ ← Coordinates all agents
└──────────┬──────────┘
           │
    ┌──────┼──────┬──────────┬───────────┐
    │      │      │          │           │
┌───▼──┐ ┌─▼──┐ ┌─▼────┐ ┌───▼───┐ ┌─────▼─────┐
│Intent│ │API │ │Context│ │ Code  │ │  ChromaDB │
│Agent │ │Find│ │Builder│ │ Gen   │ │ (Storage) │
└──────┘ └────┘ └───────┘ └───────┘ └───────────┘
```

## Quick Start

### 1. Install Dependencies

```bash
cd itk_agent
pip install -r requirements.txt
```

### 2. Set Up Environment

```bash
# Set your OpenAI API key
export OPENAI_API_KEY="your-api-key-here"

# Or for Azure OpenAI
export AZURE_OPENAI_ENDPOINT="https://your-resource.openai.azure.com/"
export AZURE_OPENAI_DEPLOYMENT="your-deployment-name"
```

### 3. Ingest API Data

```bash
# Ingest from a single JSON file
python main.py ingest --path ../output/tccore_aom_apis.json --include-patterns

# Or ingest all JSON files from a directory
python main.py ingest --path ../output/ --include-patterns
```

### 4. Start Interactive Chat

```bash
python main.py chat
```

## Usage Examples

### Interactive Chat

```
You: How do I save multiple objects in a single transaction?

Agent: To save multiple objects in a single transaction, use AOM_save_with_extensions()...

[Generated C/C++ code appears here]
```

### CLI Commands

```bash
# Search for APIs by keyword
python main.py search "save object"

# Get detailed info about a specific API
python main.py info AOM_save

# Start an interactive chat session
python main.py chat

# Ingest new API documentation
python main.py ingest --path /path/to/apis.json
```

## Configuration

You can configure the system through environment variables or programmatically:

```python
from itk_agent.config import AgentConfig, ChromaDBConfig, LLMConfig

config = AgentConfig(
    chromadb=ChromaDBConfig(
        # Default points to chroma_db/ at project root — only override if needed
        # persist_directory="/custom/path/chroma_db",
    ),
    llm=LLMConfig(
        provider="groq",
        model_name="llama-3.3-70b-versatile",
    )
)
```

## Project Structure

```
itk_agent/
├── __init__.py           # Package initialization
├── main.py               # CLI entry point
├── config.py             # Configuration dataclasses
├── models.py             # Data models
├── database.py           # ChromaDB operations
├── ingestion.py          # API data ingestion
├── agents/
│   ├── __init__.py
│   ├── base_agent.py     # Base agent class
│   ├── intent_agent.py   # Query classification
│   ├── api_finder_agent.py     # API retrieval
│   ├── context_builder_agent.py # Context assembly
│   ├── code_generator_agent.py  # Code generation
│   └── orchestrator.py   # Agent coordination
└── requirements.txt
```

## Constraints

This system is designed with the following constraints:

1. **No Embeddings**: Uses structured keyword search and metadata filtering instead of vector similarity
2. **C/C++ Only**: Only generates ITK C/C++ code, never Python/Java/pseudocode
3. **Teamcenter Focus**: Specifically designed for Teamcenter ITK API development


