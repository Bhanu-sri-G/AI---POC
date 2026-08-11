 
"""
Convert deduplicated APIs to Vector DB and Graph DB formats.
"""
import json
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent.parent / "output"

def main():
    # Load the deduplicated APIs
    input_file = OUTPUT_DIR / "final_apis_deduplicated.json"
    print(f"Loading: {input_file}")
    
    with open(input_file) as f:
        data = json.load(f)
    
    apis = data.get('apis', [])
    print(f"Total APIs: {len(apis)}")
    
    # Create Vector DB format
    vector_docs = []
    for api in apis:
        content_parts = [f"API: {api['name']}"]
        if api.get('type'):
            content_parts.append(f"Type: {api['type']}")
        if api.get('module'):
            content_parts.append(f"Module: {api['module']}")
        if api.get('description'):
            content_parts.append(f"Description: {api['description']}")
        if api.get('parameters'):
            params = ', '.join([p['name'] for p in api['parameters']])
            content_parts.append(f"Parameters: {params}")
        if api.get('return_type'):
            content_parts.append(f"Returns: {api['return_type']}")
        
        vector_docs.append({
            'id': api.get('id', ''),
            'content': '\n'.join(content_parts),
            'metadata': {
                'name': api.get('name'),
                'type': api.get('type'),
                'module': api.get('module'),
                'url': api.get('url'),
                'header_file': api.get('header_file')
            }
        })
    
    # Save vector DB format
    vector_file = OUTPUT_DIR / "header_first_vector_db.json"
    with open(vector_file, 'w', encoding='utf-8') as f:
        json.dump({
            'format': 'vector_db',
            'total_documents': len(vector_docs),
            'documents': vector_docs
        }, f, indent=2, ensure_ascii=False)
    print(f"✓ Vector DB: {len(vector_docs)} documents -> {vector_file}")
    
    # Create Graph DB format (nodes and edges)
    nodes = []
    edges = []
    modules = {}
    
    for api in apis:
        api_id = api.get('id')
        
        # Create node for API
        nodes.append({
            'id': api_id,
            'label': api.get('name'),
            'type': 'API',
            'properties': {
                'api_type': api.get('type'),
                'module': api.get('module'),
                'description': (api.get('description', '') or '')[:200],
                'url': api.get('url'),
                'header_file': api.get('header_file')
            }
        })
        
        # Track modules and create relationships
        module = api.get('module')
        if module:
            module_id = f'module_{module}'
            if module not in modules:
                modules[module] = module_id
                nodes.append({
                    'id': module_id,
                    'label': module,
                    'type': 'Module',
                    'properties': {}
                })
            # Create edge: API belongs to Module
            edges.append({
                'source': api_id,
                'target': module_id,
                'type': 'BELONGS_TO_MODULE',
                'properties': {}
            })
    
    # Save graph DB format
    graph_file = OUTPUT_DIR / "header_first_graph_db.json"
    with open(graph_file, 'w', encoding='utf-8') as f:
        json.dump({
            'format': 'graph_db',
            'nodes': nodes,
            'edges': edges,
            'stats': {
                'total_nodes': len(nodes),
                'total_edges': len(edges),
                'api_nodes': len(apis),
                'module_nodes': len(modules)
            }
        }, f, indent=2, ensure_ascii=False)
    print(f"✓ Graph DB: {len(nodes)} nodes, {len(edges)} edges -> {graph_file}")
    print(f"  Modules: {list(modules.keys())}")
    
    print("\n" + "="*50)
    print("READY FOR INGESTION")
    print("="*50)
    print(f"  Vector DB: {vector_file}")
    print(f"  Graph DB:  {graph_file}")


if __name__ == "__main__":
    main()
