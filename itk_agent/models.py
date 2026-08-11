 
"""
Data models for the ITK Agentic AI System.
Defines structures for APIs, intents, context packages, and code generation.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from enum import Enum
import json


class IntentType(Enum):
    """Types of user intents."""
    API_LOOKUP = "API_LOOKUP"
    TASK_COMPLETION = "TASK_COMPLETION"
    EXPLANATION = "EXPLANATION"
    COMPARISON = "COMPARISON"
    UNKNOWN = "UNKNOWN"


class APIType(Enum):
    """Types of ITK APIs."""
    FUNCTION = "function"
    MACRO = "macro"
    STRUCT = "struct"
    ENUM = "enum"
    TYPEDEF = "typedef"


@dataclass
class APIParameter:
    """Represents an ITK API parameter."""
    
    name: str
    type: Optional[str] = None
    direction: str = "I"  # I=Input, O=Output, OF=Output Free
    description: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "type": self.type,
            "direction": self.direction,
            "description": self.description
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "APIParameter":
        return cls(
            name=data.get("name", ""),
            type=data.get("type"),
            direction=data.get("direction", "I"),
            description=data.get("description", "")
        )


@dataclass
class ITKApi:
    """Represents an ITK API (function, macro, struct, enum)."""
    
    id: str
    name: str
    type: str  # function, macro, struct, enum
    module: str
    header_file: str
    url: str
    prototype: str
    description: str
    parameters: List[APIParameter] = field(default_factory=list)
    return_type: Optional[str] = None
    return_description: Optional[str] = None
    constraints: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)
    code_snippet: str = ""
    related_links: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    deprecated: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "module": self.module,
            "header_file": self.header_file,
            "url": self.url,
            "prototype": self.prototype,
            "description": self.description,
            "parameters": [p.to_dict() for p in self.parameters],
            "return_type": self.return_type,
            "return_description": self.return_description,
            "constraints": self.constraints,
            "notes": self.notes,
            "code_snippet": self.code_snippet,
            "related_links": self.related_links,
            "tags": self.tags,
            "metadata": self.metadata,
            "deprecated": self.deprecated
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ITKApi":
        """Create from dictionary."""
        parameters = [
            APIParameter.from_dict(p) for p in data.get("parameters", [])
        ]
        return cls(
            id=data.get("id", ""),
            name=data.get("name", ""),
            type=data.get("type", "function"),
            module=data.get("module", ""),
            header_file=data.get("header_file", ""),
            url=data.get("url", ""),
            prototype=data.get("prototype", ""),
            description=data.get("description", ""),
            parameters=parameters,
            return_type=data.get("return_type"),
            return_description=data.get("return_description"),
            constraints=data.get("constraints", []),
            notes=data.get("notes", []),
            code_snippet=data.get("code_snippet", ""),
            related_links=data.get("related_links", []),
            tags=data.get("tags", []),
            metadata=data.get("metadata", {}),
            deprecated=data.get("deprecated", False)
        )
    
    def get_searchable_text(self) -> str:
        """Generate searchable text from API fields."""
        parts = [
            self.name,
            self.description,
            self.prototype,
            " ".join(p.name for p in self.parameters),
            " ".join(self.constraints),
            " ".join(self.notes)
        ]
        return " ".join(filter(None, parts))


@dataclass
class StructuredIntent:
    """Parsed user intent with structured components."""
    
    intent_type: IntentType = IntentType.UNKNOWN
    operations: List[str] = field(default_factory=list)
    object_types: List[str] = field(default_factory=list)
    modules: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    constraints: List[str] = field(default_factory=list)
    api_names: List[str] = field(default_factory=list)  # Explicit API names mentioned
    raw_query: str = ""
    confidence: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "intent_type": self.intent_type.value,
            "operations": self.operations,
            "object_types": self.object_types,
            "modules": self.modules,
            "keywords": self.keywords,
            "constraints": self.constraints,
            "api_names": self.api_names,
            "raw_query": self.raw_query,
            "confidence": self.confidence
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StructuredIntent":
        return cls(
            intent_type=IntentType(data.get("intent_type", "UNKNOWN")),
            operations=data.get("operations", []),
            object_types=data.get("object_types", []),
            modules=data.get("modules", []),
            keywords=data.get("keywords", []),
            constraints=data.get("constraints", []),
            api_names=data.get("api_names", []),
            raw_query=data.get("raw_query", ""),
            confidence=data.get("confidence", 0.0)
        )


@dataclass
class ScoredAPI:
    """API with relevance score."""
    
    api: ITKApi
    score: float
    match_reasons: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "api": self.api.to_dict(),
            "score": self.score,
            "match_reasons": self.match_reasons
        }


@dataclass
class CodePattern:
    """Reusable ITK code pattern."""
    
    id: str
    pattern_name: str
    description: str
    apis_used: List[str]
    use_case: str
    code_template: str
    prerequisites: List[str] = field(default_factory=list)
    cleanup_steps: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "pattern_name": self.pattern_name,
            "description": self.description,
            "apis_used": self.apis_used,
            "use_case": self.use_case,
            "code_template": self.code_template,
            "prerequisites": self.prerequisites,
            "cleanup_steps": self.cleanup_steps
        }


@dataclass
class ContextPackage:
    """Complete context for code generation."""
    
    primary_apis: List[ITKApi] = field(default_factory=list)
    supporting_apis: List[ITKApi] = field(default_factory=list)
    call_sequence: List[str] = field(default_factory=list)
    headers_needed: List[str] = field(default_factory=list)
    prerequisites: List[str] = field(default_factory=list)
    cleanup_required: List[str] = field(default_factory=list)
    code_pattern: Optional[CodePattern] = None
    constraints: List[str] = field(default_factory=list)
    user_query: str = ""
    intent: Optional[StructuredIntent] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "primary_apis": [a.to_dict() for a in self.primary_apis],
            "supporting_apis": [a.to_dict() for a in self.supporting_apis],
            "call_sequence": self.call_sequence,
            "headers_needed": self.headers_needed,
            "prerequisites": self.prerequisites,
            "cleanup_required": self.cleanup_required,
            "code_pattern": self.code_pattern.to_dict() if self.code_pattern else None,
            "constraints": self.constraints,
            "user_query": self.user_query,
            "intent": self.intent.to_dict() if self.intent else None
        }


@dataclass
class GeneratedCode:
    """Generated ITK C/C++ code with metadata."""
    
    code: str
    explanation: str
    apis_used: List[str]
    headers: List[str]
    function_name: str
    warnings: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "explanation": self.explanation,
            "apis_used": self.apis_used,
            "headers": self.headers,
            "function_name": self.function_name,
            "warnings": self.warnings
        }


@dataclass
class AgentResponse:
    """Final response from the agent system."""
    
    success: bool
    explanation: str
    generated_code: Optional[GeneratedCode] = None
    apis_found: List[ScoredAPI] = field(default_factory=list)
    error_message: Optional[str] = None
    debug_info: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "explanation": self.explanation,
            "generated_code": self.generated_code.to_dict() if self.generated_code else None,
            "apis_found": [a.to_dict() for a in self.apis_found],
            "error_message": self.error_message,
            "debug_info": self.debug_info
        }
