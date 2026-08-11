 
"""
Teamcenter ITK Agentic AI System

A multi-agent system for ITK API discovery and C/C++ code generation.
Uses ChromaDB for structured API storage and retrieval without embeddings.

Few-Shot Prompting:
    The code generator uses real ITK code examples for few-shot prompting.
    Examples are loaded from a configurable directory (default: Sample ITK codes).
    See few_shot_examples.py for the FewShotExamplesManager class.
"""

__version__ = "1.0.0"
__author__ = "ITK Development Team"

# Export few-shot examples module for easy access
from .few_shot_examples import (
    FewShotExamplesManager,
    ExampleCategory,
    CodeExample,
    FewShotPrompt,
    create_examples_manager
)
