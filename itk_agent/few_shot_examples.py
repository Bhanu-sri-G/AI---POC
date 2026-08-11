 
"""
Few-Shot Examples Manager for ITK Code Generation.

This module manages ITK code examples for few-shot prompting.
Examples are categorized by pattern type and can be dynamically loaded
from a configurable directory.

To add new examples:
1. Place .cpp/.h files in the examples directory
2. (Optional) Update examples_index.yaml with metadata for better categorization
"""

import os
import re
import yaml
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum


class ExampleCategory(Enum):
    """Categories of ITK code examples."""
    ACTION_HANDLER = "action_handler"      # EPM Action Handlers (AH)
    RULE_HANDLER = "rule_handler"          # EPM Rule Handlers (RH)
    COMMON_FUNCTION = "common_function"    # Utility/Helper functions
    WORKFLOW = "workflow"                  # Workflow operations
    BOM_OPERATION = "bom_operation"        # BOM/PS operations
    QUERY_OPERATION = "query_operation"    # Query/Search operations
    ITEM_OPERATION = "item_operation"      # Item/ItemRevision operations
    PROPERTY_OPERATION = "property_operation"  # Property get/set operations
    RELATION_OPERATION = "relation_operation"  # GRM relation operations
    FILE_OPERATION = "file_operation"      # File/Dataset operations
    VALIDATION = "validation"              # Validation logic
    GENERAL = "general"                    # General ITK operations


@dataclass
class CodeExample:
    """
    Represents a single ITK code example for few-shot prompting.
    
    Attributes:
        name: Unique identifier for the example
        category: Primary category of the example
        tags: Additional tags for fine-grained matching
        description: What this example demonstrates
        code: The actual C/C++ code
        file_path: Source file path
        function_signatures: List of function signatures in this example
        apis_used: ITK APIs used in this example
        patterns: Code patterns demonstrated (error handling, memory cleanup, etc.)
    """
    name: str
    category: ExampleCategory
    code: str
    file_path: str
    description: str = ""
    tags: List[str] = field(default_factory=list)
    function_signatures: List[str] = field(default_factory=list)
    apis_used: List[str] = field(default_factory=list)
    patterns: List[str] = field(default_factory=list)


@dataclass
class FewShotPrompt:
    """
    A structured few-shot prompt with examples.
    
    Attributes:
        system_context: Context about the code style and patterns
        examples: List of relevant code examples
        structural_guidelines: Guidelines extracted from examples
    """
    system_context: str
    examples: List[CodeExample]
    structural_guidelines: List[str]


class FewShotExamplesManager:
    """
    Manages ITK code examples for few-shot prompting.
    
    This class:
    - Loads examples from a configurable directory
    - Parses and categorizes examples automatically
    - Provides relevant examples based on user intent/query
    - Extracts structural patterns for consistent code generation
    """
    
    # Keywords for automatic categorization
    CATEGORY_KEYWORDS = {
        ExampleCategory.ACTION_HANDLER: ["_AH_", "action_handler", "EPM_action_message_t"],
        ExampleCategory.RULE_HANDLER: ["_RH_", "rule_handler", "EPM_rule_message_t", "EPM_decision_t"],
        ExampleCategory.WORKFLOW: ["workflow", "EPM_", "start_workflow", "process_template"],
        ExampleCategory.BOM_OPERATION: ["BOM_", "PS_", "bom_line", "BOMLine"],
        ExampleCategory.QUERY_OPERATION: ["QRY_", "query", "search", "find"],
        ExampleCategory.ITEM_OPERATION: ["ITEM_", "item_rev", "ItemRevision"],
        ExampleCategory.PROPERTY_OPERATION: ["AOM_ask_value", "AOM_set_value", "property"],
        ExampleCategory.RELATION_OPERATION: ["GRM_", "relation"],
        ExampleCategory.FILE_OPERATION: ["IMF_", "dataset", "file_", "Dataset"],
        ExampleCategory.VALIDATION: ["validation", "validate", "check"],
    }
    
    # Common ITK API patterns for extraction
    ITK_API_PATTERN = re.compile(
        r'\b(AOM_|EPM_|GRM_|ITEM_|BOM_|PS_|QRY_|FL_|SA_|TCTYPE_|WSOM_|IMF_|'
        r'ITK_|MEM_|TC_|EMH_|POM_|DATE_|KION_ITK_CALL)\w+',
        re.MULTILINE
    )
    
    # Function signature pattern
    FUNCTION_PATTERN = re.compile(
        r'(?:extern\s+)?(?:PLM4\w+_API\s+)?'
        r'(int|void|tag_t|char\*|bool|EPM_decision_t)\s+'
        r'(\w+)\s*\([^)]*\)',
        re.MULTILINE
    )
    
    def __init__(self, examples_dir: str, index_file: Optional[str] = None):
        """
        Initialize the examples manager.
        
        Args:
            examples_dir: Directory containing ITK code examples
            index_file: Optional YAML file with example metadata
        """
        self.examples_dir = Path(examples_dir)
        self.index_file = Path(index_file) if index_file else self.examples_dir / "examples_index.yaml"
        self.examples: Dict[str, CodeExample] = {}
        self._structural_patterns: List[str] = []
        
        # Load examples on initialization
        self._load_examples()
    
    def _load_examples(self) -> None:
        """Load all examples from the directory."""
        # Try to load index file for metadata
        metadata = self._load_index_metadata()
        
        # Scan directory for .cpp and .h files
        if not self.examples_dir.exists():
            return
        
        for file_path in self.examples_dir.glob("*.cpp"):
            self._load_example_file(file_path, metadata)
        
        for file_path in self.examples_dir.glob("*.h"):
            self._load_example_file(file_path, metadata, is_header=True)
        
        # Extract common structural patterns
        self._extract_structural_patterns()
    
    def _load_index_metadata(self) -> Dict:
        """Load metadata from index file if it exists."""
        if self.index_file.exists():
            try:
                with open(self.index_file, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f) or {}
            except Exception:
                pass
        return {}
    
    def _load_example_file(
        self, 
        file_path: Path, 
        metadata: Dict,
        is_header: bool = False
    ) -> None:
        """Load a single example file."""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                code = f.read()
        except Exception:
            return
        
        file_name = file_path.stem
        
        # Get metadata if available
        file_meta = metadata.get(file_name, {})
        
        # Auto-detect category
        category = self._detect_category(file_name, code, file_meta)
        
        # Extract APIs used
        apis_used = list(set(self.ITK_API_PATTERN.findall(code)))
        
        # Extract function signatures
        func_matches = self.FUNCTION_PATTERN.findall(code)
        function_signatures = [f"{ret} {name}(...)" for ret, name in func_matches]
        
        # Detect patterns
        patterns = self._detect_patterns(code)
        
        # Create example
        example = CodeExample(
            name=file_name,
            category=category,
            code=code,
            file_path=str(file_path),
            description=file_meta.get('description', f"ITK code from {file_name}"),
            tags=file_meta.get('tags', self._auto_generate_tags(code, category)),
            function_signatures=function_signatures,
            apis_used=apis_used,
            patterns=patterns
        )
        
        self.examples[file_name] = example
    
    def _detect_category(
        self, 
        file_name: str, 
        code: str, 
        metadata: Dict
    ) -> ExampleCategory:
        """Detect the category of an example."""
        # Use metadata if available
        if 'category' in metadata:
            try:
                return ExampleCategory(metadata['category'])
            except ValueError:
                pass
        
        # Auto-detect based on keywords
        combined_text = (file_name + " " + code).lower()
        
        for category, keywords in self.CATEGORY_KEYWORDS.items():
            if any(kw.lower() in combined_text for kw in keywords):
                return category
        
        # Check for common function patterns
        if "common" in file_name.lower() or "function" in file_name.lower():
            return ExampleCategory.COMMON_FUNCTION
        
        return ExampleCategory.GENERAL
    
    def _detect_patterns(self, code: str) -> List[str]:
        """Detect coding patterns in the example."""
        patterns = []
        
        # Error handling patterns
        if "CHECK_FAIL" in code or "KION_ITK_CALL" in code:
            patterns.append("macro_error_handling")
        if "ifail != ITK_ok" in code:
            patterns.append("explicit_error_check")
        if "goto cleanup" in code:
            patterns.append("goto_cleanup")
        if "try {" in code or "try{" in code:
            patterns.append("cpp_exception_handling")
        
        # Memory management
        if "MEM_free" in code or "MEM_alloc" in code:
            patterns.append("memory_management")
        if "NULLTAG" in code:
            patterns.append("tag_validation")
        
        # Logging
        if "TC_write_syslog" in code:
            patterns.append("syslog_logging")
        
        # Loop patterns
        if re.search(r'for\s*\([^)]+\)', code):
            patterns.append("loop_iteration")
        
        # Relation handling
        if "GRM_" in code:
            patterns.append("relation_handling")
        
        return patterns
    
    def _auto_generate_tags(self, code: str, category: ExampleCategory) -> List[str]:
        """Auto-generate tags from code content."""
        tags = [category.value]
        
        # Add API-based tags
        if "EPM_" in code:
            tags.append("workflow")
        if "AOM_" in code:
            tags.append("aom_operations")
        if "GRM_" in code:
            tags.append("relations")
        if "ITEM_" in code:
            tags.append("item_operations")
        if "BOM_" in code or "PS_" in code:
            tags.append("bom_operations")
        if "QRY_" in code:
            tags.append("query_operations")
        
        return tags
    
    def _extract_structural_patterns(self) -> None:
        """Extract common structural patterns from all examples."""
        patterns = set()
        
        for example in self.examples.values():
            # Header includes pattern
            includes = re.findall(r'#include\s*[<"]([^>"]+)[>"]', example.code)
            if includes:
                patterns.add("standard_header_includes")
            
            # Function documentation pattern
            if "/*---------------------------------------------------------------------------" in example.code:
                patterns.add("block_comment_documentation")
            elif "@brief" in example.code:
                patterns.add("doxygen_documentation")
            
            # Error code definitions
            if "#define" in example.code and re.search(r'#define\s+\w+\s+\d{6}', example.code):
                patterns.add("custom_error_codes")
            
            patterns.update(example.patterns)
        
        self._structural_patterns = list(patterns)
    
    def get_relevant_examples(
        self,
        intent_keywords: List[str],
        category_hint: Optional[ExampleCategory] = None,
        max_examples: int = 3,
        required_apis: Optional[List[str]] = None
    ) -> List[CodeExample]:
        """
        Get relevant examples based on intent and requirements.
        
        Args:
            intent_keywords: Keywords describing the user's intent
            category_hint: Preferred category if known
            max_examples: Maximum number of examples to return
            required_apis: Specific APIs that should be demonstrated
            
        Returns:
            List of relevant CodeExample objects, sorted by relevance
        """
        scored_examples: List[Tuple[float, CodeExample]] = []
        
        for example in self.examples.values():
            score = self._calculate_relevance_score(
                example, intent_keywords, category_hint, required_apis
            )
            if score > 0:
                scored_examples.append((score, example))
        
        # Sort by score descending
        scored_examples.sort(key=lambda x: x[0], reverse=True)
        
        # Return top examples, ensuring variety in categories
        result = []
        categories_seen = set()
        
        for score, example in scored_examples:
            if len(result) >= max_examples:
                break
            # Prefer variety but don't enforce it strictly
            if example.category not in categories_seen or len(result) < 2:
                result.append(example)
                categories_seen.add(example.category)
        
        return result
    
    def _calculate_relevance_score(
        self,
        example: CodeExample,
        intent_keywords: List[str],
        category_hint: Optional[ExampleCategory],
        required_apis: Optional[List[str]]
    ) -> float:
        """Calculate relevance score for an example."""
        score = 0.0
        
        # Category match (highest weight)
        if category_hint and example.category == category_hint:
            score += 10.0
        
        # Keyword matches in tags
        for keyword in intent_keywords:
            keyword_lower = keyword.lower()
            if any(keyword_lower in tag.lower() for tag in example.tags):
                score += 3.0
            if keyword_lower in example.description.lower():
                score += 2.0
            if keyword_lower in example.name.lower():
                score += 2.0
        
        # API matches
        if required_apis:
            api_matches = sum(
                1 for api in required_apis 
                if any(api in ex_api for ex_api in example.apis_used)
            )
            score += api_matches * 2.0
        
        # Prefer examples with good patterns
        good_patterns = ["macro_error_handling", "memory_management", "syslog_logging"]
        pattern_score = sum(1 for p in good_patterns if p in example.patterns)
        score += pattern_score * 0.5
        
        return score
    
    def get_examples_by_category(self, category: ExampleCategory) -> List[CodeExample]:
        """Get all examples of a specific category."""
        return [ex for ex in self.examples.values() if ex.category == category]
    
    def build_few_shot_prompt(
        self,
        intent_keywords: List[str],
        category_hint: Optional[ExampleCategory] = None,
        required_apis: Optional[List[str]] = None,
        max_examples: int = 2
    ) -> FewShotPrompt:
        """
        Build a complete few-shot prompt with relevant examples.
        
        Args:
            intent_keywords: Keywords describing user intent
            category_hint: Preferred category
            required_apis: APIs that should be used
            max_examples: Number of examples to include
            
        Returns:
            FewShotPrompt object with examples and guidelines
        """
        examples = self.get_relevant_examples(
            intent_keywords, category_hint, max_examples, required_apis
        )
        
        # Build system context from patterns
        system_context = self._build_system_context(examples)
        
        # Extract structural guidelines
        guidelines = self._extract_guidelines_from_examples(examples)
        
        return FewShotPrompt(
            system_context=system_context,
            examples=examples,
            structural_guidelines=guidelines
        )
    
    def _build_system_context(self, examples: List[CodeExample]) -> str:
        """Build system context describing the code style."""
        context_parts = [
            "The generated code should follow these patterns observed in the codebase:"
        ]
        
        # Collect patterns from examples
        all_patterns = set()
        for ex in examples:
            all_patterns.update(ex.patterns)
        
        pattern_descriptions = {
            "macro_error_handling": "Use KION_ITK_CALL or CHECK_FAIL macros for error handling",
            "explicit_error_check": "Check ifail != ITK_ok after ITK calls",
            "goto_cleanup": "Use 'goto cleanup' pattern for centralized cleanup",
            "memory_management": "Use MEM_alloc/MEM_free for memory management",
            "tag_validation": "Validate tags against NULLTAG before use",
            "syslog_logging": "Use TC_write_syslog for logging important operations",
            "block_comment_documentation": "Use block comment headers for function documentation",
            "doxygen_documentation": "Use @brief, @param, @return for documentation",
            "custom_error_codes": "Define custom error codes with 6-digit numbers",
        }
        
        for pattern in all_patterns:
            if pattern in pattern_descriptions:
                context_parts.append(f"- {pattern_descriptions[pattern]}")
        
        return "\n".join(context_parts)
    
    def _extract_guidelines_from_examples(self, examples: List[CodeExample]) -> List[str]:
        """Extract structural guidelines from examples."""
        guidelines = []
        
        # Check for common includes
        common_includes = set()
        for ex in examples:
            includes = re.findall(r'#include\s*[<"]([^>"]+)[>"]', ex.code)
            common_includes.update(includes)
        
        if common_includes:
            guidelines.append(
                f"Include standard headers: {', '.join(sorted(common_includes)[:5])}"
            )
        
        # Check for error handling style
        has_macro = any("KION_ITK_CALL" in ex.code for ex in examples)
        if has_macro:
            guidelines.append("Use KION_ITK_CALL macro for ITK function calls")
        
        # Check for logging style
        has_logging = any("TC_write_syslog" in ex.code for ex in examples)
        if has_logging:
            guidelines.append("Add TC_write_syslog calls at function entry/exit points")
        
        # Check for memory patterns
        has_mem_mgmt = any("MEM_free" in ex.code for ex in examples)
        if has_mem_mgmt:
            guidelines.append("Free allocated memory using MEM_free before returning")
        
        return guidelines
    
    def format_example_for_prompt(
        self, 
        example: CodeExample, 
        max_lines: int = 100
    ) -> str:
        """
        Format an example for inclusion in a prompt.
        
        Args:
            example: The example to format
            max_lines: Maximum lines to include
            
        Returns:
            Formatted example string
        """
        lines = example.code.split('\n')
        
        # If too long, extract most relevant functions
        if len(lines) > max_lines:
            # Try to extract a complete function
            code = self._extract_representative_function(example.code, max_lines)
        else:
            code = example.code
        
        return f"""
### Example: {example.name}
**Category:** {example.category.value}
**Description:** {example.description}
**Key APIs:** {', '.join(example.apis_used[:5])}

```cpp
{code}
```
"""
    
    def _extract_representative_function(self, code: str, max_lines: int) -> str:
        """Extract a representative function from long code."""
        # Find all function definitions
        func_pattern = re.compile(
            r'(/\*[\s\S]*?\*/\s*)?(int|void|tag_t|bool|EPM_decision_t)\s+\w+\s*\([^)]*\)\s*\{',
            re.MULTILINE
        )
        
        matches = list(func_pattern.finditer(code))
        
        if not matches:
            # Just return first max_lines
            return '\n'.join(code.split('\n')[:max_lines])
        
        # Find function with reasonable length
        for match in matches:
            start = match.start()
            # Find matching closing brace
            brace_count = 0
            end = start
            in_function = False
            
            for i, char in enumerate(code[start:], start):
                if char == '{':
                    brace_count += 1
                    in_function = True
                elif char == '}':
                    brace_count -= 1
                    if in_function and brace_count == 0:
                        end = i + 1
                        break
            
            func_code = code[start:end]
            if func_code.count('\n') <= max_lines:
                return func_code
        
        # Return first function even if long
        if matches:
            return code[matches[0].start():].split('\n')[:max_lines]
        
        return '\n'.join(code.split('\n')[:max_lines])
    
    def refresh_examples(self) -> None:
        """Refresh examples from disk."""
        self.examples.clear()
        self._structural_patterns.clear()
        self._load_examples()
    
    def add_example_dynamically(
        self,
        name: str,
        code: str,
        category: ExampleCategory,
        description: str = "",
        tags: Optional[List[str]] = None
    ) -> None:
        """
        Add an example dynamically without saving to disk.
        
        Useful for testing or runtime additions.
        """
        apis_used = list(set(self.ITK_API_PATTERN.findall(code)))
        func_matches = self.FUNCTION_PATTERN.findall(code)
        function_signatures = [f"{ret} {name}(...)" for ret, name in func_matches]
        patterns = self._detect_patterns(code)
        
        example = CodeExample(
            name=name,
            category=category,
            code=code,
            file_path="<dynamic>",
            description=description,
            tags=tags or self._auto_generate_tags(code, category),
            function_signatures=function_signatures,
            apis_used=apis_used,
            patterns=patterns
        )
        
        self.examples[name] = example


# Convenience function for quick access
def create_examples_manager(examples_dir: str) -> FewShotExamplesManager:
    """
    Create a FewShotExamplesManager with the given directory.
    
    Args:
        examples_dir: Path to the directory containing ITK code examples
        
    Returns:
        Configured FewShotExamplesManager instance
    """
    return FewShotExamplesManager(examples_dir)
