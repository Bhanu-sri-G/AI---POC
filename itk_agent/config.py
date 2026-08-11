 
"""
Configuration settings for the ITK Agentic AI System.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv

load_dotenv()

@dataclass
class ChromaDBConfig:
    """ChromaDB configuration settings."""

    # Absolute path so the correct DB is always used regardless of working directory
    # Absolute path at project root — outside itk_agent/ for cleaner separation
    persist_directory: str = str(Path(__file__).parent.parent / "chroma_db")
    collection_apis: str = "itk_apis"
    collection_keywords: str = "api_keywords"
    collection_patterns: str = "code_patterns"


@dataclass
class LLMConfig:
    """LLM configuration settings."""

    provider: str = field(
        default_factory=lambda: os.getenv("LLM_PROVIDER", "groq")
    )

    model_name: str = field(
        default_factory=lambda: os.getenv(
            "LLM_MODEL",
            "llama-3.3-70b-versatile"
        )
    )

    temperature: float = 0.1
    max_tokens: int = 4096

    api_key: Optional[str] = field(
        default_factory=lambda: os.getenv("OPENAI_API_KEY")
    )

    groq_api_key: Optional[str] = field(
        default_factory=lambda: os.getenv("GROQ_API_KEY")
    )

    gemini_api_key: Optional[str] = field(
        default_factory=lambda: os.getenv("GEMINI_API_KEY")
    )

    azure_endpoint: Optional[str] = field(
        default_factory=lambda: os.getenv("AZURE_OPENAI_ENDPOINT")
    )

    azure_deployment: Optional[str] = field(
        default_factory=lambda: os.getenv("AZURE_OPENAI_DEPLOYMENT")
    )


@dataclass
class RetrievalConfig:
    """API retrieval configuration."""
    
    max_results: int = 10
    keyword_weight: float = 0.6
    name_match_weight: float = 0.3
    description_match_weight: float = 0.1
    min_score_threshold: float = 0.1


@dataclass
class AgentConfig:
    """Agent system configuration."""
    
    chromadb: ChromaDBConfig = field(default_factory=ChromaDBConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)
    retrieval: RetrievalConfig = field(default_factory=RetrievalConfig)
    
    # Logging
    log_level: str = "INFO"
    log_file: Optional[str] = "./logs/itk_agent.log"
    
    # ITK-specific settings
    supported_modules: List[str] = field(default_factory=lambda: [
        "TCCORE", "ITEM", "BOM", "PROP", "AE", "FL", "SA", "EPM", "PS", "TCTYPE"
    ])
    
    # Stopwords for keyword extraction
    stopwords: List[str] = field(default_factory=lambda: [
        "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
        "have", "has", "had", "do", "does", "did", "will", "would", "could",
        "should", "may", "might", "must", "shall", "can", "to", "of", "in",
        "for", "on", "with", "at", "by", "from", "as", "into", "through",
        "during", "before", "after", "above", "below", "between", "under",
        "this", "that", "these", "those", "it", "its", "or", "and", "but",
        "if", "then", "else", "when", "where", "why", "how", "all", "each",
        "every", "both", "few", "more", "most", "other", "some", "such", "no",
        "not", "only", "same", "so", "than", "too", "very", "just", "also"
    ])


def load_config() -> AgentConfig:
    """Load configuration from environment or defaults."""
    return AgentConfig()
