 
"""
Intent Agent - Classifies and parses user intent for ITK queries.
"""

import re
from typing import List, Optional

from ..config import AgentConfig
from ..models import StructuredIntent, IntentType
from .base_agent import BaseAgent, LLMInterface


# Intent classification system prompt
INTENT_SYSTEM_PROMPT = """You are a Teamcenter ITK intent classifier. Your job is to analyze user queries about Teamcenter operations and extract structured intent.

RULES:
1. Output ONLY valid JSON - no explanations, no markdown formatting
2. Extract operation verbs: save, delete, load, refresh, lock, unlock, freeze, create, modify, get, set, ask, unload
3. Identify object types: item, dataset, folder, BOM, revision, object, user, group, form, property
4. Detect module hints from API prefixes: AOM_, ITEM_, BOM_, FL_, PROP_, SA_, EPM_, PS_, AE_
5. Note constraints: bulk, single, with_extensions, without_extensions, partial_errors
6. If user mentions specific API names (e.g., AOM_save, ITEM_create_item), include them in api_names

OUTPUT FORMAT (JSON only):
{
  "intent_type": "API_LOOKUP | TASK_COMPLETION | EXPLANATION | COMPARISON",
  "operations": ["operation1", "operation2"],
  "object_types": ["type1", "type2"],
  "modules": ["MODULE1"],
  "keywords": ["keyword1", "keyword2"],
  "constraints": ["constraint description"],
  "api_names": ["specific_api_name"],
  "confidence": 0.0 to 1.0
}

INTENT TYPES:
- API_LOOKUP: User wants to find specific API(s)
- TASK_COMPLETION: User wants code to accomplish a task
- EXPLANATION: User wants to understand how something works
- COMPARISON: User wants to compare multiple APIs or approaches"""


class IntentAgent(BaseAgent):
    """
    Agent responsible for classifying user intent and extracting structured information.
    
    Uses a combination of:
    1. Rule-based keyword detection (fast, no LLM call)
    2. LLM-based classification (for complex queries)
    """
    
    def __init__(self, config: AgentConfig, llm: Optional[LLMInterface] = None):
        super().__init__(config, llm)
        
        # Pre-compiled patterns for fast rule-based detection
        self._operation_patterns = {
            "save": re.compile(r'\b(save|persist|store|commit|write)\b', re.I),
            "delete": re.compile(r'\b(delete|remove|destroy|erase|clear)\b', re.I),
            "load": re.compile(r'\b(load|read|fetch|retrieve|get|open)\b', re.I),
            "create": re.compile(r'\b(create|new|make|initialize|construct)\b', re.I),
            "modify": re.compile(r'\b(modify|update|change|edit|alter)\b', re.I),
            "lock": re.compile(r'\b(lock|acquire|reserve)\b', re.I),
            "unlock": re.compile(r'\b(unlock|release|free)\b', re.I),
            "refresh": re.compile(r'\b(refresh|reload|sync)\b', re.I),
            "freeze": re.compile(r'\b(freeze|frozen)\b', re.I),
            "unfreeze": re.compile(r'\b(unfreeze|thaw)\b', re.I),
            "bulk": re.compile(r'\b(bulk|batch|multiple|many|mass)\b', re.I),
        }
        
        self._object_patterns = {
            "item": re.compile(r'\b(item|items)\b', re.I),
            "dataset": re.compile(r'\b(dataset|datasets|file)\b', re.I),
            "folder": re.compile(r'\b(folder|folders|directory)\b', re.I),
            "bom": re.compile(r'\b(bom|bill.of.material|structure)\b', re.I),
            "revision": re.compile(r'\b(revision|revisions|version)\b', re.I),
            "object": re.compile(r'\b(object|objects|instance|instances)\b', re.I),
            "user": re.compile(r'\b(user|users|owner)\b', re.I),
            "group": re.compile(r'\b(group|groups)\b', re.I),
            "property": re.compile(r'\b(property|properties|attribute)\b', re.I),
            "form": re.compile(r'\b(form|forms)\b', re.I),
        }
        
        # API name pattern (e.g., AOM_save, ITEM_create_item)
        self._api_pattern = re.compile(r'\b([A-Z]{2,}[_][a-zA-Z_0-9]+)\b')
        
        # Module prefix pattern
        self._module_prefixes = {
            "AOM": "TCCORE",
            "POM": "TCCORE", 
            "TCTYPE": "TCCORE",
            "TC": "TCCORE",
            "ITEM": "ITEM",
            "BOM": "BOM",
            "FL": "FOLDER",
            "PROP": "PROPERTY",
            "SA": "SA",
            "EPM": "EPM",
            "PS": "PS",
            "AE": "AE",
            "IMF": "IMF",
        }
    
    @property
    def name(self) -> str:
        return "IntentAgent"
    
    def process(self, user_query: str) -> StructuredIntent:
        """
        Process user query and extract structured intent.
        
        Args:
            user_query: Natural language query from user
            
        Returns:
            StructuredIntent object with parsed intent
        """
        self.log_info(f"Processing query: {user_query[:100]}...")
        
        # Step 1: Rule-based extraction (fast)
        rule_based_intent = self._rule_based_extraction(user_query)
        
        # Step 2: Determine if LLM is needed
        if self._needs_llm_classification(rule_based_intent, user_query):
            self.log_debug("Using LLM for intent classification")
            llm_intent = self._llm_classification(user_query)
            
            # Merge rule-based and LLM results
            final_intent = self._merge_intents(rule_based_intent, llm_intent)
        else:
            self.log_debug("Using rule-based classification only")
            final_intent = rule_based_intent
        
        # Set raw query
        final_intent.raw_query = user_query
        
        self.log_info(f"Intent type: {final_intent.intent_type.value}, "
                      f"Keywords: {final_intent.keywords[:5]}")
        
        return final_intent
    
    def _rule_based_extraction(self, query: str) -> StructuredIntent:
        """
        Extract intent using rule-based pattern matching.
        Fast and doesn't require LLM call.
        """
        intent = StructuredIntent()
        
        # Extract operations
        for op_name, pattern in self._operation_patterns.items():
            if pattern.search(query):
                intent.operations.append(op_name)
        
        # Extract object types
        for obj_name, pattern in self._object_patterns.items():
            if pattern.search(query):
                intent.object_types.append(obj_name)
        
        # Extract explicit API names
        api_matches = self._api_pattern.findall(query)
        intent.api_names = list(set(api_matches))
        
        # Extract modules from API names
        for api_name in intent.api_names:
            prefix = api_name.split("_")[0].upper()
            if prefix in self._module_prefixes:
                module = self._module_prefixes[prefix]
                if module not in intent.modules:
                    intent.modules.append(module)
        
        # Build keywords list
        keywords = set()
        keywords.update(intent.operations)
        keywords.update(intent.object_types)
        
        # Add significant words from query
        words = re.findall(r'\b[a-zA-Z]{3,}\b', query.lower())
        stopwords = set(self.config.stopwords)
        keywords.update(w for w in words if w not in stopwords)
        
        intent.keywords = list(keywords)
        
        # Determine intent type based on patterns
        intent.intent_type = self._classify_intent_type(query, intent)
        
        # Extract constraints
        intent.constraints = self._extract_constraints(query)
        
        # Calculate confidence based on matches
        match_count = len(intent.operations) + len(intent.object_types) + len(intent.api_names)
        intent.confidence = min(0.9, 0.3 + (match_count * 0.15))
        
        return intent
    
    def _classify_intent_type(self, query: str, intent: StructuredIntent) -> IntentType:
        """Classify the intent type based on query patterns."""
        query_lower = query.lower()
        
        # Explicit API names suggest API_LOOKUP
        if intent.api_names:
            if any(word in query_lower for word in ["how", "what", "explain", "work"]):
                return IntentType.EXPLANATION
            if any(word in query_lower for word in ["compare", "difference", "vs", "versus"]):
                return IntentType.COMPARISON
            return IntentType.API_LOOKUP
        
        # Task-oriented queries
        task_indicators = [
            "how do i", "how to", "i need to", "i want to",
            "write code", "generate code", "create code",
            "can you", "help me", "show me how"
        ]
        if any(indicator in query_lower for indicator in task_indicators):
            return IntentType.TASK_COMPLETION
        
        # Lookup queries
        lookup_indicators = [
            "which api", "what api", "find api", "search for",
            "is there an api", "list all", "show me apis"
        ]
        if any(indicator in query_lower for indicator in lookup_indicators):
            return IntentType.API_LOOKUP
        
        # Explanation queries
        explain_indicators = [
            "explain", "what is", "what does", "how does",
            "describe", "tell me about", "meaning of"
        ]
        if any(indicator in query_lower for indicator in explain_indicators):
            return IntentType.EXPLANATION
        
        # Comparison queries
        compare_indicators = [
            "compare", "difference between", "vs", "versus",
            "better", "which one", "prefer"
        ]
        if any(indicator in query_lower for indicator in compare_indicators):
            return IntentType.COMPARISON
        
        # Default to task completion if operations are detected
        if intent.operations:
            return IntentType.TASK_COMPLETION
        
        return IntentType.UNKNOWN
    
    def _extract_constraints(self, query: str) -> List[str]:
        """Extract constraints from query."""
        constraints = []
        query_lower = query.lower()
        
        if "single transaction" in query_lower or "one transaction" in query_lower:
            constraints.append("single_transaction")
        
        if "partial error" in query_lower or "individual status" in query_lower:
            constraints.append("partial_errors")
        
        if "with extension" in query_lower:
            constraints.append("with_extensions")
        
        if "without extension" in query_lower:
            constraints.append("without_extensions")
        
        if "bulk" in query_lower or "multiple" in query_lower:
            constraints.append("bulk_operation")
        
        if "error handling" in query_lower or "handle error" in query_lower:
            constraints.append("error_handling")
        
        return constraints
    
    def _needs_llm_classification(self, intent: StructuredIntent, query: str) -> bool:
        """
        Determine if LLM classification is needed.
        
        Use LLM for:
        - Low confidence rule-based results
        - Complex queries
        - Unknown intent types
        """
        # Low confidence
        if intent.confidence < 0.5:
            return True
        
        # Unknown intent type
        if intent.intent_type == IntentType.UNKNOWN:
            return True
        
        # No operations or objects detected
        if not intent.operations and not intent.object_types and not intent.api_names:
            return True
        
        # Long queries might be complex
        if len(query.split()) > 20:
            return True
        
        return False
    
    def _llm_classification(self, query: str) -> StructuredIntent:
        """
        Use LLM for intent classification.
        """
        try:
            response = self.llm.generate_json(
                INTENT_SYSTEM_PROMPT,
                f"USER QUERY: {query}",
                temperature=0.0
            )
            
            if response:
                return StructuredIntent.from_dict(response)
            else:
                return StructuredIntent()
                
        except Exception as e:
            self.log_error(f"LLM classification failed: {e}")
            return StructuredIntent()
    
    def _merge_intents(
        self,
        rule_based: StructuredIntent,
        llm_based: StructuredIntent
    ) -> StructuredIntent:
        """
        Merge rule-based and LLM-based intents.
        
        Strategy:
        - Prefer LLM intent_type if rule-based is UNKNOWN
        - Union of keywords, operations, object_types
        - Keep all api_names from both
        """
        merged = StructuredIntent()
        
        # Intent type - prefer LLM if rule-based is unknown
        if rule_based.intent_type == IntentType.UNKNOWN:
            merged.intent_type = llm_based.intent_type
        else:
            merged.intent_type = rule_based.intent_type
        
        # Union of lists
        merged.operations = list(set(rule_based.operations + llm_based.operations))
        merged.object_types = list(set(rule_based.object_types + llm_based.object_types))
        merged.modules = list(set(rule_based.modules + llm_based.modules))
        merged.keywords = list(set(rule_based.keywords + llm_based.keywords))
        merged.constraints = list(set(rule_based.constraints + llm_based.constraints))
        merged.api_names = list(set(rule_based.api_names + llm_based.api_names))
        
        # Higher confidence
        merged.confidence = max(rule_based.confidence, llm_based.confidence)
        
        return merged
