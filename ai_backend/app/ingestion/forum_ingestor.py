import logging
from typing import List, Dict
from ..db.moodle_mysql import moodle_db
from ..utils.html_parser import extract_text_from_html
from .chunker import chunk_with_metadata

logger = logging.getLogger(__name__)


def ingest_forums(course_id: int, course_name: str, category: str = "") -> List[Dict]:
    chunks = []
    forums = moodle_db.get_forums(course_id)
    for forum in forums:
        posts = moodle_db.get_forum_posts(forum["id"])
        for post in posts:
            text = extract_text_from_html(post.get("message") or "")
            subject = post.get("subject", "")
            combined = f"Forum: {forum['name']}. Discussion: {post.get('discussion_name','')}. {subject}. {text}"
            if len(combined) < 60:
                continue
            meta = {
                "course_id": course_id,
                "course_name": course_name,
                "category": category,
                "activity_type": "forum",
                "module_name": forum["name"],
                "section_name": "",
                "source_table": "mdl_forum_posts",
                "content_type": "discussion",
                "visibility": "student",
            }
            chunks.extend(chunk_with_metadata(combined, meta, chunk_size=300))

    logger.info(f"forum_ingestor: {len(chunks)} chunks from course {course_id}")
    return chunks
