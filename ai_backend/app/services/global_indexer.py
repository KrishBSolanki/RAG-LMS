import uuid
import logging
from typing import List, Dict
from ..db.moodle_mysql import moodle_db
from ..ingestion.course_ingestor import ingest_courses
from ..ingestion.activity_ingestor import ingest_all_activities
from ..ingestion.forum_ingestor import ingest_forums
from ..ingestion.quiz_ingestor import ingest_quizzes
from ..ingestion.pdf_ingestor import ingest_pdfs
from ..rag.embeddings import get_embedding
from ..rag.qdrant_client import get_qdrant_client
from qdrant_client.models import Distance, VectorParams, PointStruct

logger = logging.getLogger(__name__)

COLLECTION = "moodle_global"
VECTOR_SIZE = 384  # change to 768 if using bge-large


def ensure_collection():
    client = get_qdrant_client()
    existing = [c.name for c in client.get_collections().collections]
    if COLLECTION not in existing:
        client.create_collection(
            collection_name=COLLECTION,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
        )
        logger.info(f"Created Qdrant collection: {COLLECTION}")


def _upsert_chunks(chunks: List[Dict], batch_size: int = 64):
    """Embed and upsert a list of chunk dicts into Qdrant."""
    if not chunks:
        return
    client = get_qdrant_client()
    points = []
    for chunk in chunks:
        text = chunk.get("text", "")
        if not text:
            continue
        vector = get_embedding(text)
        payload = {k: v for k, v in chunk.items()}
        points.append(PointStruct(
            id=str(uuid.uuid4()),
            vector=vector,
            payload=payload,
        ))
        if len(points) >= batch_size:
            client.upsert(collection_name=COLLECTION, points=points)
            points = []

    if points:
        client.upsert(collection_name=COLLECTION, points=points)


def index_all(delete_existing: bool = False) -> Dict:
    """
    Full global index of all Moodle content.
    Returns a summary dict with counts per activity type.
    """
    ensure_collection()

    if delete_existing:
        client = get_qdrant_client()
        client.delete_collection(COLLECTION)
        ensure_collection()
        logger.info("Deleted and recreated collection for fresh index")

    summary = {
        "courses": 0,
        "activities": 0,
        "forums": 0,
        "quizzes": 0,
        "pdfs": 0,
        "total_chunks": 0,
    }

    courses = moodle_db.get_all_courses()
    logger.info(f"global_indexer: indexing {len(courses)} courses")

    # 1. Course summaries + sections
    course_chunks = ingest_courses()
    _upsert_chunks(course_chunks)
    summary["courses"] = len(course_chunks)

    # 2. Per-course activities
    for course in courses:
        cid = course["id"]
        cname = course["fullname"]
        cat = course.get("category_name", "")

        act_chunks = ingest_all_activities(cid, cname, cat)
        _upsert_chunks(act_chunks)
        summary["activities"] += len(act_chunks)

        forum_chunks = ingest_forums(cid, cname, cat)
        _upsert_chunks(forum_chunks)
        summary["forums"] += len(forum_chunks)

        quiz_chunks = ingest_quizzes(cid, cname, cat)
        _upsert_chunks(quiz_chunks)
        summary["quizzes"] += len(quiz_chunks)

        pdf_chunks = ingest_pdfs(cid, cname, cat)
        _upsert_chunks(pdf_chunks)
        summary["pdfs"] += len(pdf_chunks)

        logger.info(
            f"  Course {cid} ({cname}): "
            f"act={len(act_chunks)} forum={len(forum_chunks)} "
            f"quiz={len(quiz_chunks)} pdf={len(pdf_chunks)}"
        )

    summary["total_chunks"] = sum(
        summary[k] for k in ["courses", "activities", "forums", "quizzes", "pdfs"]
    )
    logger.info(f"global_indexer complete: {summary}")
    return summary


def index_single_course(course_id: int) -> Dict:
    """Re-index one course without touching others."""
    ensure_collection()
    courses = moodle_db.get_all_courses()
    course = next((c for c in courses if c["id"] == course_id), None)
    if not course:
        return {"error": f"Course {course_id} not found"}

    cname = course["fullname"]
    cat = course.get("category_name", "")

    chunks = []
    chunks.extend(ingest_all_activities(course_id, cname, cat))
    chunks.extend(ingest_forums(course_id, cname, cat))
    chunks.extend(ingest_quizzes(course_id, cname, cat))
    chunks.extend(ingest_pdfs(course_id, cname, cat))
    _upsert_chunks(chunks)
    return {"course_id": course_id, "course_name": cname, "chunks_indexed": len(chunks)}
