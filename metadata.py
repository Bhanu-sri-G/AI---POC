import json
import chromadb
from chromadb.config import Settings

# ChromaDB path
DB_PATH = "chroma_db"

client = chromadb.PersistentClient(
    path=DB_PATH,
    settings=Settings(anonymized_telemetry=False)
)

collections = [
    "itk_apis",
    "api_keywords",
    "code_patterns",
    "itk_code_examples"
]

all_metadata = {}

for collection_name in collections:

    collection = client.get_collection(collection_name)

    result = collection.get(
        include=["metadatas"]
    )

    records = []

    for doc_id, metadata in zip(result["ids"], result["metadatas"]):
        records.append({
            "id": doc_id,
            "metadata": metadata
        })

    all_metadata[collection_name] = records

with open("all_collection_metadata.json", "w", encoding="utf-8") as f:
    json.dump(all_metadata, f, indent=4)

print("Metadata exported successfully.")