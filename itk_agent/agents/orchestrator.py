
"""
Unified LLM Agent / Orchestrator for the Teamcenter ITK Agentic AI System.

This file combines:
    1. Intent Agent responsibilities
    2. Original Orchestrator responsibilities

Project flow:

GENERAL QUERY
    User
      ↓
    LLM Router
      ↓
    General LLM Chat


ITK QUERY
    User
      ↓
    LLM / Rule-based Intent Extraction
      ↓
    API Finder
      ↓
    Stored QA Search
      ↓
    ┌──────────────────────────────┐
    │ Matching stored QA example?  │
    └──────────────┬───────────────┘
                   │
             YES   │   NO
              ↓   │    ↓
       Exact stored     Context Builder
       code returned         ↓
                         Code Generator
                              ↓
                         Final Response


IMPORTANT:
- intent_agent.py is no longer required/imported.
- api_finder_agent.py is NOT modified.
- database.py is NOT modified.
- Stored QA code is NEVER regenerated when a QA match is found.
"""

import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple, Set

from ..config import AgentConfig
from ..database import ITKDatabase

from ..models import (
    StructuredIntent,
    ScoredAPI,
    ContextPackage,
    GeneratedCode,
    AgentResponse,
    IntentType,
)

from .base_agent import LLMInterface
from .api_finder_agent import APIFinderAgent
from .context_builder_agent import ContextBuilderAgent
from .code_generator_agent import CodeGeneratorAgent


logger = logging.getLogger(__name__)


# ============================================================================
# LLM ROUTER PROMPT
# ============================================================================

ROUTER_SYSTEM_PROMPT = """
You are the top-level router for a chatbot.

Your job is to classify the user's message into exactly one route:

ITK
or
GENERAL

Choose ITK when the question is related to:

- Teamcenter
- Teamcenter ITK
- Teamcenter ITK C/C++ APIs
- AOM_, ITEM_, BOM_, EPM_, FL_, PROP_, SA_, PS_, AE_, IMF_
- TCTYPE_, POM_
- Teamcenter items
- Teamcenter item revisions
- datasets
- folders
- BOM
- workflows
- projects
- saved queries
- BMIDE
- Teamcenter administration when related to ITK
- ITK code
- ITK API lookup
- Teamcenter API explanation
- stored Teamcenter ITK examples

Choose GENERAL for:

- normal conversation
- greetings
- Python questions not related to Teamcenter
- Java questions not related to Teamcenter
- general C++ questions not related to Teamcenter ITK
- mathematics
- writing
- general knowledge
- personal/general questions
- unrelated programming questions

Return ONLY valid JSON.

Format:

{
    "route": "ITK" or "GENERAL",
    "confidence": 0.0,
    "reason": "short reason"
}
"""


# ============================================================================
# LLM INTENT PROMPT
# ============================================================================

INTENT_SYSTEM_PROMPT = """
You are a Teamcenter ITK intent classifier.

Analyze the user's Teamcenter ITK query.

Return ONLY valid JSON.
Do not return markdown.
Do not return explanations outside JSON.

Extract:

operations:
- save
- delete
- load
- refresh
- lock
- unlock
- freeze
- unfreeze
- create
- modify
- get
- set
- ask
- unload

object_types:
- item
- dataset
- folder
- BOM
- revision
- object
- user
- group
- form
- property
- project

modules:
- AOM
- POM
- TCTYPE
- ITEM
- BOM
- FL
- PROP
- SA
- EPM
- PS
- AE
- IMF
- etc.

keywords:
Extract useful technical and natural-language search terms.

constraints:
- bulk_operation
- single_transaction
- with_extensions
- without_extensions
- partial_errors
- error_handling

api_names:
Extract exact API names if the user provides them.

intent_type must be one of:

API_LOOKUP
TASK_COMPLETION
EXPLANATION
COMPARISON
UNKNOWN

Definitions:

API_LOOKUP:
The user wants to find one or more Teamcenter ITK APIs.

TASK_COMPLETION:
The user wants to perform a Teamcenter task or wants code.

EXPLANATION:
The user wants to understand an API, concept, or operation.

COMPARISON:
The user wants to compare APIs or approaches.

UNKNOWN:
The intent cannot be confidently identified.

Return exactly:

{
    "intent_type": "API_LOOKUP | TASK_COMPLETION | EXPLANATION | COMPARISON | UNKNOWN",
    "operations": [],
    "object_types": [],
    "modules": [],
    "keywords": [],
    "constraints": [],
    "api_names": [],
    "confidence": 0.0
}
"""


# ============================================================================
# GENERAL CHAT PROMPT
# ============================================================================

GENERAL_CHAT_SYSTEM_PROMPT = """
You are a helpful general-purpose chatbot.

Answer the user's question naturally and directly.

Do not force a Teamcenter ITK answer onto a general question.

Use conversation history when useful.

Do not invent personal information that is not present in the conversation.

If the user asks a normal programming question unrelated to Teamcenter ITK,
answer it normally.
"""


# ============================================================================
# ORCHESTRATOR
# ============================================================================

class Orchestrator:
    """
    Unified LLM Agent / Orchestrator.

    This class replaces the separate IntentAgent + Orchestrator flow.

    Main responsibilities:

    1. Route user query
    2. Extract Teamcenter ITK intent
    3. Find relevant APIs
    4. Search stored QA examples
    5. Return exact stored code when matched
    6. Build context when no stored QA is matched
    7. Generate code only when required
    8. Handle general chatbot questions
    """

    # ------------------------------------------------------------------------
    # Generic words that should not dominate QA matching.
    # ------------------------------------------------------------------------

    _QA_STOPWORDS = {
        "the",
        "and",
        "for",
        "from",
        "with",
        "using",
        "use",
        "how",
        "what",
        "can",
        "could",
        "would",
        "should",
        "please",
        "give",
        "show",
        "tell",
        "me",
        "get",
        "find",
        "need",
        "want",
        "like",
        "into",
        "that",
        "this",
        "does",
        "doing",
        "teamcenter",
        "itk",
        "function",
        "code",
        "program",
        "programmatically",
        "write",
        "create",
        "make",
        "api",
        "apis",
        "example",
        "examples",
        "method",
        "methods",
        "way",
        "ways",
    }

    # ------------------------------------------------------------------------
    # Deterministic ITK hints.
    #
    # These are used only as a fallback if the LLM router fails.
    # ------------------------------------------------------------------------

    _ITK_HINTS = {
        "teamcenter",
        "teamcenter itk",
        "itk",
        "aom_",
        "item_",
        "bom_",
        "epm_",
        "fl_",
        "prop_",
        "sa_",
        "ps_",
        "ae_",
        "imf_",
        "tctype_",
        "pom_",
        "bmide",
        "active workspace",
        "item revision",
        "dataset",
        "saved query",
        "workflow",
        "project",
        "project team",
    }

    # ------------------------------------------------------------------------
    # Constructor
    # ------------------------------------------------------------------------

    def __init__(self, config: Optional[AgentConfig] = None):

        self.config = config or AgentConfig()

        # One shared LLM.
        self.llm = LLMInterface(self.config.llm)

        # Existing database.
        self.database = ITKDatabase(self.config)

        # Existing API Finder.
        self.api_finder = APIFinderAgent(
            self.config,
            self.database,
            self.llm,
        )

        # Existing Context Builder.
        self.context_builder = ContextBuilderAgent(
            self.config,
            self.database,
            self.llm,
        )

        # Existing Code Generator.
        self.code_generator = CodeGeneratorAgent(
            self.config,
            self.llm,
        )

        # General chatbot history.
        self.chat_history: List[Dict[str, str]] = []

        # Existing project session history.
        self.session_history: List[Dict[str, Any]] = []

        logger.info(
            "Unified Orchestrator / LLM Agent initialized"
        )

    # ========================================================================
    # PUBLIC ENTRY POINT
    # ========================================================================

    def process_query(self, user_query: str) -> AgentResponse:
        """
        Process one user query.

        Flow:

        User
          ↓
        Router
          ↓
        GENERAL / ITK
        """

        query = (user_query or "").strip()

        if not query:
            return AgentResponse(
                success=False,
                explanation="Please enter a question.",
                error_message="Empty query",
            )

        start_time = datetime.now()

        debug_info: Dict[str, Any] = {
            "query": query,
            "timestamp": start_time.isoformat(),
        }

        try:

            # --------------------------------------------------------------
            # STEP 1: ROUTE QUERY
            # --------------------------------------------------------------

            route = self._route_query(query)

            debug_info["route"] = route

            logger.info(
                "Query route: %s",
                route,
            )

            # --------------------------------------------------------------
            # GENERAL QUERY
            # --------------------------------------------------------------

            if route == "GENERAL":

                answer = self._general_chat(query)

                debug_info["processing_time_ms"] = (
                    datetime.now() - start_time
                ).total_seconds() * 1000

                return AgentResponse(
                    success=True,
                    explanation=answer,
                    debug_info=debug_info,
                )

            # --------------------------------------------------------------
            # ITK QUERY
            # --------------------------------------------------------------

            response = self._process_itk_query(
                query,
                debug_info,
            )

            response.debug_info["processing_time_ms"] = (
                datetime.now() - start_time
            ).total_seconds() * 1000

            return response

        except Exception as exc:

            logger.exception(
                "Error processing query"
            )

            debug_info["processing_time_ms"] = (
                datetime.now() - start_time
            ).total_seconds() * 1000

            return AgentResponse(
                success=False,
                explanation=(
                    "An error occurred while processing your query."
                ),
                error_message=str(exc),
                debug_info=debug_info,
            )

    # ========================================================================
    # CHAT INTERFACE
    # ========================================================================

    def chat(self, message: str) -> str:
        """
        CLI-friendly interface.

        Used by main.py.
        """

        response = self.process_query(message)

        if not response.success:

            return (
                f"Error: {response.explanation}\n\n"
                f"{response.error_message or ''}"
            ).strip()

        output_parts = [
            response.explanation
        ]

        # --------------------------------------------------------------
        # If code exists, display it.
        # --------------------------------------------------------------

        if response.generated_code:

            source = response.debug_info.get(
                "source",
                "generated",
            )

            if source == "stored_qa":

                title = (
                    "Retrieved Exact Stored C/C++ Code"
                )

            else:

                title = (
                    "Generated C/C++ Code"
                )

            output_parts.append(
                f"\n\n## {title}\n"
            )

            output_parts.append(
                "```c"
            )

            output_parts.append(
                response.generated_code.code
            )

            output_parts.append(
                "```"
            )

            if response.generated_code.warnings:

                output_parts.append(
                    "\n### Warnings:"
                )

                for warning in response.generated_code.warnings:

                    output_parts.append(
                        f"- {warning}"
                    )

        return "\n".join(output_parts)

    # ========================================================================
    # LLM ROUTER
    # ========================================================================

    def _route_query(
        self,
        query: str,
    ) -> str:
        """
        Use the LLM as the primary router.

        If the LLM fails, use deterministic fallback.
        """

        try:

            result = self.llm.generate_json(
                ROUTER_SYSTEM_PROMPT,
                f"USER MESSAGE:\n{query}",
                temperature=0.0,
            )

            if result:

                route = str(
                    result.get(
                        "route",
                        "",
                    )
                ).upper().strip()

                if route in {
                    "ITK",
                    "GENERAL",
                }:

                    return route

        except Exception as exc:

            logger.warning(
                "LLM router failed: %s",
                exc,
            )

        # --------------------------------------------------------------
        # Deterministic fallback
        # --------------------------------------------------------------

        if self._looks_like_itk(query):

            return "ITK"

        return "GENERAL"

    # ========================================================================
    # ITK DETECTION FALLBACK
    # ========================================================================

    def _looks_like_itk(
        self,
        query: str,
    ) -> bool:

        query_lower = query.lower()

        # Direct hints.
        for term in self._ITK_HINTS:

            if term in query_lower:

                return True

        # API-shaped token.
        if re.search(
            r"\b(?:AOM|POM|ITEM|BOM|EPM|FL|PROP|SA|PS|AE|IMF|TCTYPE)_"
            r"[A-Za-z0-9_]+\b",
            query,
            re.I,
        ):

            return True

        return False

    # ========================================================================
    # COMBINED INTENT AGENT
    # ========================================================================

    def _extract_intent(
        self,
        query: str,
    ) -> StructuredIntent:
        """
        Combined implementation of the old IntentAgent.

        Step 1:
            Rule-based extraction

        Step 2:
            Decide whether LLM classification is needed

        Step 3:
            If needed, use LLM

        Step 4:
            Merge results
        """

        # --------------------------------------------------------------
        # Rule-based extraction
        # --------------------------------------------------------------

        rule_intent = self._rule_based_extraction(
            query
        )

        # --------------------------------------------------------------
        # LLM classification if required
        # --------------------------------------------------------------

        if self._needs_llm_classification(
            rule_intent,
            query,
        ):

            logger.debug(
                "Using LLM for intent classification"
            )

            llm_intent = self._llm_classification(
                query
            )

            final_intent = self._merge_intents(
                rule_intent,
                llm_intent,
            )

        else:

            logger.debug(
                "Using rule-based intent classification"
            )

            final_intent = rule_intent

        final_intent.raw_query = query

        logger.info(
            "Intent: %s | confidence: %.2f",
            final_intent.intent_type.value,
            final_intent.confidence,
        )

        return final_intent

    # ========================================================================
    # RULE-BASED INTENT EXTRACTION
    # ========================================================================

    def _rule_based_extraction(
        self,
        query: str,
    ) -> StructuredIntent:

        intent = StructuredIntent()

        # --------------------------------------------------------------
        # Operations
        # --------------------------------------------------------------

        operation_patterns = {

            "save":
                r"\b(save|persist|store|commit|write)\b",

            "delete":
                r"\b(delete|remove|destroy|erase|clear)\b",

            "load":
                r"\b(load|read|fetch|retrieve|get|open)\b",

            "create":
                r"\b(create|new|make|initialize|construct)\b",

            "modify":
                r"\b(modify|update|change|edit|alter)\b",

            "lock":
                r"\b(lock|acquire|reserve)\b",

            "unlock":
                r"\b(unlock|release|free)\b",

            "refresh":
                r"\b(refresh|reload|sync)\b",

            "freeze":
                r"\b(freeze|frozen)\b",

            "unfreeze":
                r"\b(unfreeze|thaw)\b",

            "bulk":
                r"\b(bulk|batch|multiple|many|mass)\b",
        }

        for name, pattern in operation_patterns.items():

            if re.search(
                pattern,
                query,
                re.I,
            ):

                intent.operations.append(
                    name
                )

        # --------------------------------------------------------------
        # Object types
        # --------------------------------------------------------------

        object_patterns = {

            "item":
                r"\b(item|items)\b",

            "dataset":
                r"\b(dataset|datasets|file|files)\b",

            "folder":
                r"\b(folder|folders|directory)\b",

            "bom":
                r"\b(bom|bill.of.material|structure)\b",

            "revision":
                r"\b(revision|revisions|version)\b",

            "object":
                r"\b(object|objects|instance|instances)\b",

            "user":
                r"\b(user|users|owner)\b",

            "group":
                r"\b(group|groups)\b",

            "property":
                r"\b(property|properties|attribute)\b",

            "form":
                r"\b(form|forms)\b",

            "project":
                r"\b(project|projects)\b",
        }

        for name, pattern in object_patterns.items():

            if re.search(
                pattern,
                query,
                re.I,
            ):

                intent.object_types.append(
                    name
                )

        # --------------------------------------------------------------
        # Explicit API names
        # --------------------------------------------------------------

        api_matches = re.findall(
            r"\b([A-Z]{2,}_[A-Za-z_0-9]+)\b",
            query,
        )

        intent.api_names = list(
            dict.fromkeys(
                api_matches
            )
        )

        # --------------------------------------------------------------
        # Module detection
        # --------------------------------------------------------------

        module_map = {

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

        for api_name in intent.api_names:

            prefix = api_name.split(
                "_",
                1,
            )[0].upper()

            module = module_map.get(
                prefix
            )

            if module and module not in intent.modules:

                intent.modules.append(
                    module
                )

        # --------------------------------------------------------------
        # Keywords
        # --------------------------------------------------------------

        keywords: Set[str] = set()

        keywords.update(
            intent.operations
        )

        keywords.update(
            intent.object_types
        )

        # Project stopwords from config.
        stopwords = set(
            getattr(
                self.config,
                "stopwords",
                [],
            )
        )

        words = re.findall(
            r"\b[a-zA-Z][a-zA-Z0-9_]{2,}\b",
            query.lower(),
        )

        keywords.update(
            word
            for word in words
            if word not in stopwords
        )

        # Add explicit API names.
        keywords.update(
            api_name.lower()
            for api_name in intent.api_names
        )

        intent.keywords = list(
            keywords
        )

        # --------------------------------------------------------------
        # Constraints
        # --------------------------------------------------------------

        intent.constraints = (
            self._extract_constraints(
                query
            )
        )

        # --------------------------------------------------------------
        # Intent type
        # --------------------------------------------------------------

        intent.intent_type = (
            self._classify_intent_type(
                query,
                intent,
            )
        )

        # --------------------------------------------------------------
        # Confidence
        # --------------------------------------------------------------

        match_count = (
            len(intent.operations)
            + len(intent.object_types)
            + len(intent.api_names)
        )

        intent.confidence = min(
            0.9,
            0.3 + (
                match_count * 0.15
            ),
        )

        return intent

    # ========================================================================
    # INTENT TYPE CLASSIFICATION
    # ========================================================================

    def _classify_intent_type(
        self,
        query: str,
        intent: StructuredIntent,
    ) -> IntentType:

        query_lower = query.lower()

        # --------------------------------------------------------------
        # Explicit API names
        # --------------------------------------------------------------

        if intent.api_names:

            if any(
                word in query_lower
                for word in [
                    "compare",
                    "difference",
                    "vs",
                    "versus",
                ]
            ):

                return IntentType.COMPARISON

            if any(
                word in query_lower
                for word in [
                    "how",
                    "what",
                    "explain",
                    "work",
                ]
            ):

                return IntentType.EXPLANATION

            return IntentType.API_LOOKUP

        # --------------------------------------------------------------
        # Task completion
        # --------------------------------------------------------------

        task_indicators = [
            "how do i",
            "how to",
            "i need to",
            "i want to",
            "write code",
            "generate code",
            "create code",
            "can you",
            "help me",
            "show me how",
        ]

        if any(
            indicator in query_lower
            for indicator in task_indicators
        ):

            return IntentType.TASK_COMPLETION

        # --------------------------------------------------------------
        # API lookup
        # --------------------------------------------------------------

        lookup_indicators = [
            "which api",
            "what api",
            "find api",
            "search for",
            "is there an api",
            "list all",
            "show me apis",
        ]

        if any(
            indicator in query_lower
            for indicator in lookup_indicators
        ):

            return IntentType.API_LOOKUP

        # --------------------------------------------------------------
        # Explanation
        # --------------------------------------------------------------

        explain_indicators = [
            "explain",
            "what is",
            "what does",
            "how does",
            "describe",
            "tell me about",
            "meaning of",
        ]

        if any(
            indicator in query_lower
            for indicator in explain_indicators
        ):

            return IntentType.EXPLANATION

        # --------------------------------------------------------------
        # Comparison
        # --------------------------------------------------------------

        compare_indicators = [
            "compare",
            "difference between",
            "vs",
            "versus",
            "better",
            "which one",
            "prefer",
        ]

        if any(
            indicator in query_lower
            for indicator in compare_indicators
        ):

            return IntentType.COMPARISON

        # --------------------------------------------------------------
        # If operation exists, assume task.
        # --------------------------------------------------------------

        if intent.operations:

            return IntentType.TASK_COMPLETION

        return IntentType.UNKNOWN

    # ========================================================================
    # CONSTRAINT EXTRACTION
    # ========================================================================

    def _extract_constraints(
        self,
        query: str,
    ) -> List[str]:

        query_lower = query.lower()

        constraints = []

        if (
            "single transaction" in query_lower
            or "one transaction" in query_lower
        ):

            constraints.append(
                "single_transaction"
            )

        if (
            "partial error" in query_lower
            or "individual status" in query_lower
        ):

            constraints.append(
                "partial_errors"
            )

        if "with extension" in query_lower:

            constraints.append(
                "with_extensions"
            )

        if "without extension" in query_lower:

            constraints.append(
                "without_extensions"
            )

        if (
            "bulk" in query_lower
            or "multiple" in query_lower
        ):

            constraints.append(
                "bulk_operation"
            )

        if (
            "error handling" in query_lower
            or "handle error" in query_lower
        ):

            constraints.append(
                "error_handling"
            )

        return constraints

    # ========================================================================
    # SHOULD LLM BE USED FOR INTENT?
    # ========================================================================

    def _needs_llm_classification(
        self,
        intent: StructuredIntent,
        query: str,
    ) -> bool:

        # Unknown intent.
        if intent.intent_type == IntentType.UNKNOWN:

            return True

        # Nothing useful detected.
        if (
            not intent.operations
            and not intent.object_types
            and not intent.api_names
        ):

            return True

        # Low confidence.
        if intent.confidence < 0.5:

            return True

        # Long/complex query.
        if len(query.split()) > 20:

            return True

        return False

    # ========================================================================
    # LLM INTENT CLASSIFICATION
    # ========================================================================

    def _llm_classification(
        self,
        query: str,
    ) -> StructuredIntent:

        try:

            result = self.llm.generate_json(
                INTENT_SYSTEM_PROMPT,
                f"USER QUERY:\n{query}",
                temperature=0.0,
            )

            if not result:

                return StructuredIntent()

            # ----------------------------------------------------------
            # Protect against invalid intent type.
            # ----------------------------------------------------------

            try:

                return StructuredIntent.from_dict(
                    result
                )

            except (
                ValueError,
                TypeError,
            ):

                result["intent_type"] = "UNKNOWN"

                return StructuredIntent.from_dict(
                    result
                )

        except Exception as exc:

            logger.warning(
                "LLM intent classification failed: %s",
                exc,
            )

            return StructuredIntent()

    # ========================================================================
    # MERGE RULE + LLM INTENT
    # ========================================================================

    def _merge_intents(
        self,
        rule_based: StructuredIntent,
        llm_based: StructuredIntent,
    ) -> StructuredIntent:

        merged = StructuredIntent()

        # --------------------------------------------------------------
        # Intent type
        # --------------------------------------------------------------

        if (
            rule_based.intent_type
            != IntentType.UNKNOWN
        ):

            merged.intent_type = (
                rule_based.intent_type
            )

        else:

            merged.intent_type = (
                llm_based.intent_type
            )

        # --------------------------------------------------------------
        # Merge lists
        # --------------------------------------------------------------

        merged.operations = list(
            dict.fromkeys(
                rule_based.operations
                + llm_based.operations
            )
        )

        merged.object_types = list(
            dict.fromkeys(
                rule_based.object_types
                + llm_based.object_types
            )
        )

        merged.modules = list(
            dict.fromkeys(
                rule_based.modules
                + llm_based.modules
            )
        )

        merged.keywords = list(
            dict.fromkeys(
                rule_based.keywords
                + llm_based.keywords
            )
        )

        merged.constraints = list(
            dict.fromkeys(
                rule_based.constraints
                + llm_based.constraints
            )
        )

        merged.api_names = list(
            dict.fromkeys(
                rule_based.api_names
                + llm_based.api_names
            )
        )

        # --------------------------------------------------------------
        # Confidence
        # --------------------------------------------------------------

        merged.confidence = max(
            rule_based.confidence,
            llm_based.confidence,
        )

        return merged

    # ========================================================================
    # ITK PIPELINE
    # ========================================================================

    def _process_itk_query(
        self,
        query: str,
        debug_info: Dict[str, Any],
    ) -> AgentResponse:

        """
        Main Teamcenter ITK processing pipeline.

        Flow:

        1. Intent
        2. API Finder
        3. Stored QA search
        4. If QA match:
               return exact stored code
        5. Otherwise:
               Context Builder
               Code Generator
        """

        # ==================================================================
        # STEP 1: INTENT
        # ==================================================================

        logger.info(
            "ITK Step 1: Intent extraction"
        )

        intent = self._extract_intent(
            query
        )

        debug_info["intent"] = (
            intent.to_dict()
        )

        # ==================================================================
        # STEP 2: API FINDER
        # ==================================================================

        logger.info(
            "ITK Step 2: API Finder"
        )

        try:

            scored_apis = (
                self.api_finder.process(
                    intent
                )
            )

        except Exception as exc:

            logger.warning(
                "API Finder failed: %s",
                exc,
            )

            scored_apis = []

        debug_info["apis_found"] = (
            len(scored_apis)
        )

        # ==================================================================
        # STEP 3: STORED QA SEARCH
        # ==================================================================

        logger.info(
            "ITK Step 3: Stored QA search"
        )

        qa_match = (
            self._find_best_qa_match(
                query,
                intent,
            )
        )

        # ==================================================================
        # STORED QA MATCH FOUND
        # ==================================================================

        if qa_match is not None:

            (
                qa_document,
                qa_metadata,
                qa_score,
                qa_reason,
            ) = qa_match

            # --------------------------------------------------------------
            # Extract exact Code section.
            # --------------------------------------------------------------

            exact_code = (
                self.database.extract_code(
                    qa_document
                )
            )

            if exact_code:

                debug_info.update({

                    "source":
                        "stored_qa",

                    "qa_score":
                        qa_score,

                    "qa_match_reason":
                        qa_reason,

                    "qa_question":
                        qa_metadata.get(
                            "question",
                            "",
                        ),

                    "qa_primary_api":
                        qa_metadata.get(
                            "primary_api",
                            "",
                        ),
                })

                # ----------------------------------------------------------
                # IMPORTANT:
                #
                # The stored code is NOT passed to the LLM.
                # CodeGeneratorAgent is NOT called.
                # ----------------------------------------------------------

                generated = GeneratedCode(

                    code=exact_code,

                    explanation=(
                        "Exact code retrieved from the stored "
                        "Teamcenter ITK QA example. "
                        "The code was not regenerated or modified "
                        "by the LLM."
                    ),

                    apis_used=(
                        self._extract_apis_from_qa(
                            qa_document
                        )
                    ),

                    headers=(
                        self._extract_qa_list(
                            qa_document,
                            "Header Files",
                        )
                    ),

                    function_name=(
                        "stored_qa_example"
                    ),

                    warnings=[],
                )

                explanation = (
                    "I found a matching stored "
                    "Teamcenter ITK example "
                    f"({qa_reason}). "
                    "The code below is the exact "
                    "Code section stored in the QA collection."
                )

                # ----------------------------------------------------------
                # Record session.
                # ----------------------------------------------------------

                self._record_session(
                    query,
                    intent,
                    scored_apis,
                    generated,
                )

                return AgentResponse(

                    success=True,

                    explanation=explanation,

                    generated_code=generated,

                    apis_found=scored_apis[:5],

                    debug_info=debug_info,
                )

        # ==================================================================
        # NO STORED QA MATCH
        # ==================================================================

        debug_info["source"] = (
            "generated_itk"
        )

        debug_info["qa_match_found"] = False

        # ==================================================================
        # UNKNOWN INTENT
        # ==================================================================

        if (
            intent.intent_type
            == IntentType.UNKNOWN
        ):

            return AgentResponse(

                success=False,

                explanation=(
                    "I could not identify the "
                    "Teamcenter ITK operation, "
                    "and no stored QA example "
                    "matched your question."
                ),

                error_message=(
                    "Unknown ITK intent and "
                    "no stored QA match"
                ),

                debug_info=debug_info,
            )

        # ==================================================================
        # NO API FOUND
        # ==================================================================

        if not scored_apis:

            return AgentResponse(

                success=False,

                explanation=(
                    "No relevant Teamcenter ITK APIs "
                    "were found and no stored QA example "
                    "matched your question."
                ),

                error_message=(
                    "No APIs found"
                ),

                debug_info=debug_info,
            )

        # ==================================================================
        # STEP 4: CONTEXT BUILDER
        # ==================================================================

        logger.info(
            "ITK Step 4: Context Builder"
        )

        context = (
            self.context_builder.process(
                scored_apis,
                intent,
            )
        )

        debug_info["context_apis"] = (
            len(
                context.primary_apis
            )
        )

        # ==================================================================
        # STEP 5: CODE GENERATOR
        # ==================================================================

        generated_code: Optional[
            GeneratedCode
        ] = None

        if (
            intent.intent_type
            == IntentType.TASK_COMPLETION
        ):

            logger.info(
                "ITK Step 5: Code Generator"
            )

            generated_code = (
                self.code_generator.process(
                    context
                )
            )

            debug_info["code_generated"] = True

        else:

            debug_info["code_generated"] = False

        # ==================================================================
        # BUILD RESPONSE
        # ==================================================================

        explanation = (
            self._build_response_explanation(
                intent,
                scored_apis,
                context,
                generated_code,
            )
        )

        self._record_session(
            query,
            intent,
            scored_apis,
            generated_code,
        )

        return AgentResponse(

            success=True,

            explanation=explanation,

            generated_code=generated_code,

            apis_found=scored_apis[:5],

            debug_info=debug_info,
        )

    # ========================================================================
    # EXACT QA SEARCH
    # ========================================================================

    def _find_best_qa_match(
        self,
        query: str,
        intent: StructuredIntent,
    ) -> Optional[
        Tuple[
            str,
            Dict[str, Any],
            float,
            str,
        ]
    ]:

        """
        Search the existing QA collection.

        Matching priority:

        1. Exact Question
        2. Exact Alternative Question
        3. Token overlap
        4. Keyword overlap
        5. Intent overlap
        6. API overlap

        IMPORTANT:

        The actual document returned from Chroma is sent unchanged to
        database.extract_code().
        """

        try:

            collection = (
                self.database.qa_collection
            )

            result = collection.get(
                include=[
                    "documents",
                    "metadatas",
                ]
            )

            documents = (
                result.get(
                    "documents"
                )
                or []
            )

            metadatas = (
                result.get(
                    "metadatas"
                )
                or []
            )

            if not documents:

                logger.warning(
                    "QA collection is empty"
                )

                return None

            query_norm = (
                self._normalize_text(
                    query
                )
            )

            query_tokens = (
                self._meaningful_tokens(
                    query
                )
            )

            best = None

            for index, document in enumerate(
                documents
            ):

                metadata = (
                    metadatas[index]
                    if (
                        index < len(metadatas)
                        and metadatas[index]
                    )
                    else {}
                )

                (
                    question,
                    alternatives,
                    keywords,
                ) = self._parse_qa_fields(
                    document
                )

                # ----------------------------------------------------------
                # Metadata question fallback.
                # ----------------------------------------------------------

                if not question:

                    question = str(
                        metadata.get(
                            "question",
                            "",
                        )
                    ).strip()

                candidate_texts = (
                    [question]
                    + alternatives
                )

                # ==========================================================
                # EXACT MATCH
                # ==========================================================

                for candidate in candidate_texts:

                    if not candidate:

                        continue

                    candidate_norm = (
                        self._normalize_text(
                            candidate
                        )
                    )

                    if (
                        candidate_norm
                        and candidate_norm
                        == query_norm
                    ):

                        return (
                            document,
                            metadata,
                            100.0,
                            "exact question/alternative match",
                        )

                # ==========================================================
                # TOKEN MATCHING
                # ==========================================================

                candidate_tokens = set()

                for candidate in candidate_texts:

                    candidate_tokens.update(
                        self._meaningful_tokens(
                            candidate
                        )
                    )

                candidate_keyword_tokens = set()

                for keyword in keywords:

                    candidate_keyword_tokens.update(
                        self._meaningful_tokens(
                            keyword
                        )
                    )

                if not query_tokens:

                    continue

                question_overlap = (
                    self._weighted_overlap(
                        query_tokens,
                        candidate_tokens,
                    )
                )

                keyword_overlap = (
                    self._weighted_overlap(
                        query_tokens,
                        candidate_keyword_tokens,
                    )
                )

                # ==========================================================
                # API SIGNAL
                # ==========================================================

                api_signal = 0.0

                qa_api_names = set(
                    re.findall(
                        r"\b(?:[A-Z]{2,}_[A-Za-z0-9_]+)\b",
                        document,
                    )
                )

                query_api_names = set(
                    re.findall(
                        r"\b(?:[A-Z]{2,}_[A-Za-z0-9_]+)\b",
                        query,
                    )
                )

                if (
                    query_api_names
                    & qa_api_names
                ):

                    api_signal = 0.30

                # ==========================================================
                # INTENT SIGNAL
                # ==========================================================

                intent_signal = (
                    self._intent_qa_signal(
                        intent,
                        question,
                        alternatives,
                        keywords,
                    )
                )

                # ==========================================================
                # COMBINED SCORE
                # ==========================================================

                score = (

                    question_overlap * 0.50

                    + keyword_overlap * 0.20

                    + intent_signal * 0.20

                    + api_signal
                )

                # ==========================================================
                # PHRASE BOOST
                # ==========================================================

                phrase_boost = (
                    self._phrase_similarity(
                        query_norm,
                        candidate_texts,
                    )
                )

                score += (
                    phrase_boost * 0.10
                )

                reason = (
                    "semantic/token match "
                    f"(score={score:.2f}, "
                    f"question_overlap="
                    f"{question_overlap:.2f})"
                )

                if (
                    best is None
                    or score > best[0]
                ):

                    best = (
                        score,
                        document,
                        metadata,
                        reason,
                    )

            # ==============================================================
            # NO CANDIDATE
            # ==============================================================

            if best is None:

                return None

            (
                score,
                document,
                metadata,
                reason,
            ) = best

            # ==============================================================
            # CONSERVATIVE THRESHOLD
            # ==============================================================

            question_overlap = (
                self._best_question_overlap(
                    query_tokens,
                    self._parse_qa_fields(
                        document
                    )[0:2],
                )
            )

            if (
                score >= 0.48
                and (
                    question_overlap >= 0.45
                    or score >= 0.60
                )
            ):

                return (
                    document,
                    metadata,
                    score,
                    reason,
                )

            logger.info(
                "No strong QA match. "
                "Best score=%.3f",
                score,
            )

            return None

        except Exception as exc:

            logger.warning(
                "QA collection search failed: %s",
                exc,
            )

            return None

    # ========================================================================
    # PARSE QA FIELDS
    # ========================================================================

    def _parse_qa_fields(
        self,
        document: str,
    ) -> Tuple[
        str,
        List[str],
        List[str],
    ]:

        question = ""

        alternatives: List[str] = []

        keywords: List[str] = []

        # --------------------------------------------------------------
        # Question
        # --------------------------------------------------------------

        match = re.search(
            r"Question:\s*(.*?)(?:\r?\n)"
            r"(?:\r?\n|Alternative Questions:)",
            document,
            re.I | re.S,
        )

        if match:

            question = (
                match.group(1)
                .strip()
            )

        # --------------------------------------------------------------
        # Alternative Questions
        # --------------------------------------------------------------

        alt_match = re.search(
            r"Alternative Questions:\s*(.*?)"
            r"(?:\r?\n\r?\n|Answer:)",
            document,
            re.I | re.S,
        )

        if alt_match:

            alternatives = [

                line.strip()[2:].strip()

                for line in (
                    alt_match
                    .group(1)
                    .splitlines()
                )

                if line.strip().startswith(
                    "-"
                )
            ]

        # --------------------------------------------------------------
        # Keywords
        # --------------------------------------------------------------

        keyword_match = re.search(
            r"Keywords:\s*(.*?)"
            r"(?:\r?\n\r?\n|Input:)",
            document,
            re.I | re.S,
        )

        if keyword_match:

            keywords = [

                item.strip()

                for item in (
                    keyword_match
                    .group(1)
                    .split(",")
                )

                if item.strip()
            ]

        return (
            question,
            alternatives,
            keywords,
        )

    # ========================================================================
    # TEXT NORMALIZATION
    # ========================================================================

    def _normalize_text(
        self,
        text: str,
    ) -> str:

        text = text.lower().strip()

        text = re.sub(
            r"[`*_#]",
            " ",
            text,
        )

        text = re.sub(
            r"[^a-z0-9_]+",
            " ",
            text,
        )

        text = re.sub(
            r"\s+",
            " ",
            text,
        )

        return text.strip()

    # ========================================================================
    # MEANINGFUL TOKENS
    # ========================================================================

    def _meaningful_tokens(
        self,
        text: str,
    ) -> set:

        normalized = (
            self._normalize_text(
                text
            )
        )

        tokens = set(
            normalized.split()
        )

        return {
            token
            for token in tokens
            if (
                len(token) >= 3
                and token not in self._QA_STOPWORDS
            )
        }

    # ========================================================================
    # WEIGHTED TOKEN OVERLAP
    # ========================================================================

    def _weighted_overlap(
        self,
        query_tokens: set,
        candidate_tokens: set,
    ) -> float:

        if (
            not query_tokens
            or not candidate_tokens
        ):

            return 0.0

        intersection = (
            query_tokens
            & candidate_tokens
        )

        recall = (
            len(intersection)
            / max(
                len(query_tokens),
                1,
            )
        )

        precision = (
            len(intersection)
            / max(
                len(candidate_tokens),
                1,
            )
        )

        return (
            recall * 0.75
        ) + (
            precision * 0.25
        )

    # ========================================================================
    # PHRASE SIMILARITY
    # ========================================================================

    def _phrase_similarity(
        self,
        query_norm: str,
        candidates: List[str],
    ) -> float:

        if not query_norm:

            return 0.0

        query_words = (
            query_norm.split()
        )

        best = 0.0

        for candidate in candidates:

            candidate_words = (
                self._normalize_text(
                    candidate
                ).split()
            )

            if not candidate_words:

                continue

            query_set = set(
                query_words
            )

            candidate_set = set(
                candidate_words
            )

            overlap = (
                len(
                    query_set
                    & candidate_set
                )
                / max(
                    len(query_set),
                    1,
                )
            )

            best = max(
                best,
                overlap,
            )

        return min(
            best,
            1.0,
        )

    # ========================================================================
    # BEST QUESTION OVERLAP
    # ========================================================================

    def _best_question_overlap(
        self,
        query_tokens: set,
        candidates: Tuple[
            str,
            List[str],
        ],
    ) -> float:

        question, alternatives = (
            candidates
        )

        best = 0.0

        for candidate in (
            [question]
            + alternatives
        ):

            tokens = (
                self._meaningful_tokens(
                    candidate
                )
            )

            if not tokens:

                continue

            overlap = (
                len(
                    query_tokens
                    & tokens
                )
                / max(
                    len(query_tokens),
                    1,
                )
            )

            best = max(
                best,
                overlap,
            )

        return best

    # ========================================================================
    # INTENT → QA SIGNAL
    # ========================================================================

    def _intent_qa_signal(
        self,
        intent: StructuredIntent,
        question: str,
        alternatives: List[str],
        keywords: List[str],
    ) -> float:

        qa_text = " ".join(
            [question]
            + alternatives
            + keywords
        ).lower()

        intent_values = (
            intent.operations
            + intent.object_types
            + intent.modules
            + intent.api_names
            + intent.constraints
        )

        if not intent_values:

            return 0.0

        matched = 0

        for value in intent_values:

            if (
                value
                and value.lower()
                in qa_text
            ):

                matched += 1

        return min(
            1.0,
            matched
            / max(
                len(intent_values),
                1,
            ),
        )

    # ========================================================================
    # QA LIST EXTRACTION
    # ========================================================================

    def _extract_qa_list(
        self,
        document: str,
        field_name: str,
    ) -> List[str]:

        next_fields = {

            "Header Files":
                r"(?:Module:|Keywords:)",

            "Related APIs":
                r"(?:Header Files:|Module:|Keywords:)",
        }

        terminator = next_fields.get(
            field_name,
            r"(?:Question:|Answer:|"
            r"Primary API:|Related APIs:|"
            r"Header Files:|Module:|"
            r"Keywords:|Input:|Output:|Code:)",
        )

        match = re.search(
            rf"{re.escape(field_name)}:"
            rf"\s*(.*?)(?=\r?\n"
            rf"(?:{terminator}))",
            document,
            re.I | re.S,
        )

        if not match:

            return []

        return [

            line.strip()[2:].strip()

            for line in (
                match
                .group(1)
                .splitlines()
            )

            if line.strip().startswith(
                "-"
            )
        ]

    # ========================================================================
    # EXTRACT APIs FROM QA
    # ========================================================================

    def _extract_apis_from_qa(
        self,
        document: str,
    ) -> List[str]:

        apis = []

        primary = re.search(
            r"Primary API:\s*(.*?)\r?\n",
            document,
            re.I,
        )

        if primary:

            apis.append(
                primary.group(1).strip()
            )

        related = (
            self._extract_qa_list(
                document,
                "Related APIs",
            )
        )

        apis.extend(
            related
        )

        return list(
            dict.fromkeys(
                api
                for api in apis
                if api
            )
        )

    # ========================================================================
    # GENERAL CHAT
    # ========================================================================

    def _general_chat(
        self,
        query: str,
    ) -> str:

        history = (
            self._format_chat_history()
        )

        prompt = (
            "Conversation history:\n"
            f"{history if history else '(none)'}"
            "\n\n"
            "Current user message:\n"
            f"{query}"
        )

        answer = self.llm.generate(
            GENERAL_CHAT_SYSTEM_PROMPT,
            prompt,
            temperature=0.3,
        )

        self.chat_history.append({
            "user": query,
            "assistant": answer,
        })

        # Keep only recent history.
        if len(
            self.chat_history
        ) > 20:

            self.chat_history = (
                self.chat_history[-20:]
            )

        return answer

    # ========================================================================
    # FORMAT CHAT HISTORY
    # ========================================================================

    def _format_chat_history(
        self,
        limit: int = 8,
    ) -> str:

        recent = (
            self.chat_history[-limit:]
        )

        lines = []

        for item in recent:

            lines.append(
                f"User: {item['user']}"
            )

            lines.append(
                f"Assistant: {item['assistant']}"
            )

        return "\n".join(
            lines
        )

    # ========================================================================
    # API INFORMATION
    # ========================================================================

    def get_api_info(
        self,
        api_name: str,
    ) -> Optional[str]:

        api = (
            self.database.get_api_by_name(
                api_name
            )
        )

        if not api:

            return None

        parts = [

            f"# {api.name}",

            f"\n**Type:** {api.type}",

            f"**Module:** {api.module}",

            f"**Header:** {api.header_file}",

            f"\n**Prototype:**\n"
            f"```c\n"
            f"{api.prototype}\n"
            f"```",
        ]

        if api.description:

            parts.append(
                f"\n**Description:**\n"
                f"{api.description}"
            )

        if api.parameters:

            parts.append(
                "\n**Parameters:**"
            )

            for param in api.parameters:

                direction = {

                    "I":
                        "Input",

                    "O":
                        "Output",

                    "OF":
                        "Output (Free)",
                }.get(
                    param.direction,
                    param.direction,
                )

                parts.append(
                    f"- `{param.name}` "
                    f"({direction}): "
                    f"{param.description or 'No description'}"
                )

        if api.return_description:

            parts.append(
                f"\n**Returns:** "
                f"{api.return_description}"
            )

        if api.constraints:

            parts.append(
                "\n**Constraints:**"
            )

            for constraint in (
                api.constraints
            ):

                parts.append(
                    f"- {constraint}"
                )

        if api.url:

            parts.append(
                f"\n**Documentation:** "
                f"{api.url}"
            )

        return "\n".join(
            parts
        )

    # ========================================================================
    # SEARCH APIs
    # ========================================================================

    def search_apis(
        self,
        keywords: List[str],
        module: Optional[str] = None,
        api_type: Optional[str] = None,
        limit: int = 10,
    ) -> List[ScoredAPI]:

        return (
            self.database.search_by_keywords(
                keywords=keywords,
                limit=limit,
                type_filter=api_type,
                module_filter=module,
                exclude_deprecated=True,
            )
        )

    # ========================================================================
    # DATABASE STATS
    # ========================================================================

    def get_database_stats(
        self,
    ) -> Dict[str, Any]:

        return {

            "total_apis":
                self.database.get_api_count(),

            "database_path":
                self.config.chromadb.persist_directory,
        }

    # ========================================================================
    # BUILD RESPONSE EXPLANATION
    # ========================================================================

    def _build_response_explanation(
        self,
        intent: StructuredIntent,
        apis: List[ScoredAPI],
        context: ContextPackage,
        code: Optional[GeneratedCode],
    ) -> str:

        parts = []

        if (
            intent.intent_type
            == IntentType.API_LOOKUP
        ):

            parts.append(
                f"Found {len(apis)} relevant "
                "Teamcenter ITK APIs for your query."
            )

        elif (
            intent.intent_type
            == IntentType.TASK_COMPLETION
        ):

            parts.append(
                "Here's how to accomplish "
                "your task using Teamcenter ITK APIs:"
            )

        elif (
            intent.intent_type
            == IntentType.EXPLANATION
        ):

            parts.append(
                "Here's the information about "
                "the relevant Teamcenter ITK APIs:"
            )

        elif (
            intent.intent_type
            == IntentType.COMPARISON
        ):

            parts.append(
                "Here's a comparison of "
                "the relevant Teamcenter ITK APIs:"
            )

        else:

            parts.append(
                "Here is the relevant "
                "Teamcenter ITK information:"
            )

        # --------------------------------------------------------------
        # Relevant APIs
        # --------------------------------------------------------------

        parts.append(
            "\n## Relevant APIs"
        )

        for scored_api in apis[:5]:

            api = scored_api.api

            parts.append(
                f"\n### `{api.name}`"
            )

            parts.append(
                f"- **Type:** {api.type}"
            )

            if api.description:

                description = (
                    api.description[:200]
                    + "..."
                    if len(
                        api.description
                    ) > 200
                    else api.description
                )

                parts.append(
                    f"- **Description:** "
                    f"{description}"
                )

            parts.append(
                f"- **Relevance Score:** "
                f"{scored_api.score:.1f}"
            )

        # --------------------------------------------------------------
        # Code explanation
        # --------------------------------------------------------------

        if code:

            parts.append(
                "\n## Code Explanation"
            )

            parts.append(
                code.explanation
            )

        return "\n".join(
            parts
        )

    # ========================================================================
    # SESSION HISTORY
    # ========================================================================

    def _record_session(
        self,
        query: str,
        intent: StructuredIntent,
        apis: List[ScoredAPI],
        code: Optional[GeneratedCode],
    ):

        self.session_history.append({

            "timestamp":
                datetime.now().isoformat(),

            "query":
                query,

            "intent_type":
                intent.intent_type.value,

            "apis_found": [
                api.api.name
                for api in apis[:5]
            ],

            "code_generated":
                code is not None,
        })

        if len(
            self.session_history
        ) > 50:

            self.session_history = (
                self.session_history[-50:]
            )

    # ========================================================================
    # BACKWARD COMPATIBILITY
    # ========================================================================

    def process(
        self,
        user_query: str,
    ) -> AgentResponse:

        return self.process_query(
            user_query
        )


# ============================================================================
# FACTORY FUNCTION
# ============================================================================

def create_orchestrator(
    db_path: Optional[str] = None,
    llm_provider: str = "openai",
    model_name: str = "gpt-4",
) -> "Orchestrator":
    """
    Factory function kept compatible with the existing project.
    """

    from ..config import (
        ChromaDBConfig,
        LLMConfig,
    )

    resolved_path = (
        db_path
        or str(
            Path(__file__).parent.parent.parent
            / "chroma_db"
        )
    )

    config = AgentConfig(

        chromadb=ChromaDBConfig(
            persist_directory=resolved_path
        ),

        llm=LLMConfig(
            provider=llm_provider,
            model_name=model_name,
        ),
    )

    return Orchestrator(
        config
    )

