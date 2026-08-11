"""
Utility functions for the ITK Documentation Scraper
"""
import json
import logging
from typing import List, Dict, Any
from pathlib import Path


logger = logging.getLogger(__name__)


def load_json(filepath: str) -> Any:
    """
    Load JSON file
    
    Args:
        filepath: Path to JSON file
        
    Returns:
        Loaded data
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_json(data: Any, filepath: str, pretty: bool = True):
    """
    Save data to JSON file
    
    Args:
        data: Data to save
        filepath: Output filepath
        pretty: Whether to format JSON
    """
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        if pretty:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
        else:
            json.dump(data, f, ensure_ascii=False, default=str)


def merge_results(result_files: List[str], output_file: str):
    """
    Merge multiple extraction results into one
    
    Args:
        result_files: List of result JSON files
        output_file: Output file path
    """
    merged_apis = []
    merged_relationships = []
    all_metadata = []
    
    for filepath in result_files:
        try:
            data = load_json(filepath)
            
            if 'vector_db_documents' in data:
                merged_apis.extend(data['vector_db_documents'])
            
            if 'graph_db_data' in data:
                graph = data['graph_db_data']
                if 'nodes' in graph:
                    merged_apis.extend(graph['nodes'])
                if 'edges' in graph:
                    merged_relationships.extend(graph['edges'])
            
            if 'source' in data:
                all_metadata.append(data['source'])
                
        except Exception as e:
            logger.error(f"Error loading {filepath}: {e}")
    
    # Remove duplicates
    unique_apis = {api['id']: api for api in merged_apis}
    
    merged = {
        'sources': all_metadata,
        'total_apis': len(unique_apis),
        'total_relationships': len(merged_relationships),
        'apis': list(unique_apis.values()),
        'relationships': merged_relationships
    }
    
    save_json(merged, output_file)
    logger.info(f"Merged {len(result_files)} files into {output_file}")
    logger.info(f"Total unique APIs: {len(unique_apis)}")


def filter_apis_by_type(vector_db_file: str, api_type: str, output_file: str):
    """
    Filter APIs by type
    
    Args:
        vector_db_file: Input vector DB JSON file
        api_type: Type to filter (e.g., 'function', 'class')
        output_file: Output file path
    """
    data = load_json(vector_db_file)
    
    filtered = [
        doc for doc in data 
        if doc.get('metadata', {}).get('type') == api_type
    ]
    
    save_json(filtered, output_file)
    logger.info(f"Filtered {len(filtered)} APIs of type '{api_type}'")


def filter_apis_by_module(vector_db_file: str, module: str, output_file: str):
    """
    Filter APIs by module
    
    Args:
        vector_db_file: Input vector DB JSON file
        module: Module name to filter
        output_file: Output file path
    """
    data = load_json(vector_db_file)
    
    filtered = [
        doc for doc in data 
        if doc.get('metadata', {}).get('module') == module
    ]
    
    save_json(filtered, output_file)
    logger.info(f"Filtered {len(filtered)} APIs from module '{module}'")


def get_statistics(combined_file: str) -> Dict[str, Any]:
    """
    Get statistics from a combined result file
    
    Args:
        combined_file: Path to combined JSON file
        
    Returns:
        Dictionary of statistics
    """
    data = load_json(combined_file)
    
    stats = {
        'total_apis': data.get('statistics', {}).get('num_apis', 0),
        'total_relationships': data.get('statistics', {}).get('num_relationships', 0),
        'total_vector_docs': data.get('statistics', {}).get('num_vector_documents', 0)
    }
    
    # Count by type
    if 'vector_db_documents' in data:
        type_counts = {}
        module_counts = {}
        
        for doc in data['vector_db_documents']:
            api_type = doc.get('metadata', {}).get('type', 'unknown')
            type_counts[api_type] = type_counts.get(api_type, 0) + 1
            
            module = doc.get('metadata', {}).get('module', 'unknown')
            module_counts[module] = module_counts.get(module, 0) + 1
        
        stats['apis_by_type'] = type_counts
        stats['apis_by_module'] = module_counts
    
    # Count relationship types
    if 'graph_db_data' in data:
        rel_counts = {}
        for edge in data['graph_db_data'].get('edges', []):
            rel_type = edge.get('type', 'unknown')
            rel_counts[rel_type] = rel_counts.get(rel_type, 0) + 1
        
        stats['relationships_by_type'] = rel_counts
    
    return stats


def export_for_pinecone(vector_db_file: str, output_file: str, namespace: str = "itk"):
    """
    Export in Pinecone format
    
    Args:
        vector_db_file: Input vector DB file
        output_file: Output file
        namespace: Pinecone namespace
    """
    data = load_json(vector_db_file)
    
    pinecone_format = {
        'namespace': namespace,
        'vectors': [
            {
                'id': doc['id'],
                'values': [],  # Embeddings would be generated separately
                'metadata': {
                    **doc['metadata'],
                    'text': doc['content']
                }
            }
            for doc in data
        ]
    }
    
    save_json(pinecone_format, output_file)
    logger.info(f"Exported {len(data)} documents in Pinecone format")


def export_for_neo4j_cypher(graph_db_file: str, output_file: str):
    """
    Export as Neo4j Cypher queries
    
    Args:
        graph_db_file: Input graph DB file
        output_file: Output .cypher file
    """
    data = load_json(graph_db_file)
    
    cypher_queries = []
    
    # Create nodes
    cypher_queries.append("// Create API nodes")
    for node in data.get('nodes', []):
        props = node['properties']
        # Escape quotes in strings
        name = props.get('name', '').replace("'", "\\'")
        desc = props.get('description', '').replace("'", "\\'")
        
        query = f"CREATE (n:API {{id: '{node['id']}', name: '{name}', type: '{props.get('type', '')}', description: '{desc[:200]}'}})"
        cypher_queries.append(query)
    
    cypher_queries.append("\n// Create relationships")
    for edge in data.get('edges', []):
        query = f"MATCH (a:API {{id: '{edge['source']}'}}), (b:API {{id: '{edge['target']}'}}) CREATE (a)-[:{edge['type'].upper()}]->(b)"
        cypher_queries.append(query)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(cypher_queries))
    
    logger.info(f"Exported Cypher queries to {output_file}")


if __name__ == "__main__":
    # Example usage
    print("Utility functions available:")
    print("- load_json(filepath)")
    print("- save_json(data, filepath)")
    print("- merge_results(result_files, output_file)")
    print("- filter_apis_by_type(file, type, output)")
    print("- filter_apis_by_module(file, module, output)")
    print("- get_statistics(file)")
    print("- export_for_pinecone(file, output)")
    print("- export_for_neo4j_cypher(file, output)")
