"""
Data models for ITK API documentation extraction
"""
from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field, HttpUrl
from enum import Enum


class APIType(str, Enum):
    """Types of API elements"""
    FUNCTION = "function"
    METHOD = "method"
    CLASS = "class"
    INTERFACE = "interface"
    CONSTANT = "constant"
    ENUM = "enum"


class RelationType(str, Enum):
    """Types of relationships between API elements"""
    INHERITS_FROM = "inherits_from"
    USES = "uses"
    CALLS = "calls"
    RETURNS = "returns"
    PARAMETER_OF = "parameter_of"
    BELONGS_TO_MODULE = "belongs_to_module"
    RELATED_TO = "related_to"
    REFERENCES = "references"


class Parameter(BaseModel):
    """API parameter model"""
    name: str
    type: Optional[str] = None
    direction: Optional[str] = None  # I, O, OF, IF, I/O etc.
    description: Optional[str] = None
    default_value: Optional[str] = None
    required: bool = True


class APIElement(BaseModel):
    """Model for an API element"""
    id: str = Field(..., description="Unique identifier for the API element")
    name: str = Field(..., description="Name of the API element")
    api_type: APIType
    module: Optional[str] = None
    description: Optional[str] = None
    parameters: List[Parameter] = Field(default_factory=list)
    return_type: Optional[str] = None
    return_description: Optional[str] = None
    url: Optional[str] = None
    code_snippet: Optional[str] = None
    examples: List[str] = Field(default_factory=list)
    related_links: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    deprecated: bool = False
    since_version: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Relationship(BaseModel):
    """Model for relationships between API elements"""
    source_id: str
    target_id: str
    relation_type: RelationType
    description: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class KnowledgeGraph(BaseModel):
    """Model for the complete knowledge graph"""
    nodes: List[APIElement] = Field(default_factory=list)
    edges: List[Relationship] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class VectorDBDocument(BaseModel):
    """Model for vector database document"""
    id: str
    content: str = Field(..., description="The main text content to be embedded")
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    
class GraphDBNode(BaseModel):
    """Model for graph database node"""
    id: str
    label: str
    properties: Dict[str, Any] = Field(default_factory=dict)


class GraphDBEdge(BaseModel):
    """Model for graph database edge"""
    source: str
    target: str
    type: str
    properties: Dict[str, Any] = Field(default_factory=dict)


class ExtractionResult(BaseModel):
    """Complete extraction result"""
    url: str
    title: Optional[str] = None
    api_elements: List[APIElement] = Field(default_factory=list)
    knowledge_graph: KnowledgeGraph
    extraction_timestamp: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
