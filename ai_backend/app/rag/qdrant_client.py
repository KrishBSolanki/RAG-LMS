from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams
from app.core.config import *

client = QdrantClient(
    host=QDRANT_HOST,
    port=QDRANT_PORT
)

def create_collection():
    collections = client.get_collections().collections
    names = [c.name for c in collections]

    if COLLECTION_NAME not in names:
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=384,
                distance=Distance.COSINE
            )
        )

# Alias for new modules
def get_qdrant_client():
    return client

# Alias for new modules
def get_qdrant_client():
    return client
