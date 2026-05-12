from typing import List, Dict, Optional
from .qdrant_client import get_qdrant_client
from .embeddings import get_embedding
from qdrant_client.models import Filter, FieldCondition, MatchValue, MatchAny
import logging

logger = logging.getLogger(__name__)

COLLECTION = "moodle_global"


def retrieve(
    query: str,
    top_k: int = 20,
    course_id: Optional[int] = None,
    activity_type: Optional[str] = None,
    course_ids: Optional[List[int]] = None,
) -> List[Dict]:
    """
    Retrieve top-k relevant chunks with optional metadata filtering.
    Returns list of {text, score, metadata} dicts.
    """
    client = get_qdrant_client()
    vector = get_embedding(query)

    # Build filters
    conditions = []
    if course_id:
        conditions.append(
            FieldCondition(key="course_id", match=MatchValue(value=course_id))
        )
    if course_ids:
        conditions.append(
            FieldCondition(key="course_id", match=MatchAny(any=course_ids))
        )
    if activity_type:
        conditions.append(
            FieldCondition(key="activity_type", match=MatchValue(value=activity_type))
        )

    filt = Filter(must=conditions) if conditions else None

    try:
        results = client.search(
            collection_name=COLLECTION,
            query_vector=vector,
            query_filter=filt,
            limit=top_k,
            with_payload=True,
        )
    except Exception as e:
        logger.error(f"Qdrant search failed: {e}")
        return []

    return [
        {
            "text": r.payload.get("text", ""),
            "score": r.score,
            "course_id": r.payload.get("course_id"),
            "course_name": r.payload.get("course_name", ""),
            "activity_type": r.payload.get("activity_type", ""),
            "module_name": r.payload.get("module_name", ""),
            "section_name": r.payload.get("section_name", ""),
            "source_table": r.payload.get("source_table", ""),
            "content_type": r.payload.get("content_type", ""),
        }
        for r in results
    ]
