"""
JSON formatter for vector and graph database outputs
"""
import json
import logging
from typing import List, Dict, Any
from datetime import datetime
from src.models import (
    APIElement, KnowledgeGraph, VectorDBDocument, 
    GraphDBNode, GraphDBEdge, ExtractionResult
)


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class JSONFormatter:
    """Formatter for creating JSON outputs for vector and graph databases"""
    
    def __init__(self, config: Dict):
        """
        Initialize the JSON formatter
        
        Args:
            config: Configuration dictionary
        """
        self.config = config.get('output', {})
        self.vector_config = config.get('vector_db', {})
        self.graph_config = config.get('graph_db', {})
        self.chunk_size = self.config.get('chunk_size', 512)
        self.chunk_overlap = self.config.get('chunk_overlap', 50)
        self.metadata_fields = self.vector_config.get('metadata_fields', [])
        
    def format_for_vector_db(self, api_elements: List[APIElement], 
                            knowledge_graph: KnowledgeGraph) -> List[Dict[str, Any]]:
        """
        Format API elements for vector database (embeddings)
        
        Args:
            api_elements: List of API elements
            knowledge_graph: Knowledge graph with relationships
            
        Returns:
            List of documents formatted for vector DB
        """
        documents = []
        
        for api in api_elements:
            try:
                # Create main document for the API
                main_doc = self._create_vector_document(api, knowledge_graph)
                documents.append(main_doc)
                
                # Create additional documents for chunked content if needed
                if api.description and len(api.description) > self.chunk_size:
                    try:
                        chunked_docs = self._chunk_content(api, knowledge_graph)
                        documents.extend(chunked_docs)
                    except (MemoryError, Exception) as e:
                        logger.warning(f"Skipping chunking for {api.name}: {e}")
                        continue
            except (MemoryError, Exception) as e:
                logger.error(f"Error formatting {api.name} for vector DB: {e}")
                continue
        
        logger.info(f"Created {len(documents)} vector database documents")
        return documents
    
    def _create_vector_document(self, api: APIElement, 
                               knowledge_graph: KnowledgeGraph) -> Dict[str, Any]:
        """Create a single vector database document"""
        # Build content string optimized for embeddings
        content_parts = []
        
        # Add API signature
        content_parts.append(f"API: {api.name}")
        
        if api.api_type:
            content_parts.append(f"Type: {api.api_type.value}")
        
        if api.module:
            content_parts.append(f"Module: {api.module}")
        
        # Add description
        if api.description:
            content_parts.append(f"Description: {api.description}")
        
        # Add parameters
        if api.parameters:
            params_str = ", ".join([
                f"{p.name}" + (f": {p.type}" if p.type else "") 
                for p in api.parameters
            ])
            content_parts.append(f"Parameters: {params_str}")
            
            # Add parameter descriptions
            for param in api.parameters:
                if param.description:
                    content_parts.append(f"  - {param.name}: {param.description}")
        
        # Add return type
        if api.return_type:
            content_parts.append(f"Returns: {api.return_type}")
            if api.return_description:
                content_parts.append(f"  {api.return_description}")
        
        # Add code snippet
        if api.code_snippet:
            content_parts.append(f"Example:\n{api.code_snippet}")
        
        # Add related APIs
        related_apis = self._get_related_apis(api.id, knowledge_graph)
        if related_apis:
            content_parts.append(f"Related APIs: {', '.join(related_apis)}")
        
        content = "\n".join(content_parts)
        
        # Build metadata
        metadata = {
            'id': api.id,
            'name': api.name,
            'type': api.api_type.value,
            'url': api.url or ""
        }
        
        if api.module:
            metadata['module'] = api.module
        
        if api.parameters:
            metadata['parameters'] = [p.name for p in api.parameters]
        
        if api.return_type:
            metadata['return_type'] = api.return_type
        
        if api.tags:
            metadata['tags'] = api.tags
        
        metadata['deprecated'] = api.deprecated
        
        if related_apis:
            metadata['related_apis'] = related_apis
        
        return {
            'id': api.id,
            'content': content,
            'metadata': metadata
        }
    
    def _chunk_content(self, api: APIElement, 
                      knowledge_graph: KnowledgeGraph) -> List[Dict[str, Any]]:
        """Chunk large content into smaller documents with memory-efficient processing"""
        documents = []
        
        if not api.description:
            return documents
        
        try:
            description = api.description
            total_chars = len(description)
            
            # Log warning for very large descriptions
            if total_chars > 500000:  # 500KB
                logger.warning(f"Chunking very large description for {api.name}: {total_chars} chars")
            
            # Process chunks in batches to avoid memory issues
            start = 0
            chunk_index = 0
            
            while start < total_chars:
                end = start + self.chunk_size
                
                # Try to break at sentence boundary
                if end < total_chars:
                    sentence_end = description.rfind('.', start, end)
                    if sentence_end != -1 and sentence_end > start:
                        end = sentence_end + 1
                
                chunk = description[start:end]
                
                # Create document immediately (don't store in intermediate list)
                doc = {
                    'id': f"{api.id}_chunk_{chunk_index}",
                    'content': f"API: {api.name}\n{chunk}",
                    'metadata': {
                        'id': api.id,
                        'name': api.name,
                        'type': api.api_type.value,
                        'url': api.url or "",
                        'chunk_index': chunk_index,
                        'is_chunk': True
                    }
                }
                documents.append(doc)
                
                # Overlap for context
                start = end - self.chunk_overlap
                chunk_index += 1
                
                # Log progress for very large documents
                if chunk_index % 1000 == 0:
                    logger.info(f"Chunked {chunk_index} chunks for {api.name}...")
            
            # Update total_chunks in all documents
            for doc in documents:
                doc['metadata']['total_chunks'] = len(documents)
            
            logger.info(f"Created {len(documents)} chunks for {api.name}")
            
        except MemoryError as e:
            logger.error(f"MemoryError while chunking {api.name}: {e}")
            # Return what we have so far
            logger.info(f"Returning {len(documents)} partial chunks for {api.name}")
        except Exception as e:
            logger.error(f"Error chunking {api.name}: {e}")
        
        return documents
    
    def format_for_graph_db(self, knowledge_graph: KnowledgeGraph) -> Dict[str, Any]:
        """
        Format knowledge graph for graph database
        
        Args:
            knowledge_graph: Knowledge graph object
            
        Returns:
            Dictionary with nodes and edges for graph DB
        """
        nodes = []
        edges = []
        
        # Create nodes
        for api in knowledge_graph.nodes:
            node = {
                'id': api.id,
                'label': 'API',
                'properties': {
                    'name': api.name,
                    'type': api.api_type.value,
                    'description': api.description or "",
                    'url': api.url or "",
                    'module': api.module or "",
                    'deprecated': api.deprecated
                }
            }
            
            # Add parameters as property
            if api.parameters:
                node['properties']['parameters'] = [
                    {'name': p.name, 'type': p.type or ""} 
                    for p in api.parameters
                ]
            
            if api.return_type:
                node['properties']['return_type'] = api.return_type
            
            if api.tags:
                node['properties']['tags'] = api.tags
            
            nodes.append(node)
        
        # Create edges
        for relationship in knowledge_graph.edges:
            edge = {
                'source': relationship.source_id,
                'target': relationship.target_id,
                'type': relationship.relation_type.value,
                'properties': {
                    'description': relationship.description or ""
                }
            }
            
            if relationship.metadata:
                edge['properties'].update(relationship.metadata)
            
            edges.append(edge)
        
        logger.info(f"Created graph DB format with {len(nodes)} nodes and {len(edges)} edges")
        
        return {
            'nodes': nodes,
            'edges': edges,
            'metadata': knowledge_graph.metadata
        }
    
    def create_extraction_result(self, url: str, title: str,
                                api_elements: List[APIElement],
                                knowledge_graph: KnowledgeGraph) -> ExtractionResult:
        """
        Create a complete extraction result
        
        Args:
            url: Source URL
            title: Page title
            api_elements: Extracted API elements
            knowledge_graph: Knowledge graph
            
        Returns:
            ExtractionResult object
        """
        return ExtractionResult(
            url=url,
            title=title,
            api_elements=api_elements,
            knowledge_graph=knowledge_graph,
            extraction_timestamp=datetime.now().isoformat(),
            metadata={
                'num_apis': len(api_elements),
                'num_relationships': len(knowledge_graph.edges)
            }
        )
    
    def save_to_file(self, data: Any, filepath: str, pretty: bool = True):
        """
        Save data to JSON file
        
        Args:
            data: Data to save
            filepath: Path to save file
            pretty: Whether to pretty print JSON
        """
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                if pretty:
                    json.dump(data, f, indent=2, ensure_ascii=False, default=str)
                else:
                    json.dump(data, f, ensure_ascii=False, default=str)
            logger.info(f"Saved data to {filepath}")
        except Exception as e:
            logger.error(f"Error saving to {filepath}: {e}")
            raise
    
    def _get_related_apis(self, api_id: str, knowledge_graph: KnowledgeGraph) -> List[str]:
        """Get names of related APIs"""
        related = []
        
        # Find relationships involving this API
        for edge in knowledge_graph.edges:
            if edge.source_id == api_id:
                # Find target API name
                for node in knowledge_graph.nodes:
                    if node.id == edge.target_id:
                        related.append(node.name)
                        break
            elif edge.target_id == api_id:
                # Find source API name
                for node in knowledge_graph.nodes:
                    if node.id == edge.source_id:
                        related.append(node.name)
                        break
        
        return list(set(related))  # Remove duplicates
    
    def format_combined_output(self, url: str, title: str,
                              api_elements: List[APIElement],
                              knowledge_graph: KnowledgeGraph) -> Dict[str, Any]:
        """
        Create a combined output with both vector and graph formats
        
        Args:
            url: Source URL
            title: Page title
            api_elements: API elements
            knowledge_graph: Knowledge graph
            
        Returns:
            Combined dictionary with all formats
        """
        return {
            'source': {
                'url': url,
                'title': title,
                'extraction_timestamp': datetime.now().isoformat()
            },
            'vector_db_documents': self.format_for_vector_db(api_elements, knowledge_graph),
            'graph_db_data': self.format_for_graph_db(knowledge_graph),
            'statistics': {
                'num_apis': len(api_elements),
                'num_relationships': len(knowledge_graph.edges),
                'num_vector_documents': len(self.format_for_vector_db(api_elements, knowledge_graph))
            }
        }
