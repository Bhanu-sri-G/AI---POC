 
"""
ChromaDB database layer for ITK API storage and retrieval.
Uses metadata-only filtering (no embeddings) for structured search.
"""

import chromadb
from chromadb.config import Settings
import json
import re

import logging
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict

from .config import AgentConfig
from .models import ITKApi, APIParameter, ScoredAPI, CodePattern


logger = logging.getLogger(__name__)


class ITKDatabase:
    """
    ChromaDB-based storage for ITK APIs with structured retrieval.
    
    Collections:
    - itk_apis: Primary API storage with full metadata
    - api_keywords: Inverted keyword index for fast lookup
    - code_patterns: Reusable code patterns (future use)
    """
    
    def __init__(self, config: AgentConfig):
        self.config = config
        self.db_config = config.chromadb
        
        # Initialize ChromaDB client with persistence (new API)
        if self.db_config.persist_directory:
            self.client = chromadb.PersistentClient(
                path=self.db_config.persist_directory,
                settings=Settings(anonymized_telemetry=False)
            )
        else:
            self.client = chromadb.Client(
                settings=Settings(anonymized_telemetry=False)
            )
        
        # Get or create collections
        self.apis_collection = self.client.get_or_create_collection(
            name=self.db_config.collection_apis,
            metadata={"description": "ITK API metadata storage"},
           
        )
        
        self.keywords_collection = self.client.get_or_create_collection(
            name=self.db_config.collection_keywords,
            metadata={"description": "Keyword inverted index"},
            
        )
        
        self.patterns_collection = self.client.get_or_create_collection(
            name=self.db_config.collection_patterns,
            metadata={"description": "Code patterns storage"},
          
        )
        
        self.qa_collection = self.client.get_or_create_collection(
            name="itk_code_examples",
            metadata={"description": "ITK Question Answer Code Examples"},
            
        )
                
        logger.info(f"ChromaDB initialized at {self.db_config.persist_directory}")
    
    def persist(self):
        """Persist database to disk (auto-persists with PersistentClient)."""
        # PersistentClient auto-persists, no manual call needed
        logger.info("Database changes saved")
    
    # =========================================================================
    # API Storage Methods
    # =========================================================================
    
    def add_api(self, api: ITKApi) -> None:
        """
        Add a single API to the database.
        Also indexes keywords for fast retrieval.
        """
        # Create searchable document text
        document = api.get_searchable_text()
        
        # Prepare metadata (ChromaDB requires flat structure)
        metadata = {
            "name": api.name,
            "type": api.type,
            "module": api.module,
            "header_file": api.header_file,
            "prototype": api.prototype[:500] if api.prototype else "",  # Truncate for metadata limits
            "description": api.description[:1000] if api.description else "",
            "return_type": api.return_type or "",
            "deprecated": api.deprecated,
            "parameters_json": json.dumps([p.to_dict() for p in api.parameters]),
            "constraints_json": json.dumps(api.constraints),
            "notes_json": json.dumps(api.notes),
            "url": api.url
        }
        
        # Add to APIs collection
        self.apis_collection.upsert(
            ids=[api.id],
            documents=[document],
            metadatas=[metadata]
        )
        
        # Extract and index keywords
        keywords = self._extract_keywords(api)
        self._index_keywords(api.id, api.name, keywords)
        
        logger.debug(f"Added API: {api.name}")
    
    def add_apis_bulk(self, apis: List[ITKApi]) -> int:
        """
        Add multiple APIs in bulk.
        Returns count of APIs added.
        """
        if not apis:
            return 0
        
        ids = []
        documents = []
        metadatas = []
        
        for api in apis:
            ids.append(api.id)
            documents.append(api.get_searchable_text())
            metadatas.append({
                "name": api.name,
                "type": api.type,
                "module": api.module,
                "header_file": api.header_file,
                "prototype": api.prototype[:500] if api.prototype else "",
                "description": api.description[:1000] if api.description else "",
                "return_type": api.return_type or "",
                "deprecated": api.deprecated,
                "parameters_json": json.dumps([p.to_dict() for p in api.parameters]),
                "constraints_json": json.dumps(api.constraints),
                "notes_json": json.dumps(api.notes),
                "url": api.url
            })
        
        # Bulk upsert to APIs collection
        self.apis_collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas
        )
        
        # Index keywords for all APIs
        for api in apis:
            keywords = self._extract_keywords(api)
            self._index_keywords(api.id, api.name, keywords)
        
        logger.info(f"Bulk added {len(apis)} APIs")
        return len(apis)
    def add_qa_example(
        self,
        qa_id: str,
        document: str,
        metadata: dict
    ) -> None:
        """
        Store one Question/Answer example.
        """

        self.qa_collection.upsert(
            ids=[qa_id],
            documents=[document],
            metadatas=[metadata]
        )
    def add_qa_examples_bulk(
        self,
        ids,
        documents,
        metadatas
    ) -> int:
        """
        Bulk insert QA examples.
        """

        self.qa_collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas
        )

        logger.info(f"Added {len(ids)} QA examples")

        return len(ids)
    
    def get_api_by_id(self, api_id: str) -> Optional[ITKApi]:
        """Retrieve API by ID."""
        result = self.apis_collection.get(ids=[api_id], include=["metadatas"])
        
        if not result["ids"]:
            return None
        
        return self._metadata_to_api(api_id, result["metadatas"][0])
    
    def get_api_by_name(self, name: str) -> Optional[ITKApi]:
        """Retrieve API by exact name match."""
        result = self.apis_collection.get(
            where={"name": {"$eq": name}},
            include=["metadatas"]
        )
        
        if not result["ids"]:
            return None
        
        return self._metadata_to_api(result["ids"][0], result["metadatas"][0])
    
    def get_apis_by_names(self, names: List[str]) -> List[ITKApi]:
        """Retrieve multiple APIs by names."""
        apis = []
        for name in names:
            api = self.get_api_by_name(name)
            if api:
                apis.append(api)
        return apis
    
    # =========================================================================
    # Search Methods (No Embeddings - Structured Only)
    # =========================================================================
    
    def search_by_keywords(
        self,
        keywords: List[str],
        limit: int = 10,
        type_filter: Optional[str] = None,
        module_filter: Optional[str] = None,
        exclude_deprecated: bool = True
    ) -> List[ScoredAPI]:
        """
        Search APIs using keyword matching.
        
        Strategy:
        1. Look up keywords in inverted index
        2. Aggregate scores by API
        3. Apply filters
        4. Return ranked results
        """
        if not keywords:
            return []
        
        # Normalize keywords
        normalized_keywords = [k.lower().strip() for k in keywords if k.strip()]
        
        if not normalized_keywords:
            return []
        
        # Query keyword index
        keyword_results = self.keywords_collection.get(
            where={"keyword": {"$in": normalized_keywords}},
            include=["metadatas"]
        )
        
        # Aggregate scores by API ID
        api_scores: Dict[str, Tuple[float, List[str]]] = defaultdict(lambda: (0.0, []))
        
        for i, meta in enumerate(keyword_results.get("metadatas", [])):
            api_id = meta.get("api_id")
            weight = meta.get("weight", 0.5)
            keyword = meta.get("keyword", "")
            api_name = meta.get("api_name", "")
            
            current_score, reasons = api_scores[api_id]
            api_scores[api_id] = (
                current_score + weight,
                reasons + [f"Matched keyword: {keyword}"]
            )
        
        if not api_scores:
            # Fall back to document search
            return self._search_by_document_contains(
                normalized_keywords, limit, type_filter, module_filter, exclude_deprecated
            )
        
        # Get full API details for matched IDs
        api_ids = list(api_scores.keys())
        
        # Build filter conditions
        where_conditions = []
        
        if type_filter:
            where_conditions.append({"type": {"$eq": type_filter}})
        
        if module_filter:
            where_conditions.append({"module": {"$eq": module_filter}})
        
        if exclude_deprecated:
            where_conditions.append({"deprecated": {"$eq": False}})
        
        # Construct where clause
        where = None
        if len(where_conditions) == 1:
            where = where_conditions[0]
        elif len(where_conditions) > 1:
            where = {"$and": where_conditions}
        
        # Get APIs with filters
        apis_result = self.apis_collection.get(
            ids=api_ids,
            where=where,
            include=["metadatas"]
        )
        
        # Build scored results
        scored_apis = []
        for i, api_id in enumerate(apis_result.get("ids", [])):
            if api_id in api_scores:
                score, reasons = api_scores[api_id]
                api = self._metadata_to_api(api_id, apis_result["metadatas"][i])
                scored_apis.append(ScoredAPI(
                    api=api,
                    score=score,
                    match_reasons=reasons
                ))
        
        # Sort by score descending
        scored_apis.sort(key=lambda x: x.score, reverse=True)
        
        return scored_apis[:limit]
    def search_qa_examples(
        self,
        keywords: List[str],
        limit: int = 1
    ):
        """
        Search QA examples using keyword scoring.
        Returns the document matching the highest number of keywords.
        """
        
        
        # Get all QA documents
        result = self.qa_collection.get(
            include=["documents", "metadatas"]
        )

        if not result["ids"]:
            return {}

        best_index = -1
        best_score = 0

        for i, document in enumerate(result["documents"]):

            text = document.lower()
            score = 0

            for keyword in keywords:
                if keyword.lower() in text:
                    score += 1

            if score > best_score:
                best_score = score
                best_index = i
        # Require at least 3 keyword matches
        if best_score < 3:
            return {}
        if best_index == -1:
            return {}

        return {
            "ids": [result["ids"][best_index]],
            "documents": [result["documents"][best_index]],
            "metadatas": [result["metadatas"][best_index]]
        }
    def _search_by_document_contains(
        self,
        keywords: List[str],
        limit: int,
        type_filter: Optional[str],
        module_filter: Optional[str],
        exclude_deprecated: bool
    ) -> List[ScoredAPI]:
        """
        Fallback search using document contains.
        ChromaDB where_document supports $contains for substring matching.
        """
        results = []
        
        for keyword in keywords:
            # Build filter
            where_conditions = []
            
            if type_filter:
                where_conditions.append({"type": {"$eq": type_filter}})
            
            if module_filter:
                where_conditions.append({"module": {"$eq": module_filter}})
            
            if exclude_deprecated:
                where_conditions.append({"deprecated": {"$eq": False}})
            
            where = None
            if len(where_conditions) == 1:
                where = where_conditions[0]
            elif len(where_conditions) > 1:
                where = {"$and": where_conditions}
            
            # Search with document contains
            search_result = self.apis_collection.get(
                where=where,
                where_document={"$contains": keyword},
                include=["metadatas"]
            )
            
            for i, api_id in enumerate(search_result.get("ids", [])):
                api = self._metadata_to_api(api_id, search_result["metadatas"][i])
                # Check if already in results
                existing = next((r for r in results if r.api.id == api_id), None)
                if existing:
                    existing.score += 0.5
                    existing.match_reasons.append(f"Contains: {keyword}")
                else:
                    results.append(ScoredAPI(
                        api=api,
                        score=0.5,
                        match_reasons=[f"Contains: {keyword}"]
                    ))
        
        results.sort(key=lambda x: x.score, reverse=True)
        return results[:limit]
    
    def search_by_metadata(
        self,
        type_filter: Optional[str] = None,
        module_filter: Optional[str] = None,
        header_filter: Optional[str] = None,
        exclude_deprecated: bool = True,
        limit: int = 50
    ) -> List[ITKApi]:
        """
        Search APIs by metadata filters only.
        Useful for browsing by module or type.
        """
        where_conditions = []
        
        if type_filter:
            where_conditions.append({"type": {"$eq": type_filter}})
        
        if module_filter:
            where_conditions.append({"module": {"$eq": module_filter}})
        
        if header_filter:
            where_conditions.append({"header_file": {"$eq": header_filter}})
        
        if exclude_deprecated:
            where_conditions.append({"deprecated": {"$eq": False}})
        
        where = None
        if len(where_conditions) == 1:
            where = where_conditions[0]
        elif len(where_conditions) > 1:
            where = {"$and": where_conditions}
        
        result = self.apis_collection.get(
            where=where,
            include=["metadatas"],
            limit=limit
        )
        
        apis = []
        for i, api_id in enumerate(result.get("ids", [])):
            apis.append(self._metadata_to_api(api_id, result["metadatas"][i]))
        
        return apis
    
    def get_all_apis(self, limit: int = 1000) -> List[ITKApi]:
        """Retrieve all APIs (with limit for safety)."""
        result = self.apis_collection.get(
            include=["metadatas"],
            limit=limit
        )
        
        apis = []
        for i, api_id in enumerate(result.get("ids", [])):
            apis.append(self._metadata_to_api(api_id, result["metadatas"][i]))
        
        return apis
    
    def get_api_count(self) -> int:
        """Get total number of APIs in database."""
        return self.apis_collection.count()
    
    # =========================================================================
    # Code Patterns Methods
    # =========================================================================
    
    def add_code_pattern(self, pattern: CodePattern) -> None:
        """Add a code pattern to the database."""
        document = f"{pattern.pattern_name} {pattern.description} {pattern.use_case}"
        
        metadata = {
            "pattern_name": pattern.pattern_name,
            "apis_used": ",".join(pattern.apis_used),
            "use_case": pattern.use_case,
            "code_template": pattern.code_template[:2000],
            "prerequisites_json": json.dumps(pattern.prerequisites),
            "cleanup_json": json.dumps(pattern.cleanup_steps)
        }
        
        self.patterns_collection.upsert(
            ids=[pattern.id],
            documents=[document],
            metadatas=[metadata]
        )
    
    def find_pattern_by_apis(self, api_names: List[str]) -> Optional[CodePattern]:
        """Find a code pattern that uses the given APIs."""
        if not api_names:
            return None
        
        # Search for patterns containing these APIs
        for api_name in api_names:
            result = self.patterns_collection.get(
                where_document={"$contains": api_name},
                include=["metadatas"]
            )
            
            if result["ids"]:
                meta = result["metadatas"][0]
                return CodePattern(
                    id=result["ids"][0],
                    pattern_name=meta.get("pattern_name", ""),
                    description="",
                    apis_used=meta.get("apis_used", "").split(","),
                    use_case=meta.get("use_case", ""),
                    code_template=meta.get("code_template", ""),
                    prerequisites=json.loads(meta.get("prerequisites_json", "[]")),
                    cleanup_steps=json.loads(meta.get("cleanup_json", "[]"))
                )
        
        return None
    
    # =========================================================================
    # Private Helper Methods
    # =========================================================================
    def extract_code(
        self,
        document: str
    ) -> str:
        """
        Extract only the Code section from a QA document.
        """

        start = document.find("Code:")

        if start == -1:
            return ""

        code = document[start + len("Code:"):]

        end_marker = "=========================================================\nQUESTION END"

        end = code.find(end_marker)

        if end != -1:
            code = code[:end]

        return code.strip()
    def _extract_keywords(self, api: ITKApi) -> Dict[str, float]:
        """
        Extract keywords from an API with weights.
        
        Returns: Dict[keyword, weight]
        - Name parts: weight 1.0
        - Description words: weight 0.7
        - Parameter names: weight 0.5
        """
        keywords: Dict[str, float] = {}
        stopwords = set(self.config.stopwords)
        
        # Extract from name (highest weight)
        name_parts = self._tokenize(api.name)
        for part in name_parts:
            if part not in stopwords and len(part) > 2:
                keywords[part] = max(keywords.get(part, 0), 1.0)
        
        # Extract from description
        desc_parts = self._tokenize(api.description)
        for part in desc_parts:
            if part not in stopwords and len(part) > 2:
                keywords[part] = max(keywords.get(part, 0), 0.7)
        
        # Extract from parameters
        for param in api.parameters:
            param_parts = self._tokenize(param.name)
            for part in param_parts:
                if part not in stopwords and len(part) > 2:
                    keywords[part] = max(keywords.get(part, 0), 0.5)
        
        # Add operation synonyms
        operation_synonyms = {
            "ask": ["get", "retrieve", "fetch", "query"],
            "set": ["update", "modify", "change", "assign"],
            "delete": ["remove", "destroy", "clear", "erase"],
            "save": ["store", "persist", "commit", "write"],
            "load": ["read", "fetch", "retrieve", "open"],
            "lock": ["acquire", "reserve", "hold"],
            "unlock": ["release", "free"],
            "refresh": ["reload", "update", "sync"],
            "bulk": ["batch", "multiple", "mass"],
            "create": ["new", "initialize", "make", "construct"]
        }
        
        for keyword in list(keywords.keys()):
            if keyword in operation_synonyms:
                for synonym in operation_synonyms[keyword]:
                    keywords[synonym] = max(keywords.get(synonym, 0), 0.6)
        
        return keywords
    
    def _tokenize(self, text: str) -> List[str]:
        """
        Tokenize text into keywords.
        Handles camelCase and snake_case.
        """
        if not text:
            return []
        
        # Split by underscores
        parts = text.split("_")
        
        # Further split camelCase
        tokens = []
        for part in parts:
            # Split camelCase: "askName" -> ["ask", "Name"]
            camel_parts = re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?=[A-Z][a-z]|\d|\W|$)|\d+', part)
            tokens.extend(camel_parts)
        
        # Normalize to lowercase
        return [t.lower() for t in tokens if t]
    
    def _index_keywords(
        self,
        api_id: str,
        api_name: str,
        keywords: Dict[str, float]
    ) -> None:
        """Index keywords in the keywords collection."""
        if not keywords:
            return
        
        ids = []
        documents = []
        metadatas = []
        
        for keyword, weight in keywords.items():
            keyword_id = f"{api_id}_{keyword}"
            ids.append(keyword_id)
            documents.append(keyword)
            metadatas.append({
                "keyword": keyword,
                "api_id": api_id,
                "api_name": api_name,
                "weight": weight,
                "source": "extracted"
            })
        
        self.keywords_collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas
        )
    
    def _metadata_to_api(self, api_id: str, metadata: Dict[str, Any]) -> ITKApi:
        """Convert ChromaDB metadata back to ITKApi object."""
        # Parse JSON fields
        parameters = []
        try:
            params_json = metadata.get("parameters_json", "[]")
            params_list = json.loads(params_json)
            parameters = [APIParameter.from_dict(p) for p in params_list]
        except (json.JSONDecodeError, TypeError):
            pass
        
        constraints = []
        try:
            constraints = json.loads(metadata.get("constraints_json", "[]"))
        except (json.JSONDecodeError, TypeError):
            pass
        
        notes = []
        try:
            notes = json.loads(metadata.get("notes_json", "[]"))
        except (json.JSONDecodeError, TypeError):
            pass
        
        return ITKApi(
            id=api_id,
            name=metadata.get("name", ""),
            type=metadata.get("type", "function"),
            module=metadata.get("module", ""),
            header_file=metadata.get("header_file", ""),
            url=metadata.get("url", ""),
            prototype=metadata.get("prototype", ""),
            description=metadata.get("description", ""),
            parameters=parameters,
            return_type=metadata.get("return_type") or None,
            return_description=None,
            constraints=constraints,
            notes=notes,
            deprecated=metadata.get("deprecated", False)
        )
    
    def clear_all(self) -> None:
        """Clear all data from all collections. Use with caution!"""
        # Delete and recreate collections
        self.client.delete_collection(self.db_config.collection_apis)
        self.client.delete_collection(self.db_config.collection_keywords)
        self.client.delete_collection(self.db_config.collection_patterns)
        try:
            self.client.delete_collection("itk_code_examples")
        except Exception:
            pass
        self.apis_collection = self.client.create_collection(
            name=self.db_config.collection_apis,
            metadata={"description": "ITK API metadata storage"}
        )
        
        self.keywords_collection = self.client.create_collection(
            name=self.db_config.collection_keywords,
            metadata={"description": "Keyword inverted index"}
        )
        
        self.patterns_collection = self.client.create_collection(
            name=self.db_config.collection_patterns,
            metadata={"description": "Code patterns storage"}
        )
        self.qa_collection = self.client.create_collection(
            name="itk_code_examples",
            metadata={"description": "ITK Question Answer Code Examples"}
        )
        
        logger.warning("All collections cleared")
