 
"""
Context Builder Agent - Builds comprehensive context for code generation.
"""

from typing import List, Optional, Set, Dict
from collections import defaultdict

from ..config import AgentConfig
from ..database import ITKDatabase
from ..models import (
    StructuredIntent, ScoredAPI, ITKApi, ContextPackage,
    CodePattern, IntentType
)
from .base_agent import BaseAgent, LLMInterface


# LLM prompt for determining API dependencies and sequence
CONTEXT_BUILDER_PROMPT = """You are building execution context for Teamcenter ITK operations.

Given selected APIs and user intent, determine:
1. The correct API call sequence
2. Required supporting APIs (prerequisites)
3. Cleanup steps needed

ITK RULES:
- AOM_refresh(obj, TRUE) must be called before modifying an object (locks it)
- AOM_save must be called to persist changes
- AOM_refresh(obj, FALSE) should be called after save to unlock
- Bulk operations (AOM_bulk_*) don't need individual refresh/save
- Memory allocated by ITK (char**, tag_t**) must be freed with MEM_free
- Always check return values with ITK_ok

SELECTED APIs:
{apis}

USER INTENT:
{intent}

OUTPUT FORMAT (JSON only):
{{
  "call_sequence": ["API1", "API2", "API3"],
  "supporting_apis": ["AOM_refresh"],
  "prerequisites": ["Lock object before modification"],
  "cleanup_required": ["Free allocated memory with MEM_free"]
}}"""


class ContextBuilderAgent(BaseAgent):
    """
    Agent responsible for building comprehensive context for code generation.
    
    Responsibilities:
    - Fetch full API details
    - Identify supporting/dependent APIs
    - Determine correct API call sequence
    - Identify headers needed
    - Build cleanup requirements
    """
    
    def __init__(
        self,
        config: AgentConfig,
        database: ITKDatabase,
        llm: Optional[LLMInterface] = None
    ):
        super().__init__(config, llm)
        self.database = database
        
        # Known API dependencies
        self._dependencies = {
            # Modify operations need lock first (aom.h)
            "AOM_save": ["AOM_refresh"],
            "AOM_set_ownership": ["AOM_refresh", "AOM_save"],
            "AOM_freeze": ["AOM_refresh", "AOM_save"],
            "AOM_unfreeze": ["AOM_refresh", "AOM_save"],
            
            # Delete operations (aom.h)
            "AOM_delete": ["AOM_refresh"],
            "AOM_delete_with_extensions": ["AOM_refresh"],
            
            # Bulk operations are self-contained (aom.h)
            "AOM_bulk_save_instances": [],
            "AOM_bulk_delete_instances": [],
            
            # Property modification APIs (aom_prop.h) - CROSS-HEADER DEPENDENCIES
            # These require AOM_refresh for locking and AOM_save for persisting
            "AOM_set_value_string": ["AOM_refresh", "AOM_save"],
            "AOM_set_value_strings": ["AOM_refresh", "AOM_save"],
            "AOM_set_value_int": ["AOM_refresh", "AOM_save"],
            "AOM_set_value_ints": ["AOM_refresh", "AOM_save"],
            "AOM_set_value_double": ["AOM_refresh", "AOM_save"],
            "AOM_set_value_doubles": ["AOM_refresh", "AOM_save"],
            "AOM_set_value_char": ["AOM_refresh", "AOM_save"],
            "AOM_set_value_chars": ["AOM_refresh", "AOM_save"],
            "AOM_set_value_tag": ["AOM_refresh", "AOM_save"],
            "AOM_set_value_tags": ["AOM_refresh", "AOM_save"],
            "AOM_set_value_logical": ["AOM_refresh", "AOM_save"],
            "AOM_set_value_logicals": ["AOM_refresh", "AOM_save"],
            "AOM_set_value_date": ["AOM_refresh", "AOM_save"],
            "AOM_set_value_dates": ["AOM_refresh", "AOM_save"],
            "AOM_UIF_set_value": ["AOM_refresh", "AOM_save"],
            "AOM_UIF_set_values": ["AOM_refresh", "AOM_save"],
            
            # Property read APIs (aom_prop.h) - no lock needed for read-only
            "AOM_ask_value_string": [],
            "AOM_ask_value_strings": [],
            "AOM_ask_value_int": [],
            "AOM_ask_value_ints": [],
            "AOM_ask_value_double": [],
            "AOM_ask_value_doubles": [],
            "AOM_ask_value_char": [],
            "AOM_ask_value_chars": [],
            "AOM_ask_value_tag": [],
            "AOM_ask_value_tags": [],
            "AOM_ask_value_logical": [],
            "AOM_ask_value_logicals": [],
            "AOM_ask_value_date": [],
            "AOM_ask_value_dates": [],
            "AOM_UIF_ask_value": [],
            "AOM_UIF_ask_values": [],
        }
        
        # Header file mapping
        self._header_map = {
            "TCCORE": "tccore/aom.h",
            "AOM": "tccore/aom.h",
            "AOM_PROP": "tccore/aom_prop.h",
            "ITEM": "tccore/item.h",
            "BOM": "bom/bom.h",
            "FL": "tc/folder.h",
            "PROP": "property/propdesc.h",
            "SA": "sa/sa.h",
            "EPM": "epm/epm.h",
            "PS": "ps/ps.h",
            "AE": "ae/ae.h",
        }
        
        # Common includes for all ITK code
        self._common_headers = [
            "tc/tc.h",
            "tc/emh.h"
        ]
    
    @property
    def name(self) -> str:
        return "ContextBuilderAgent"
    
    def process(
        self,
        scored_apis: List[ScoredAPI],
        intent: StructuredIntent
    ) -> ContextPackage:
        """
        Build context package from scored APIs and intent.
        
        Args:
            scored_apis: Ranked APIs from APIFinderAgent
            intent: Structured intent from IntentAgent
            
        Returns:
            ContextPackage with all information for code generation
        """
        self.log_info(f"Building context for {len(scored_apis)} APIs")
        
        context = ContextPackage()
        context.user_query = intent.raw_query
        context.intent = intent
        
        # Extract primary APIs (top scoring, most relevant)
        context.primary_apis = [sa.api for sa in scored_apis[:3]]
        
        # Find supporting APIs (dependencies)
        supporting_set: Set[str] = set()
        for api in context.primary_apis:
            deps = self._get_dependencies(api)
            supporting_set.update(deps)
        
        # Remove primary APIs from supporting set
        primary_names = {api.name for api in context.primary_apis}
        supporting_set -= primary_names
        
        # Fetch supporting API details
        for api_name in supporting_set:
            api = self.database.get_api_by_name(api_name)
            if api:
                context.supporting_apis.append(api)
        
        # Determine call sequence
        context.call_sequence = self._determine_call_sequence(
            context.primary_apis,
            context.supporting_apis,
            intent
        )
        
        # Determine headers needed
        context.headers_needed = self._determine_headers(
            context.primary_apis + context.supporting_apis
        )
        
        # Determine prerequisites
        context.prerequisites = self._determine_prerequisites(
            context.primary_apis,
            intent
        )
        
        # Determine cleanup requirements
        context.cleanup_required = self._determine_cleanup(
            context.primary_apis
        )
        
        # Extract constraints from APIs
        for api in context.primary_apis:
            context.constraints.extend(api.constraints)
            context.constraints.extend(api.notes)
        
        # Remove duplicates from constraints
        context.constraints = list(set(context.constraints))
        
        # Find matching code pattern (if available)
        api_names = [api.name for api in context.primary_apis]
        context.code_pattern = self.database.find_pattern_by_apis(api_names)
        
        # Use LLM for complex context building if needed
        if self._needs_llm_context(context, intent):
            self.log_debug("Using LLM for context enhancement")
            context = self._enhance_with_llm(context, intent)
        
        self.log_info(f"Context built: {len(context.call_sequence)} APIs in sequence")
        
        return context
    
    def _get_dependencies(self, api: ITKApi) -> List[str]:
        """Get known dependencies for an API."""
        # Check explicit dependencies
        if api.name in self._dependencies:
            return self._dependencies[api.name]
        
        # Infer dependencies from API type
        deps = []
        api_name_lower = api.name.lower()
        
        # Property set operations from aom_prop.h need lock AND save
        if "set_value" in api_name_lower or "uif_set" in api_name_lower:
            if "bulk" not in api_name_lower:
                deps.append("AOM_refresh")
                deps.append("AOM_save")
        # Other modify operations typically need lock
        elif any(op in api_name_lower for op in ["set", "save", "modify", "update"]):
            if "bulk" not in api_name_lower:
                deps.append("AOM_refresh")
        
        return deps
    
    def _determine_call_sequence(
        self,
        primary_apis: List[ITKApi],
        supporting_apis: List[ITKApi],
        intent: StructuredIntent
    ) -> List[str]:
        """
        Determine the correct order to call APIs.
        """
        sequence = []
        api_set = {api.name for api in primary_apis + supporting_apis}
        
        # Standard ITK sequence:
        # 1. Initialize/Lock
        # 2. Operations
        # 3. Save (if modifying)
        # 4. Cleanup/Unlock
        
        # Check for bulk operations (self-contained)
        bulk_apis = [api for api in primary_apis if "bulk" in api.name.lower()]
        if bulk_apis:
            # Bulk operations don't need refresh/save wrapper
            return [api.name for api in bulk_apis]
        
        # Check if we need AOM_refresh for locking
        needs_lock = any(
            op in intent.operations
            for op in ["save", "modify", "update", "set", "delete"]
        )
        
        if needs_lock and "AOM_refresh" in api_set:
            sequence.append("AOM_refresh")  # Lock with TRUE
        
        # Add primary operations
        for api in primary_apis:
            if api.name != "AOM_refresh" and api.name != "AOM_save":
                if api.name not in sequence:
                    sequence.append(api.name)
        
        # Add save if needed
        if "save" in intent.operations and "AOM_save" in api_set:
            sequence.append("AOM_save")
        
        # Add unlock at end
        if needs_lock and "AOM_refresh" in api_set:
            sequence.append("AOM_refresh")  # Unlock with FALSE
        
        return sequence
    
    def _determine_headers(self, apis: List[ITKApi]) -> List[str]:
        """Determine all headers needed."""
        headers = set(self._common_headers)
        
        for api in apis:
            # Use header from API metadata
            if api.header_file:
                # Normalize header path
                header = api.header_file
                if not header.endswith(".h"):
                    header = f"{header}.h"
                
                # Add module prefix if needed
                if "/" not in header:
                    module_prefix = api.module.lower()
                    if module_prefix in ["tccore", "aom", "aom_prop"]:
                        header = f"tccore/{header}"
                    else:
                        header = f"{module_prefix}/{header}"
                
                headers.add(header)
            else:
                # Infer from module - check longer prefixes first
                api_name_upper = api.name.upper()
                prefix = None
                
                # Check compound prefixes first (e.g., AOM_PROP_)
                if api_name_upper.startswith("AOM_PROP_"):
                    prefix = "AOM_PROP"
                else:
                    # Fall back to first segment
                    prefix = api.name.split("_")[0].upper()
                
                if prefix in self._header_map:
                    headers.add(self._header_map[prefix])
        
        return sorted(list(headers))
    
    def _determine_prerequisites(
        self,
        apis: List[ITKApi],
        intent: StructuredIntent
    ) -> List[str]:
        """Determine prerequisites for the operation."""
        prereqs = []
        
        # Check operation types
        if any(op in intent.operations for op in ["save", "modify", "delete"]):
            prereqs.append("Object must be loaded in memory")
            prereqs.append("User must have appropriate access rights")
        
        if "delete" in intent.operations:
            prereqs.append("Object cannot be referenced by other objects")
        
        if "bulk" in intent.operations:
            prereqs.append("All objects must be valid and loaded")
        
        # Add API-specific prerequisites from constraints
        for api in apis:
            for constraint in api.constraints:
                if constraint and constraint not in prereqs:
                    prereqs.append(constraint)
        
        return prereqs
    
    def _determine_cleanup(self, apis: List[ITKApi]) -> List[str]:
        """Determine cleanup requirements."""
        cleanup = []
        
        for api in apis:
            # Check for output parameters that need freeing
            for param in api.parameters:
                if param.direction in ["O", "OF"]:
                    if param.type and "**" in (param.type or ""):
                        cleanup.append(
                            f"Free {param.name} with MEM_free"
                        )
        
        # Common cleanup
        cleanup.append("Release all locks with AOM_refresh(obj, FALSE)")
        
        return list(set(cleanup))
    
    def _needs_llm_context(
        self,
        context: ContextPackage,
        intent: StructuredIntent
    ) -> bool:
        """Determine if LLM enhancement is needed."""
        # Complex queries might need LLM
        if len(intent.raw_query.split()) > 15:
            return True
        
        # Multiple primary APIs might need sequencing help
        if len(context.primary_apis) > 2:
            return True
        
        # Task completion with no pattern match
        if intent.intent_type == IntentType.TASK_COMPLETION and not context.code_pattern:
            return True
        
        return False
    
    def _enhance_with_llm(
        self,
        context: ContextPackage,
        intent: StructuredIntent
    ) -> ContextPackage:
        """
        Use LLM to enhance context with better sequencing and dependencies.
        """
        try:
            # Prepare API summary for LLM
            api_summary = "\n".join([
                f"- {api.name}: {api.description[:150]}..."
                for api in context.primary_apis + context.supporting_apis
            ])
            
            # Prepare intent summary
            intent_summary = f"""
Operations: {', '.join(intent.operations)}
Object Types: {', '.join(intent.object_types)}
Constraints: {', '.join(intent.constraints)}
Query: {intent.raw_query}
"""
            
            prompt = CONTEXT_BUILDER_PROMPT.format(
                apis=api_summary,
                intent=intent_summary
            )
            
            response = self.llm.generate_json(
                "You are an ITK code architecture expert.",
                prompt,
                temperature=0.0
            )
            
            if response:
                # Update call sequence if LLM provided one
                if "call_sequence" in response:
                    llm_sequence = response["call_sequence"]
                    # Validate APIs exist
                    valid_apis = {api.name for api in context.primary_apis + context.supporting_apis}
                    valid_sequence = [name for name in llm_sequence if name in valid_apis or name == "AOM_refresh"]
                    if valid_sequence:
                        context.call_sequence = valid_sequence
                
                # Add any new prerequisites
                if "prerequisites" in response:
                    for prereq in response["prerequisites"]:
                        if prereq not in context.prerequisites:
                            context.prerequisites.append(prereq)
                
                # Add any new cleanup
                if "cleanup_required" in response:
                    for cleanup in response["cleanup_required"]:
                        if cleanup not in context.cleanup_required:
                            context.cleanup_required.append(cleanup)
                
                # Add supporting APIs if mentioned
                if "supporting_apis" in response:
                    for api_name in response["supporting_apis"]:
                        if not any(api.name == api_name for api in context.supporting_apis):
                            api = self.database.get_api_by_name(api_name)
                            if api:
                                context.supporting_apis.append(api)
                
        except Exception as e:
            self.log_error(f"LLM context enhancement failed: {e}")
        
        return context
