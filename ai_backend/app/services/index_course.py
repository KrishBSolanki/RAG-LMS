from app.db.mysql import get_connection
from app.rag.embeddings import create_embedding
from app.rag.qdrant_client import client, create_collection
from app.core.config import COLLECTION_NAME
from qdrant_client.models import PointStruct
import uuid

create_collection()

def index_course(course_id):

    conn = get_connection()

    with conn.cursor() as cursor:

        cursor.execute("""
            SELECT fullname, summary
            FROM mdl_course
            WHERE id=%s
        """, (course_id,))

        course = cursor.fetchone()

        if not course:
            return {"error": "course not found"}

        text = f"""
        Course: {course['fullname']}
        Summary: {course['summary']}
        """

        embedding = create_embedding(text)

        point = PointStruct(
            id=str(uuid.uuid4()),
            vector=embedding,
            payload={
                "course_id": course_id,
                "content": text
            }
        )

        client.upsert(
            collection_name=COLLECTION_NAME,
            points=[point]
        )

    conn.close()

    return {"status": "indexed"}
