import logging
from typing import List, Dict
from ..db.moodle_mysql import moodle_db
from ..utils.html_parser import extract_text_from_html
from ..utils.cleaner import clean_text
from .chunker import chunk_with_metadata

logger = logging.getLogger(__name__)


def ingest_courses() -> List[Dict]:
    """
    Extract all visible courses + their sections.
    Returns a flat list of chunk dicts ready for embedding.
    """
    chunks = []
    courses = moodle_db.get_all_courses()
    logger.info(f"Found {len(courses)} courses to ingest")

    for course in courses:
        cid = course["id"]
        cname = course["fullname"]
        category = course.get("category_name", "")

        # Course summary
        summary_text = extract_text_from_html(course.get("summary", ""))
        if summary_text:
            base = _base_meta(cid, cname, category, "course", "mdl_course", "course_intro")
            chunks.extend(chunk_with_metadata(
                f"Course: {cname}. Category: {category}. {summary_text}",
                base
            ))

        # Sections
        sections = moodle_db.get_course_sections(cid)
        for section in sections:
            section_text = extract_text_from_html(section.get("summary", ""))
            name = clean_text(section.get("name") or f"Section {section['section']}")
            if section_text:
                base = _base_meta(cid, cname, category, "section", "mdl_course_sections",
                                  "section_content", section_name=name)
                chunks.extend(chunk_with_metadata(
                    f"Section: {name}. {section_text}", base
                ))

    logger.info(f"course_ingestor produced {len(chunks)} chunks")
    return chunks


def _base_meta(course_id, course_name, category, activity_type,
               source_table, content_type, section_name="", module_name="") -> Dict:
    return {
        "course_id": course_id,
        "course_name": course_name,
        "category": category,
        "activity_type": activity_type,
        "module_name": module_name,
        "section_name": section_name,
        "source_table": source_table,
        "content_type": content_type,
        "visibility": "student",
    }
