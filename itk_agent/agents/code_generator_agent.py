 
"""
Code Generator Agent - Generates ITK C/C++ skeleton code (CDEs).

CRITICAL: This agent generates ONLY C/C++ code, never Python/Java/pseudocode.
It uses ONLY APIs from the provided context, never hallucinating new APIs.

This agent uses FEW-SHOT PROMPTING with real ITK code examples to ensure
generated code follows consistent patterns and structure.
"""

from typing import Optional, List
import re
import os

from ..config import AgentConfig
from ..models import ContextPackage, GeneratedCode, ITKApi, IntentType
from .base_agent import BaseAgent, LLMInterface
from ..few_shot_examples import (
    FewShotExamplesManager, 
    ExampleCategory,
    CodeExample,
    FewShotPrompt
)


# Default examples directory - configurable
DEFAULT_EXAMPLES_DIR = r"C:\Users\saffal.bhat.s\Desktop\ITK\examples\Sample ITK Codes"


# Few-shot system prompt template
FEW_SHOT_SYSTEM_PROMPT = """You are an expert Teamcenter ITK C/C++ code generator. Your task is to generate production-quality ITK code that follows the exact patterns and structure shown in the reference examples.

CRITICAL RULES:
1. Generate ONLY C/C++ code - NEVER Python, Java, JavaScript, or pseudocode
2. Use ONLY the ITK APIs provided in the context - NEVER invent or hallucinate APIs
3. Follow the EXACT coding patterns from the examples (error handling, memory management, logging)
4. Match the structural style of the examples (function headers, comments, indentation)
5. Use proper Teamcenter types: tag_t, logical, date_t, int
6. Function must return int (ITK error code) or EPM_decision_t for rule handlers

{structural_guidelines}

{pattern_context}
"""


# Few-shot code generation prompt template
FEW_SHOT_CODE_PROMPT = """
=== REFERENCE EXAMPLES ===
Study these examples carefully. Your generated code MUST follow the same patterns:

{examples}

=== END OF EXAMPLES ===

Now generate code for the following request:

USER REQUEST: {user_query}

AVAILABLE APIs (use ONLY these):
{primary_apis}

SUPPORTING APIs:
{supporting_apis}

REQUIRED HEADERS:
{headers}

CALL SEQUENCE:
{call_sequence}

PREREQUISITES:
{prerequisites}

CLEANUP REQUIRED:
{cleanup}

CONSTRAINTS:
{constraints}

Generate the complete C/C++ code following the EXACT patterns from the examples above.
Include:
- Proper header includes (matching example style)
- Function documentation (matching example style)
- Error handling (KION_ITK_CALL or CHECK_FAIL as shown in examples)
- Memory management (MEM_free for allocated memory)
- Logging (TC_write_syslog at entry/exit points)
- Clean variable declarations at the top of functions
"""


# Fallback prompt when no examples are available
FALLBACK_CODE_PROMPT = """You are an expert Teamcenter ITK C/C++ code generator. Generate ONLY valid ITK C/C++ skeleton code (CDE - Custom Development Environment).

ABSOLUTE RULES:
1. Generate ONLY C/C++ code - NEVER Python, Java, JavaScript, or pseudocode
2. Use ONLY the ITK APIs provided in the context
3. ALWAYS check return values with CHECK_FAIL macro or if (ifail != ITK_ok)
4. ALWAYS include proper header files
5. ALWAYS add MEM_free for memory allocated by ITK
6. Add clear comments explaining each step
7. Use proper Teamcenter types: tag_t, logical, date_t, int
8. Function must return int (ITK error code)

CONTEXT PROVIDED:
Headers: {headers}
Primary APIs: {primary_apis}
Supporting APIs: {supporting_apis}
Call Sequence: {call_sequence}
Prerequisites: {prerequisites}
Cleanup Required: {cleanup}
Constraints: {constraints}

USER REQUEST: {user_query}

Generate the complete C/C++ skeleton code with proper error handling and comments."""


class CodeGeneratorAgent(BaseAgent):
    """
    Agent responsible for generating ITK C/C++ skeleton code using few-shot prompting.
    
    Key guarantees:
    - ONLY generates C/C++ code
    - ONLY uses APIs from provided context
    - ALWAYS includes error handling
    - ALWAYS includes memory cleanup
    - Follows patterns from real ITK code examples
    """
    
    def __init__(
        self, 
        config: AgentConfig, 
        llm: Optional[LLMInterface] = None,
        examples_dir: Optional[str] = None
    ):
        """
        Initialize the code generator agent.
        
        Args:
            config: Agent configuration
            llm: LLM interface for generation
            examples_dir: Directory containing ITK code examples for few-shot prompting.
                         If None, uses DEFAULT_EXAMPLES_DIR.
        """
        super().__init__(config, llm)
        
        # Initialize few-shot examples manager
        self.examples_dir = examples_dir or DEFAULT_EXAMPLES_DIR
        self._examples_manager: Optional[FewShotExamplesManager] = None
        self._init_examples_manager()
    
    def _init_examples_manager(self) -> None:
        """Initialize the examples manager, handling missing directory gracefully."""
        try:
            if os.path.exists(self.examples_dir):
                self._examples_manager = FewShotExamplesManager(self.examples_dir)
                example_count = len(self._examples_manager.examples)
                self.log_info(f"Loaded {example_count} examples from {self.examples_dir}")
            else:
                self.log_warning(f"Examples directory not found: {self.examples_dir}")
                self._examples_manager = None
        except Exception as e:
            self.log_error(f"Failed to initialize examples manager: {e}")
            self._examples_manager = None
    
    def refresh_examples(self) -> None:
        """Refresh examples from disk. Call this after adding new example files."""
        if self._examples_manager:
            self._examples_manager.refresh_examples()
            self.log_info("Examples refreshed successfully")
        else:
            self._init_examples_manager()
    
    def set_examples_directory(self, examples_dir: str) -> None:
        """
        Change the examples directory and reload examples.
        
        Args:
            examples_dir: New path to the examples directory
        """
        self.examples_dir = examples_dir
        self._init_examples_manager()
    
    @property
    def name(self) -> str:
        return "CodeGeneratorAgent"
    
    @property
    def available_examples(self) -> List[str]:
        """Get list of available example names."""
        if self._examples_manager:
            return list(self._examples_manager.examples.keys())
        return []
    
    def process(self, context: ContextPackage) -> GeneratedCode:
        """
        Generate ITK C/C++ code from context package using few-shot prompting.
        
        Args:
            context: Complete context from ContextBuilderAgent
            
        Returns:
            GeneratedCode with C/C++ skeleton code following example patterns
        """
        self.log_info("Generating ITK C/C++ code with few-shot prompting")
        
        # Determine function name from intent
        function_name = self._generate_function_name(context)
        
        # Determine example category from intent
        category_hint = self._determine_category_from_intent(context)
        
        # Get intent keywords for example matching
        intent_keywords = self._extract_intent_keywords(context)
        
        # Generate code using few-shot prompting
        if self._examples_manager and self._examples_manager.examples:
            self.log_debug("Using few-shot prompting with examples")
            code = self._generate_with_few_shot(
                context, function_name, intent_keywords, category_hint
            )
        elif self._can_use_template(context):
            self.log_debug("Using template-based generation (no examples available)")
            code = self._generate_from_template(context, function_name)
        else:
            self.log_debug("Using LLM-based generation without examples")
            code = self._generate_with_llm_fallback(context, function_name)
        
        # Validate generated code
        code = self._validate_and_fix(code, context)
        
        # Build explanation
        explanation = self._build_explanation(context)
        
        # Extract warnings
        warnings = self._extract_warnings(context)
        
        result = GeneratedCode(
            code=code,
            explanation=explanation,
            apis_used=context.call_sequence,
            headers=context.headers_needed,
            function_name=function_name,
            warnings=warnings
        )
        
        self.log_info(f"Generated {len(code)} chars of code")
        
        return result
    
    def _determine_category_from_intent(
        self, 
        context: ContextPackage
    ) -> Optional[ExampleCategory]:
        """Determine the best example category based on user intent."""
        if not context.intent:
            return None
        
        intent = context.intent
        operations = intent.operations if intent.operations else []
        
        # Map operations to categories
        operation_text = " ".join(operations).lower()
        
        if any(kw in operation_text for kw in ["action", "handler", "epm"]):
            return ExampleCategory.ACTION_HANDLER
        if any(kw in operation_text for kw in ["rule", "validate", "check"]):
            return ExampleCategory.RULE_HANDLER
        if any(kw in operation_text for kw in ["workflow", "process"]):
            return ExampleCategory.WORKFLOW
        if any(kw in operation_text for kw in ["bom", "structure", "ps_"]):
            return ExampleCategory.BOM_OPERATION
        if any(kw in operation_text for kw in ["query", "search", "find"]):
            return ExampleCategory.QUERY_OPERATION
        if any(kw in operation_text for kw in ["item", "revision"]):
            return ExampleCategory.ITEM_OPERATION
        if any(kw in operation_text for kw in ["property", "attribute", "value"]):
            return ExampleCategory.PROPERTY_OPERATION
        if any(kw in operation_text for kw in ["relation", "grm"]):
            return ExampleCategory.RELATION_OPERATION
        
        return ExampleCategory.GENERAL
    
    def _extract_intent_keywords(self, context: ContextPackage) -> List[str]:
        """Extract keywords from context for example matching."""
        keywords = []
        
        if context.intent:
            keywords.extend(context.intent.operations or [])
            keywords.extend(context.intent.object_types or [])
            keywords.extend(context.intent.constraints or [])
        
        # Add API prefixes
        for api in context.primary_apis:
            prefix = api.name.split('_')[0] if '_' in api.name else api.name
            keywords.append(prefix)
        
        # Add from user query
        query_words = context.user_query.lower().split()
        important_words = [
            w for w in query_words 
            if len(w) > 3 and w not in ['that', 'this', 'with', 'from', 'will']
        ]
        keywords.extend(important_words[:5])
        
        return list(set(keywords))
    
    def _generate_with_few_shot(
        self,
        context: ContextPackage,
        function_name: str,
        intent_keywords: List[str],
        category_hint: Optional[ExampleCategory]
    ) -> str:
        """Generate code using few-shot prompting with examples."""
        
        # Get required APIs for better example matching
        required_apis = [api.name.split('_')[0] for api in context.primary_apis]
        
        # Build few-shot prompt
        few_shot_prompt = self._examples_manager.build_few_shot_prompt(
            intent_keywords=intent_keywords,
            category_hint=category_hint,
            required_apis=required_apis,
            max_examples=2  # Use 2 examples for balance
        )
        
        # Format examples for the prompt
        formatted_examples = "\n".join([
            self._examples_manager.format_example_for_prompt(ex, max_lines=80)
            for ex in few_shot_prompt.examples
        ])
        
        # Build structural guidelines string
        guidelines_str = "\n".join([
            f"- {g}" for g in few_shot_prompt.structural_guidelines
        ])
        
        # Prepare API information
        primary_apis_info = "\n".join([
            f"- {api.name}: {api.prototype}\n  Description: {api.description[:200] if api.description else 'N/A'}"
            for api in context.primary_apis
        ])
        
        supporting_apis_info = "\n".join([
            f"- {api.name}: {api.prototype}"
            for api in context.supporting_apis
        ])
        
        # Build system prompt
        system_prompt = FEW_SHOT_SYSTEM_PROMPT.format(
            structural_guidelines=f"STRUCTURAL GUIDELINES:\n{guidelines_str}" if guidelines_str else "",
            pattern_context=few_shot_prompt.system_context
        )
        
        # Build user prompt with examples
        user_prompt = FEW_SHOT_CODE_PROMPT.format(
            examples=formatted_examples if formatted_examples.strip() else "No examples available",
            user_query=context.user_query,
            headers=", ".join(context.headers_needed),
            primary_apis=primary_apis_info or "None specified",
            supporting_apis=supporting_apis_info or "None",
            call_sequence=" -> ".join(context.call_sequence) if context.call_sequence else "Determine from APIs",
            prerequisites="\n".join(context.prerequisites) if context.prerequisites else "None",
            cleanup="\n".join(context.cleanup_required) if context.cleanup_required else "Free allocated memory with MEM_free",
            constraints="\n".join(context.constraints) if context.constraints else "None"
        )
        
        try:
            response = self.llm.generate(
                system_prompt,
                user_prompt,
                temperature=0.1  # Low temperature for consistent output
            )
            
            # Extract code from response
            code = self._extract_code_from_response(response)
            
            # Log which examples were used
            example_names = [ex.name for ex in few_shot_prompt.examples]
            self.log_debug(f"Used examples: {example_names}")
            
            return code
            
        except Exception as e:
            self.log_error(f"Few-shot generation failed: {e}")
            # Fall back to template
            return self._generate_from_template(context, function_name)
    
    def _generate_with_llm_fallback(
        self,
        context: ContextPackage,
        function_name: str
    ) -> str:
        """Generate code using LLM without examples (fallback)."""
        
        # Prepare API information
        primary_apis_info = "\n".join([
            f"- {api.name}: {api.prototype}\n  Description: {api.description[:200] if api.description else 'N/A'}"
            for api in context.primary_apis
        ])
        
        supporting_apis_info = "\n".join([
            f"- {api.name}: {api.prototype}"
            for api in context.supporting_apis
        ])
        
        prompt = FALLBACK_CODE_PROMPT.format(
            headers=", ".join(context.headers_needed),
            primary_apis=primary_apis_info or "None specified",
            supporting_apis=supporting_apis_info or "None",
            call_sequence=" -> ".join(context.call_sequence) if context.call_sequence else "Determine from APIs",
            prerequisites="\n".join(context.prerequisites) if context.prerequisites else "None",
            cleanup="\n".join(context.cleanup_required) if context.cleanup_required else "Free allocated memory",
            constraints="\n".join(context.constraints) if context.constraints else "None",
            user_query=context.user_query
        )
        
        try:
            response = self.llm.generate(
                "You are an expert ITK C/C++ developer. Generate only valid C/C++ code.",
                prompt,
                temperature=0.1
            )
            
            return self._extract_code_from_response(response)
            
        except Exception as e:
            self.log_error(f"LLM code generation failed: {e}")
            return self._generate_empty_template(function_name)
    
    def _generate_function_name(self, context: ContextPackage) -> str:
        """Generate a descriptive function name."""
        intent = context.intent
        
        if not intent:
            return "itk_operation"
        
        parts = []
        
        # Add primary operation
        if intent.operations:
            parts.append(intent.operations[0])
        
        # Add object type
        if intent.object_types:
            parts.append(intent.object_types[0])
        else:
            parts.append("object")
        
        # Add bulk indicator
        if "bulk" in intent.operations or "bulk_operation" in intent.constraints:
            parts.insert(0, "bulk")
        
        # Join with underscores
        name = "_".join(parts)
        
        # Ensure valid C identifier
        name = re.sub(r'[^a-zA-Z0-9_]', '_', name)
        name = re.sub(r'_+', '_', name)
        name = name.strip('_')
        
        return name or "itk_operation"
    
    def _can_use_template(self, context: ContextPackage) -> bool:
        """Check if we can use template-based generation."""
        # Use templates for common patterns
        if context.code_pattern:
            return True
        
        # Use templates for simple single-API operations
        if len(context.primary_apis) == 1:
            return True
        
        # Use templates for known bulk operations
        api_names = [api.name for api in context.primary_apis]
        bulk_apis = ["AOM_bulk_save_instances", "AOM_bulk_delete_instances"]
        if any(name in bulk_apis for name in api_names):
            return True
        
        return False
    
    def _generate_from_template(
        self,
        context: ContextPackage,
        function_name: str
    ) -> str:
        """Generate code using templates for common patterns."""
        
        # Check for code pattern
        if context.code_pattern:
            return self._apply_code_pattern(context, function_name)
        
        # Get primary API
        if not context.primary_apis:
            return self._generate_empty_template(function_name)
        
        primary_api = context.primary_apis[0]
        
        # Check for bulk operations
        if "bulk" in primary_api.name.lower():
            return self._generate_bulk_template(context, function_name, primary_api)
        
        # Check for simple ask/get operations
        if any(op in primary_api.name.lower() for op in ["ask", "get", "is_"]):
            return self._generate_query_template(context, function_name, primary_api)
        
        # Default: modify operation template
        return self._generate_modify_template(context, function_name, primary_api)
    
    def _generate_bulk_template(
        self,
        context: ContextPackage,
        function_name: str,
        api: ITKApi
    ) -> str:
        """Generate template for bulk operations."""
        
        headers = "\n".join([f'#include <{h}>' for h in context.headers_needed])
        
        # Determine if we need error array
        has_error_output = any(
            "error" in p.name.lower() or "ifail" in p.name.lower() or "status" in p.name.lower()
            for p in api.parameters if p.direction in ["O", "OF"]
        )
        
        error_handling = ""
        cleanup_code = ""
        
        if has_error_output:
            error_handling = """
    // Check individual results
    for (int i = 0; i < n_objects; i++)
    {
        if (error_codes[i] != ITK_ok)
        {
            // Log failure for object at index i
            EMH_store_error_s1(EMH_severity_warning, error_codes[i], 
                              "Operation failed for object");
        }
    }"""
            cleanup_code = """
    // Free error array
    if (error_codes != NULL)
    {
        MEM_free(error_codes);
        error_codes = NULL;
    }"""
        
        return f'''
// Purpose: {context.user_query}

{headers}
#include <tc/tc_util.h>

#define CHECK_FAIL if (ifail != ITK_ok) goto cleanup

/**
 * @brief Performs bulk operation on multiple objects
 * @param n_objects Number of objects to process
 * @param objects Array of object tags
 * @return ITK_ok on success, error code on failure
 */
int {function_name}(int n_objects, tag_t* objects)
{{
    int ifail = ITK_ok;
    int* error_codes = NULL;
    
    // Validate input
    if (n_objects <= 0 || objects == NULL)
    {{
        return ITK_internal_error;
    }}
    
    // Perform bulk operation
    ifail = {api.name}(n_objects, objects, &error_codes);
    
    if (ifail != ITK_ok)
    {{
        EMH_store_error_s1(EMH_severity_error, ifail, "Bulk operation failed");
        goto cleanup;
    }}
{error_handling}

cleanup:
{cleanup_code}
    
    return ifail;
}}
'''
    
    def _generate_query_template(
        self,
        context: ContextPackage,
        function_name: str,
        api: ITKApi
    ) -> str:
        """Generate template for query/ask operations."""
        
        headers = "\n".join([f'#include <{h}>' for h in context.headers_needed])
        
        # Determine output type
        output_param = next(
            (p for p in api.parameters if p.direction in ["O", "OF"]),
            None
        )
        
        output_decl = ""
        output_free = ""
        
        if output_param:
            if "char" in (output_param.type or ""):
                output_decl = f"    char* {output_param.name} = NULL;"
                output_free = f'''
    // Free output string
    if ({output_param.name} != NULL)
    {{
        MEM_free({output_param.name});
    }}'''
            elif "tag" in (output_param.type or "").lower():
                output_decl = f"    tag_t {output_param.name} = NULLTAG;"
            else:
                output_decl = f"    // Output: {output_param.name}"
        
        return f'''
// Purpose: {context.user_query}

{headers}

#define CHECK_FAIL if (ifail != ITK_ok) return ifail

/**
 * @brief Query object information
 * @param object_tag Tag of the object to query
 * @return ITK_ok on success, error code on failure
 */
int {function_name}(tag_t object_tag)
{{
    int ifail = ITK_ok;
{output_decl}
    
    // Validate input
    if (object_tag == NULLTAG)
    {{
        return CXPOM_invalid_tag;
    }}
    
    // Query object
    ifail = {api.name}(object_tag, &{output_param.name if output_param else "result"});
    CHECK_FAIL;
    
    // Process result
    // TODO: Add your processing logic here
{output_free}
    
    return ifail;
}}
'''
    
    def _generate_modify_template(
        self,
        context: ContextPackage,
        function_name: str,
        api: ITKApi
    ) -> str:
        """Generate template for modify operations."""
        
        headers = "\n".join([f'#include <{h}>' for h in context.headers_needed])
        
        # Determine if we need lock/unlock
        needs_lock = any(
            op in (context.intent.operations if context.intent else [])
            for op in ["save", "modify", "set", "update"]
        )
        
        lock_code = ""
        unlock_code = ""
        
        if needs_lock:
            lock_code = """
    // Lock object for modification
    ifail = AOM_refresh(object_tag, TRUE);
    CHECK_FAIL;
"""
            unlock_code = """
    // Unlock object
    AOM_refresh(object_tag, FALSE);
"""
        
        return f'''
// Purpose: {context.user_query}

{headers}

#define CHECK_FAIL if (ifail != ITK_ok) goto cleanup

/**
 * @brief Modify object using ITK
 * @param object_tag Tag of the object to modify
 * @return ITK_ok on success, error code on failure
 */
int {function_name}(tag_t object_tag)
{{
    int ifail = ITK_ok;
    
    // Validate input
    if (object_tag == NULLTAG)
    {{
        return CXPOM_invalid_tag;
    }}
{lock_code}
    // Perform modification
    ifail = {api.name}({self._generate_api_call_params(api)});
    CHECK_FAIL;
    
    // Save changes
    ifail = AOM_save(object_tag);
    CHECK_FAIL;

cleanup:
{unlock_code}
    return ifail;
}}
'''
    
    def _generate_api_call_params(self, api: ITKApi) -> str:
        """Generate parameter list for API call."""
        params = []
        
        for param in api.parameters:
            if param.direction == "I":
                params.append(param.name)
            elif param.direction in ["O", "OF"]:
                params.append(f"&{param.name}")
        
        return ", ".join(params) if params else "object_tag"
    
    def _generate_empty_template(self, function_name: str) -> str:
        """Generate empty template when no API is found."""
        return f'''
// Purpose: ITK skeleton code
// Note: No specific API was identified. Please modify as needed.

#include <tc/tc.h>
#include <tc/emh.h>
#include <tccore/aom.h>

#define CHECK_FAIL if (ifail != ITK_ok) return ifail

/**
 * @brief ITK operation skeleton
 * @param object_tag Tag of the object
 * @return ITK_ok on success, error code on failure
 */
int {function_name}(tag_t object_tag)
{{
    int ifail = ITK_ok;
    
    // Validate input
    if (object_tag == NULLTAG)
    {{
        return CXPOM_invalid_tag;
    }}
    
    // TODO: Add your ITK operations here
    
    return ifail;
}}
'''
    
    def _apply_code_pattern(
        self,
        context: ContextPackage,
        function_name: str
    ) -> str:
        """Apply a stored code pattern."""
        
        pattern = context.code_pattern
        headers = "\n".join([f'#include <{h}>' for h in context.headers_needed])
        
        # Replace placeholders in template
        code = pattern.code_template
        code = code.replace("{function_name}", function_name)
        code = code.replace("{purpose}", context.user_query)
        
        return f'''
// Purpose: {context.user_query}
// Pattern: {pattern.pattern_name}

{headers}

#define CHECK_FAIL if (ifail != ITK_ok) goto cleanup

int {function_name}(tag_t object_tag)
{{
    int ifail = ITK_ok;
    
{code}

cleanup:
    return ifail;
}}
'''
    
    def _generate_with_llm(
        self,
        context: ContextPackage,
        function_name: str
    ) -> str:
        """
        Generate code using LLM for complex cases.
        
        Note: This method now delegates to few-shot or fallback generation
        based on example availability.
        """
        if self._examples_manager and self._examples_manager.examples:
            intent_keywords = self._extract_intent_keywords(context)
            category_hint = self._determine_category_from_intent(context)
            return self._generate_with_few_shot(
                context, function_name, intent_keywords, category_hint
            )
        
        return self._generate_with_llm_fallback(context, function_name)
    
    def _extract_code_from_response(self, response: str) -> str:
        """Extract C/C++ code from LLM response."""
        
        # Try to find code block
        patterns = [
            r'```c\s*([\s\S]*?)\s*```',
            r'```cpp\s*([\s\S]*?)\s*```',
            r'```\s*([\s\S]*?)\s*```',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, response)
            if match:
                return match.group(1).strip()
        
        # If no code block, return cleaned response
        # Remove any markdown or explanation
        lines = response.split('\n')
        code_lines = []
        in_code = False
        
        for line in lines:
            if line.strip().startswith('#include') or line.strip().startswith('//'):
                in_code = True
            if in_code:
                code_lines.append(line)
        
        if code_lines:
            return '\n'.join(code_lines)
        
        return response
    
    def _validate_and_fix(self, code: str, context: ContextPackage) -> str:
        """Validate and fix common issues in generated code."""
        
        # Ensure header includes
        for header in context.headers_needed[:3]:  # Top 3 headers
            include_stmt = f'#include <{header}>'
            if include_stmt not in code:
                # Add missing header after first include
                first_include = re.search(r'#include.*\n', code)
                if first_include:
                    code = code[:first_include.end()] + include_stmt + '\n' + code[first_include.end():]
        
        # Ensure error checking macro
        if 'CHECK_FAIL' not in code and 'ITK_ok' not in code:
            # Add CHECK_FAIL macro
            code = code.replace(
                '#include',
                '#define CHECK_FAIL if (ifail != ITK_ok) return ifail\n\n#include',
                1
            )
        
        # Ensure return type is int
        func_match = re.search(r'\b(void)\s+\w+\s*\(', code)
        if func_match:
            code = code.replace(func_match.group(1), 'int')
        
        return code
    
    def _build_explanation(self, context: ContextPackage) -> str:
        """Build explanation of the generated code."""
        
        parts = []
        
        # Explain selected APIs
        if context.primary_apis:
            parts.append("**Selected APIs:**")
            for api in context.primary_apis:
                parts.append(f"- `{api.name}`: {api.description[:150]}...")
        
        # Explain call sequence
        if context.call_sequence:
            parts.append("\n**Call Sequence:**")
            for i, api_name in enumerate(context.call_sequence, 1):
                parts.append(f"{i}. `{api_name}`")
        
        # Important notes
        if context.constraints:
            parts.append("\n**Important Constraints:**")
            for constraint in context.constraints[:3]:
                parts.append(f"- {constraint}")
        
        return "\n".join(parts)
    
    def _extract_warnings(self, context: ContextPackage) -> List[str]:
        """Extract warnings for the user."""
        warnings = []
        
        # Check for deprecated APIs
        for api in context.primary_apis:
            if api.deprecated:
                warnings.append(f"WARNING: {api.name} is deprecated")
        
        # Check for complex memory management
        complex_params = [
            p for api in context.primary_apis
            for p in api.parameters
            if p.direction == "OF" and "**" in (p.type or "")
        ]
        if complex_params:
            warnings.append("Remember to free allocated memory with MEM_free()")
        
        return warnings
