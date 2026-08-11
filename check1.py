import chromadb
from chromadb.config import Settings

# Connect to ChromaDB
client = chromadb.PersistentClient(
    path="chroma_db",   # Change this if your ChromaDB path is different
    settings=Settings(anonymized_telemetry=False)
)

# List all collections
collections = client.list_collections()

print(f"Found {len(collections)} collections")

# Delete each collection
for collection in collections:
    print(f"Deleting collection: {collection.name}")
    client.delete_collection(collection.name)

print("\nAll collections deleted successfully.")
collections = client.list_collections()
print("Collections remaining:", len(collections))