"""
Knowledge graph builder for creating relationships between API elements
"""
import logging
import networkx as nx
from typing import List, Dict, Set, Tuple
from src.models import APIElement, Relationship, RelationType, KnowledgeGraph
import re


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GraphBuilder:
    """Builder for creating knowledge graphs from API elements"""
    
    def __init__(self, config: Dict):
        """
        Initialize the graph builder
        
        Args:
            config: Configuration dictionary
        """
        self.config = config.get('graph', {})
        self.relationship_types = self.config.get('relationship_types', [
            'inherits_from', 'uses', 'calls', 'returns', 'parameter_of', 'belongs_to_module'
        ])
        self.graph = nx.DiGraph()
        
    def build_graph(self, api_elements: List[APIElement], links: List[Dict]) -> KnowledgeGraph:
        """
        Build a knowledge graph from API elements and links
        
        Args:
            api_elements: List of API elements
            links: List of hyperlinks from the page
            
        Returns:
            KnowledgeGraph object
        """
        relationships = []
        
        # Add nodes to the graph
        for api in api_elements:
            self.graph.add_node(api.id, **api.dict())
        
        # Build relationships
        relationships.extend(self._build_module_relationships(api_elements))
        relationships.extend(self._build_parameter_relationships(api_elements))
        relationships.extend(self._build_return_type_relationships(api_elements))
        relationships.extend(self._build_call_relationships(api_elements))
        relationships.extend(self._build_reference_relationships(api_elements, links))
        relationships.extend(self._build_similarity_relationships(api_elements))
        
        # Add edges to the graph
        for rel in relationships:
            if rel.source_id in self.graph.nodes and rel.target_id in self.graph.nodes:
                self.graph.add_edge(
                    rel.source_id,
                    rel.target_id,
                    type=rel.relation_type.value,
                    description=rel.description,
                    **rel.metadata
                )
        
        logger.info(f"Built graph with {len(api_elements)} nodes and {len(relationships)} edges")
        
        return KnowledgeGraph(
            nodes=api_elements,
            edges=relationships,
            metadata={
                'num_nodes': len(api_elements),
                'num_edges': len(relationships),
                'graph_density': nx.density(self.graph) if len(api_elements) > 1 else 0
            }
        )
    
    def _build_module_relationships(self, api_elements: List[APIElement]) -> List[Relationship]:
        """Build relationships between APIs and their modules"""
        relationships = []
        
        # Group APIs by module
        modules = {}
        for api in api_elements:
            if api.module:
                if api.module not in modules:
                    modules[api.module] = []
                modules[api.module].append(api)
        
        # Create module nodes and relationships
        for module_name, apis in modules.items():
            # Module node (we create a virtual ID for modules)
            module_id = f"module_{module_name}"
            
            for api in apis:
                relationships.append(Relationship(
                    source_id=api.id,
                    target_id=module_id,
                    relation_type=RelationType.BELONGS_TO_MODULE,
                    description=f"{api.name} belongs to module {module_name}"
                ))
        
        return relationships
    
    def _build_parameter_relationships(self, api_elements: List[APIElement]) -> List[Relationship]:
        """Build relationships for parameters"""
        relationships = []
        
        for api in api_elements:
            for param in api.parameters:
                # Check if parameter type references another API
                if param.type:
                    for other_api in api_elements:
                        if other_api.name in param.type or param.type in other_api.name:
                            relationships.append(Relationship(
                                source_id=api.id,
                                target_id=other_api.id,
                                relation_type=RelationType.USES,
                                description=f"{api.name} uses {other_api.name} as parameter type",
                                metadata={'parameter_name': param.name}
                            ))
        
        return relationships
    
    def _build_return_type_relationships(self, api_elements: List[APIElement]) -> List[Relationship]:
        """Build relationships based on return types"""
        relationships = []
        
        for api in api_elements:
            if api.return_type:
                for other_api in api_elements:
                    if other_api.name in api.return_type or api.return_type in other_api.name:
                        relationships.append(Relationship(
                            source_id=api.id,
                            target_id=other_api.id,
                            relation_type=RelationType.RETURNS,
                            description=f"{api.name} returns {other_api.name}"
                        ))
        
        return relationships
    
    def _build_call_relationships(self, api_elements: List[APIElement]) -> List[Relationship]:
        """Build relationships based on API calls in code snippets"""
        relationships = []
        
        for api in api_elements:
            # Check code snippets and examples for calls to other APIs
            text_to_check = []
            if api.code_snippet:
                text_to_check.append(api.code_snippet)
            text_to_check.extend(api.examples)
            
            combined_text = ' '.join(text_to_check)
            
            for other_api in api_elements:
                if api.id != other_api.id and other_api.name in combined_text:
                    relationships.append(Relationship(
                        source_id=api.id,
                        target_id=other_api.id,
                        relation_type=RelationType.CALLS,
                        description=f"{api.name} calls {other_api.name}"
                    ))
        
        return relationships
    
    def _build_reference_relationships(self, api_elements: List[APIElement], 
                                      links: List[Dict]) -> List[Relationship]:
        """Build relationships based on hyperlinks"""
        relationships = []
        
        # Create a mapping of API names to IDs
        name_to_id = {api.name: api.id for api in api_elements}
        
        for api in api_elements:
            # Check related links
            for link_url in api.related_links:
                # See if any link text or URL references another API
                for link in links:
                    if link['absolute_url'] == link_url:
                        link_text = link['text']
                        for other_name, other_id in name_to_id.items():
                            if other_name in link_text and other_id != api.id:
                                relationships.append(Relationship(
                                    source_id=api.id,
                                    target_id=other_id,
                                    relation_type=RelationType.REFERENCES,
                                    description=f"{api.name} references {other_name}",
                                    metadata={'link': link_url}
                                ))
        
        return relationships
    
    def _build_similarity_relationships(self, api_elements: List[APIElement]) -> List[Relationship]:
        """Build relationships based on name similarity and common prefixes"""
        relationships = []
        
        # Group APIs by common prefix
        prefix_groups = {}
        for api in api_elements:
            # Extract prefix (e.g., ITK_, AOM_, POM_)
            match = re.match(r'([A-Z]+_)', api.name)
            if match:
                prefix = match.group(1)
                if prefix not in prefix_groups:
                    prefix_groups[prefix] = []
                prefix_groups[prefix].append(api)
        
        # Create related_to relationships within same prefix group
        for prefix, group in prefix_groups.items():
            if len(group) > 1:
                # Connect APIs with same prefix
                for i, api1 in enumerate(group):
                    for api2 in group[i+1:]:
                        # Check for additional similarity (e.g., same base name)
                        similarity_score = self._calculate_name_similarity(api1.name, api2.name)
                        if similarity_score > 0.5:  # Threshold for similarity
                            relationships.append(Relationship(
                                source_id=api1.id,
                                target_id=api2.id,
                                relation_type=RelationType.RELATED_TO,
                                description=f"{api1.name} is related to {api2.name}",
                                metadata={'similarity_score': similarity_score, 'common_prefix': prefix}
                            ))
        
        return relationships
    
    def _calculate_name_similarity(self, name1: str, name2: str) -> float:
        """Calculate similarity between two API names"""
        # Simple similarity based on common substrings
        name1_parts = set(name1.split('_'))
        name2_parts = set(name2.split('_'))
        
        if not name1_parts or not name2_parts:
            return 0.0
        
        common_parts = name1_parts.intersection(name2_parts)
        total_parts = name1_parts.union(name2_parts)
        
        return len(common_parts) / len(total_parts)
    
    def get_api_neighbors(self, api_id: str, depth: int = 1) -> List[str]:
        """
        Get neighboring API IDs up to a certain depth
        
        Args:
            api_id: ID of the API element
            depth: How many hops to traverse
            
        Returns:
            List of neighboring API IDs
        """
        if api_id not in self.graph:
            return []
        
        neighbors = set()
        current_level = {api_id}
        
        for _ in range(depth):
            next_level = set()
            for node in current_level:
                # Get both predecessors and successors
                next_level.update(self.graph.predecessors(node))
                next_level.update(self.graph.successors(node))
            neighbors.update(next_level)
            current_level = next_level
        
        neighbors.discard(api_id)  # Remove the original node
        return list(neighbors)
    
    def export_to_networkx(self) -> nx.DiGraph:
        """Export the graph as a NetworkX DiGraph"""
        return self.graph
    
    def get_graph_statistics(self) -> Dict:
        """Get statistics about the graph"""
        if len(self.graph.nodes) == 0:
            return {
                'num_nodes': 0,
                'num_edges': 0,
                'density': 0,
                'avg_degree': 0
            }
        
        degrees = [self.graph.degree(n) for n in self.graph.nodes]
        
        return {
            'num_nodes': len(self.graph.nodes),
            'num_edges': len(self.graph.edges),
            'density': nx.density(self.graph),
            'avg_degree': sum(degrees) / len(degrees) if degrees else 0,
            'is_connected': nx.is_weakly_connected(self.graph),
            'num_weakly_connected_components': nx.number_weakly_connected_components(self.graph)
        }
