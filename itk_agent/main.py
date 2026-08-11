 
"""
Main entry point for the ITK Agentic AI System.

Provides:
- CLI interface for chatbot interaction
- Data ingestion commands
- API search utilities
"""

import argparse
import logging
import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from itk_agent.config import load_config, AgentConfig
from itk_agent.database import ITKDatabase
from itk_agent.ingestion import DataIngester, ingest_default_patterns
from itk_agent.agents.orchestrator import Orchestrator, create_orchestrator


def setup_logging(level: str = "WARNING"):
    logging.basicConfig(
        level=logging.WARNING,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


def ingest_data(args):
    """Ingest ITK API data from JSON files."""
    print(f"Ingesting data from: {args.path}")
    
    config = load_config()
    config.chromadb.persist_directory = args.db_path
    
    database = ITKDatabase(config)
    ingester = DataIngester(database, config)
    
    path = Path(args.path)
    
    if path.is_file():

        if path.suffix.lower() == ".txt":

            count = ingester.ingest_qa_file(str(path))
            print(f"Ingested {count} QA examples from {path.name}")

        else:

            count = ingester.ingest_file(str(path))
            print(f"Ingested {count} APIs from {path.name}")
    elif path.is_dir():
        count = ingester.ingest_directory(str(path), recursive=True)
        print(f"Ingested {count} APIs from directory")
    else:
        print(f"Error: {args.path} does not exist")
        return 1
    
    # Optionally add default code patterns
    if args.include_patterns:
        pattern_count = ingest_default_patterns(database)
        print(f"Added {pattern_count} code patterns")
    
    # Persist
    database.persist()
    
    stats = ingester.get_stats()
    print(f"\nIngestion complete:")
    print(f"  Files processed: {stats['files_processed']}")
    print(f"  APIs added: {stats['apis_added']}")
    print(f"  Errors: {stats['errors']}")
    
    return 0


def search_apis(args):
    """Search for ITK APIs (no LLM required)."""
    config = load_config()
    config.chromadb.persist_directory = args.db_path
    
    # Direct database search - no LLM needed
    database = ITKDatabase(config)
    
    keywords = [k.strip() for k in args.keywords.split(",")]
    
    # Use database search directly
    results = database.search_by_keywords(
        keywords=keywords,
        limit=args.limit,
        type_filter=args.type,
        module_filter=args.module
    )
    
    if not results:
        print("No APIs found matching your criteria.")
        return 0
    
    print(f"\nFound {len(results)} APIs:\n")
    
    for i, scored_api in enumerate(results, 1):
        api = scored_api.api
        print(f"{i}. {api.name} (Score: {scored_api.score:.2f})")
        print(f"   Type: {api.type} | Module: {api.module}")
        if api.description:
            desc = api.description[:100] + "..." if len(api.description) > 100 else api.description
            print(f"   {desc}")
        print()
    
    return 0


def api_info(args):
    """Get detailed information about an API (no LLM required)."""
    config = load_config()
    config.chromadb.persist_directory = args.db_path
    
    # Direct database lookup - no LLM needed
    database = ITKDatabase(config)
    
    api = database.get_api_by_name(args.api_name)
    
    if api:
        print(f"\n{'='*60}")
        print(f"API: {api.name}")
        print(f"{'='*60}")
        print(f"Type: {api.type}")
        print(f"Module: {api.module}")
        print(f"Header: {api.header_file}")
        print(f"\nPrototype:\n  {api.prototype}")
        if api.description:
            print(f"\nDescription:\n  {api.description}")
        if api.parameters:
            print(f"\nParameters:")
            for p in api.parameters:
                print(f"  - {p.name} ({p.type}): {p.description}")
        if api.return_type:
            print(f"\nReturns: {api.return_type}")
            if api.return_description:
                print(f"  {api.return_description}")
        print(f"{'='*60}")
    else:
        print(f"API '{args.api_name}' not found in database.")
        return 1
    
    return 0


def interactive_chat(args):
    """Start interactive chat session."""
    print("=" * 60)
    print("ITK Agentic AI System - Interactive Chat")
    print("=" * 60)
    print("\nType your questions about Teamcenter ITK development.")
    print("Commands: 'quit' to exit, 'help' for help, 'stats' for database stats")
    print("-" * 60)
    
    config = load_config()
    config.chromadb.persist_directory = args.db_path
    
    # Configure LLM if specified
    if args.llm_provider:
        config.llm.provider = args.llm_provider
    if args.model:
        config.llm.model_name = args.model
    
    try:
        orchestrator = Orchestrator(config)
    except Exception as e:
        print(f"\nError initializing system: {e}")
        print("Make sure you have ingested data first: python main.py ingest --path <json_file>")
        return 1
    
    # Check if database has data
    stats = orchestrator.get_database_stats()
    if stats["total_apis"] == 0:
        print("\nWarning: Database is empty. Please ingest data first.")
        print("Run: python main.py ingest --path <path_to_json>")
    else:
        print(f"\nDatabase loaded with {stats['total_apis']} APIs.")
    
    print()
    
    while True:
        try:
            user_input = input("\nYou: ").strip()
            
            if not user_input:
                continue
            
            if user_input.lower() == "quit":
                print("Goodbye!")
                break
            
            if user_input.lower() == "help":
                print("\nAvailable commands:")
                print("  quit  - Exit the chat")
                print("  stats - Show database statistics")
                print("  help  - Show this help message")
                print("\nOr ask any question about Teamcenter ITK development!")
                continue
            
            if user_input.lower() == "stats":
                stats = orchestrator.get_database_stats()
                print(f"\nDatabase Statistics:")
                print(f"  Total APIs: {stats['total_apis']}")
                print(f"  Database Path: {stats['database_path']}")
                continue
            
            # Process query
            print("\nProcessing...")
            response = orchestrator.chat(user_input)
            print(f"\nAssistant:\n{response}")
            
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"\nError: {e}")
            logging.exception("Error processing query")
    
    return 0


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="ITK Agentic AI System - Teamcenter ITK API discovery and code generation"
    )
    parser.add_argument(
        "--log-level",
        default="WARNING",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level"
    )
    parser.add_argument(
        "--db-path",
        default=str(Path(__file__).parent.parent / "chroma_db"),
        help="Path to ChromaDB storage"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Ingest command
    ingest_parser = subparsers.add_parser("ingest", help="Ingest ITK API data")
    ingest_parser.add_argument(
        "--path", "-p",
        required=True,
        help="Path to JSON file, QA text file, or directory"
    )
    ingest_parser.add_argument(
        "--include-patterns",
        action="store_true",
        help="Include default code patterns"
    )
    
    # Search command
    search_parser = subparsers.add_parser("search", help="Search for APIs")
    search_parser.add_argument(
        "--keywords", "-k",
        required=True,
        help="Comma-separated keywords to search"
    )
    search_parser.add_argument(
        "--module", "-m",
        help="Filter by module (e.g., TCCORE)"
    )
    search_parser.add_argument(
        "--type", "-t",
        help="Filter by type (e.g., function)"
    )
    search_parser.add_argument(
        "--limit", "-l",
        type=int,
        default=10,
        help="Maximum results"
    )
    
    # API info command
    info_parser = subparsers.add_parser("info", help="Get API information")
    info_parser.add_argument(
        "api_name",
        help="Name of the API"
    )
    
    # Chat command
    chat_parser = subparsers.add_parser("chat", help="Start interactive chat")
    chat_parser.add_argument(
        "--llm-provider",
        choices=["openai", "azure", "ollama", "anthropic"],
        help="LLM provider to use"
    )
    chat_parser.add_argument(
        "--model",
        help="Model name (e.g., gpt-4, claude-3-opus)"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.log_level)
    
    # Execute command
    if args.command == "ingest":
        return ingest_data(args)
    elif args.command == "search":
        return search_apis(args)
    elif args.command == "info":
        return api_info(args)
    elif args.command == "chat":
        return interactive_chat(args)
    else:
        # Default to chat if no command specified
        args.llm_provider = None
        args.model = None
        return interactive_chat(args)


if __name__ == "__main__":
    sys.exit(main())
