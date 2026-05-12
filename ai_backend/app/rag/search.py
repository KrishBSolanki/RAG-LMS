from app.rag.embeddings import create_embedding

from app.rag.qdrant_client import client

from app.core.config import COLLECTION_NAME


def search_context(query):

    embedding = create_embedding(query)

    results = client.query_points(

        collection_name=COLLECTION_NAME,

        query=embedding,

        limit=5
    )

    contexts = []

    if results and results.points:

        for point in results.points:

            payload = point.payload

            contexts.append(
                payload.get("content", "")
            )

    return "\n".join(contexts)
