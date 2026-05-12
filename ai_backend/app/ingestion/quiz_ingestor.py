import logging
from typing import List, Dict
from ..db.moodle_mysql import moodle_db
from ..utils.html_parser import extract_text_from_html
from .chunker import chunk_with_metadata

logger = logging.getLogger(__name__)


def ingest_quizzes(course_id: int, course_name: str, category: str = "") -> List[Dict]:
    chunks = []
    quizzes = moodle_db.get_quizzes(course_id)
    for quiz in quizzes:
        questions = moodle_db.get_quiz_questions(quiz["id"])
        for q in questions:
            q_text = extract_text_from_html(q.get("questiontext") or "")
            answers = q.get("answers") or ""
            feedback = extract_text_from_html(q.get("generalfeedback") or "")
            combined = (
                f"Quiz: {quiz['name']}. "
                f"Question ({q.get('qtype','mcq')}): {q_text} "
                f"Answers: {answers} "
                f"Feedback: {feedback}"
            )
            if len(combined) < 40:
                continue
            meta = {
                "course_id": course_id,
                "course_name": course_name,
                "category": category,
                "activity_type": "quiz",
                "module_name": quiz["name"],
                "section_name": quiz.get("section_name", ""),
                "source_table": "mdl_question",
                "content_type": "question",
                "question_type": q.get("qtype", ""),
                "visibility": "student",
            }
            chunks.extend(chunk_with_metadata(combined, meta, chunk_size=250))

    logger.info(f"quiz_ingestor: {len(chunks)} chunks from course {course_id}")
    return chunks
