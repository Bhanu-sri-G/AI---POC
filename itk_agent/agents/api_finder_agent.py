 
"""
API Finder Agent - Retrieves relevant ITK APIs from ChromaDB based on intent.
"""

from typing import List, Optional, Dict
from collections import defaultdict

from ..config import AgentConfig
from ..database import ITKDatabase
from ..models import StructuredIntent, ScoredAPI, ITKApi, IntentType
from .base_agent import BaseAgent, LLMInterface


# LLM prompt for API ranking (optional re-ranking step)
API_RANKING_PROMPT = """You are ranking Teamcenter ITK APIs for relevance to a user's query.

Given the user's intent and a list of candidate APIs, score each API from 0-10 based on relevance.

RULES:
1. Score based on how well the API matches the user's intent
2. Prefer specific bulk operations over single-object operations when "multiple" or "bulk" is mentioned
3. Prefer APIs with "_with_extensions" when customization is implied
4. Prefer APIs without "_partial_errors" unless error tracking is specifically requested
5. Return ONLY valid JSON

USER INTENT:
{intent}

CANDIDATE APIs:
{api_list}

OUTPUT FORMAT (JSON array):
[
  {{"api_name": "API_NAME", "score": 8.5, "reason": "brief reason"}},
  ...
]"""


class APIFinderAgent(BaseAgent):
    """
    Agent responsible for finding relevant ITK APIs from the database.
    
    Uses multi-stage retrieval:
    1. Direct name match (if specific API names in intent)
    2. Keyword-based search
    3. Metadata filtering
    4. Optional LLM re-ranking
    """
    
    def __init__(
        self,
        config: AgentConfig,
        database: ITKDatabase,
        llm: Optional[LLMInterface] = None
    ):
        super().__init__(config, llm)
        self.database = database
        self.retrieval_config = config.retrieval
    
    @property
    def name(self) -> str:
        return "APIFinderAgent"
    
    def process(self, intent: StructuredIntent) -> List[ScoredAPI]:
        """
        Find relevant APIs based on structured intent.
        
        Args:
            intent: Structured intent from IntentAgent
            
        Returns:
            List of scored APIs, sorted by relevance
        """
        self.log_info(f"Finding APIs for intent: {intent.intent_type.value}")
       
                
        all_results: List[ScoredAPI] = []
        
        # Stage 1: Direct API name lookup
        if intent.api_names:
            self.log_debug(f"Stage 1: Direct name lookup for {intent.api_names}")
            direct_matches = self._find_by_names(intent.api_names)
            all_results.extend(direct_matches)
        
        # Stage 2: Keyword-based search
        if intent.keywords:
            self.log_debug(f"Stage 2: Keyword search with {len(intent.keywords)} keywords")
            keyword_results = self._find_by_keywords(intent)
            all_results.extend(keyword_results)
        
        # Stage 3: Operation-based search
        if intent.operations:
            self.log_debug(f"Stage 3: Operation search for {intent.operations}")
            operation_results = self._find_by_operations(intent)
            all_results.extend(operation_results)
        
        # Deduplicate and merge scores
        merged_results = self._merge_results(all_results)
        
        # Apply additional scoring based on intent
        scored_results = self._apply_intent_scoring(merged_results, intent)
        
        # Sort by score descending
        scored_results.sort(key=lambda x: x.score, reverse=True)
        
        # Limit results
        final_results = scored_results[:self.retrieval_config.max_results]
        
        # Optional: LLM re-ranking for complex queries
        if self._should_use_llm_ranking(intent, final_results):
            self.log_debug("Stage 4: LLM re-ranking")
            final_results = self._llm_rerank(intent, final_results)
        
        self.log_info(f"Found {len(final_results)} relevant APIs")
        
        return final_results
    
    def find_by_name(self, api_name: str) -> Optional[ITKApi]:
        """Find a single API by exact name."""
        return self.database.get_api_by_name(api_name)
    
    def find_related_apis(self, api: ITKApi) -> List[ITKApi]:
        """
        Find APIs related to the given API.
        
        Looks for APIs that:
        - Are in the same module
        - Have similar name patterns
        - Are commonly used together
        """
        related = []
        
        # Extract base operation from API name
        # e.g., AOM_save -> save, AOM_bulk_save_instances -> bulk_save
        name_parts = api.name.split("_")
        if len(name_parts) >= 2:
            base_op = name_parts[1].lower()
            
            # Find APIs with same module and related operations
            related_ops = {
                "save": ["refresh", "lock", "unlock"],
                "delete": ["refresh", "lock"],
                "load": ["unload", "refresh"],
                "refresh": ["save", "lock", "unlock"],
                "lock": ["unlock", "refresh", "save"],
                "create": ["save", "delete"],
            }
            
            if base_op in related_ops:
                for related_op in related_ops[base_op]:
                    related_name = f"{name_parts[0]}_{related_op}"
                    related_api = self.database.get_api_by_name(related_name)
                    if related_api:
                        related.append(related_api)
        
        return related
    def _find_qa_example(self, intent: StructuredIntent):
        """
        Search the QA collection first.
        """

        query = intent.raw_query

        result = self.database.search_qa_examples(
            query=query,
            limit=1
        )

        if not result.get("documents"):
            return None

        document = result["documents"][0]

        return self.database.extract_code(document)
    
    def _find_by_names(self, api_names: List[str]) -> List[ScoredAPI]:
        """Find APIs by exact name match."""
        results = []
        
        for name in api_names:
            api = self.database.get_api_by_name(name)
            if api:
                results.append(ScoredAPI(
                    api=api,
                    score=10.0,  # Exact match gets highest score
                    match_reasons=[f"Exact name match: {name}"]
                ))
        
        return results
    
    def _find_by_keywords(self, intent: StructuredIntent) -> List[ScoredAPI]:
        """Find APIs using keyword search."""
        # Determine filters based on intent
        type_filter = "function" if intent.intent_type == IntentType.TASK_COMPLETION else None
        
        # Note: intent.modules contains API prefixes (e.g., AOM_, TCCORE_) which don't
        # match the actual module names in the database (e.g., TCCORE). Don't filter
        # by module here - let keyword matching and scoring handle relevance.
        module_filter = None
        
        return self.database.search_by_keywords(
            keywords=intent.keywords,
            limit=self.retrieval_config.max_results * 2,  # Get more for merging
            type_filter=type_filter,
            module_filter=module_filter,
            exclude_deprecated=True
        )
    
    def _find_by_operations(self, intent: StructuredIntent) -> List[ScoredAPI]:
        """
        Find APIs based on detected operations.
        Maps operations to likely API patterns.
        """
        results = []
        
        # Operation to keyword mapping
        operation_keywords = {
            "save": ["save", "persist", "store"],
            "delete": ["delete", "remove", "destroy"],
            "load": ["load", "ask", "get", "retrieve"],
            "create": ["create", "new", "init"],
            "modify": ["set", "modify", "update"],
            "lock": ["lock", "refresh"],
            "unlock": ["unlock", "refresh"],
            "bulk": ["bulk", "instances", "batch"],
            "refresh": ["refresh", "reload"],
        }
        
        search_keywords = []
        for op in intent.operations:
            if op in operation_keywords:
                search_keywords.extend(operation_keywords[op])
        
        if search_keywords:
            results = self.database.search_by_keywords(
                keywords=list(set(search_keywords)),
                limit=self.retrieval_config.max_results,
                type_filter="function",
                exclude_deprecated=True
            )
        
        return results
    
    def _merge_results(self, results: List[ScoredAPI]) -> List[ScoredAPI]:
        """
        Merge duplicate results and combine scores.
        """
        merged: Dict[str, ScoredAPI] = {}
        
        for result in results:
            api_id = result.api.id
            
            if api_id in merged:
                # Combine scores and reasons
                existing = merged[api_id]
                existing.score += result.score * 0.5  # Diminishing returns
                existing.match_reasons.extend(result.match_reasons)
            else:
                merged[api_id] = ScoredAPI(
                    api=result.api,
                    score=result.score,
                    match_reasons=result.match_reasons.copy()
                )
        
        return list(merged.values())
    
    def _apply_intent_scoring(
        self,
        results: List[ScoredAPI],
        intent: StructuredIntent
    ) -> List[ScoredAPI]:
        """
        Apply additional scoring based on intent analysis.
        """
        for result in results:
            api = result.api
            api_name_lower = api.name.lower()
            
            # Boost bulk APIs if bulk constraint
            if "bulk_operation" in intent.constraints or "bulk" in intent.operations:
                if "bulk" in api_name_lower:
                    result.score *= 1.5
                    result.match_reasons.append("Boosted: bulk operation requested")
            
            # Boost _with_extensions if extensions requested
            if "with_extensions" in intent.constraints:
                if "with_extensions" in api_name_lower:
                    result.score *= 1.3
                    result.match_reasons.append("Boosted: extensions requested")
            
            # Boost _partial_errors if error tracking requested
            if "partial_errors" in intent.constraints:
                if "partial_errors" in api_name_lower:
                    result.score *= 1.3
                    result.match_reasons.append("Boosted: partial error tracking requested")
            
            # Boost functions over macros for task completion
            if intent.intent_type == IntentType.TASK_COMPLETION:
                if api.type == "function":
                    result.score *= 1.1
                elif api.type == "macro":
                    result.score *= 0.8
            
            # Penalize deprecated APIs
            if api.deprecated:
                result.score *= 0.5
                result.match_reasons.append("Penalized: deprecated API")
        
        return results
    
    def _should_use_llm_ranking(
        self,
        intent: StructuredIntent,
        results: List[ScoredAPI]
    ) -> bool:
        """
        Determine if LLM re-ranking would be beneficial.
        """
        # Use LLM for task completion with many results
        if intent.intent_type == IntentType.TASK_COMPLETION and len(results) > 5:
            return True
        
        # Use LLM for comparison intents
        if intent.intent_type == IntentType.COMPARISON:
            return True
        
        # Use LLM if top scores are close
        if len(results) >= 3:
            scores = [r.score for r in results[:3]]
            if max(scores) - min(scores) < 1.0:
                return True
        
        return False
    
    def _llm_rerank(
        self,
        intent: StructuredIntent,
        results: List[ScoredAPI]
    ) -> List[ScoredAPI]:
        """
        Use LLM to re-rank API results for better relevance.
        """
        if not results:
            return results
        
        # Prepare API list for LLM
        api_list = "\n".join([
            f"- {r.api.name}: {r.api.description[:200]}..."
            for r in results[:10]
        ])
        
        # Prepare intent summary
        intent_summary = f"""
Intent Type: {intent.intent_type.value}
Operations: {', '.join(intent.operations)}
Object Types: {', '.join(intent.object_types)}
Constraints: {', '.join(intent.constraints)}
Query: {intent.raw_query}
"""
        
        prompt = API_RANKING_PROMPT.format(
            intent=intent_summary,
            api_list=api_list
        )
        
        try:
            response = self.llm.generate_json(
                "You are an ITK API ranking expert.",
                prompt,
                temperature=0.0
            )
            
            if response and isinstance(response, list):
                # Apply LLM scores
                llm_scores = {item["api_name"]: item["score"] for item in response}
                
                for result in results:
                    if result.api.name in llm_scores:
                        # Blend original and LLM scores
                        llm_score = llm_scores[result.api.name]
                        result.score = (result.score + llm_score) / 2
                        result.match_reasons.append(f"LLM relevance: {llm_score:.1f}")
                
                # Re-sort
                results.sort(key=lambda x: x.score, reverse=True)
                
        except Exception as e:
            self.log_error(f"LLM re-ranking failed: {e}")
        
        return results
