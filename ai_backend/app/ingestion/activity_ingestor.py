import logging
from typing import List, Dict
from ..db.moodle_mysql import moodle_db
from ..utils.html_parser import extract_text_from_html
from ..utils.cleaner import clean_text
from .chunker import chunk_with_metadata

logger = logging.getLogger(__name__)


def ingest_all_activities(course_id: int, course_name: str, category: str = "") -> List[Dict]:
    """Run all activity ingestors for a single course."""
    chunks = []
    chunks.extend(_ingest_pages(course_id, course_name, category))
    chunks.extend(_ingest_books(course_id, course_name, category))
    chunks.extend(_ingest_labels(course_id, course_name, category))
    chunks.extend(_ingest_assignments(course_id, course_name, category))
    chunks.extend(_ingest_urls(course_id, course_name, category))
    chunks.extend(_ingest_glossaries(course_id, course_name, category))
    chunks.extend(_ingest_scorm(course_id, course_name, category))
    chunks.extend(_ingest_h5p(course_id, course_name, category))
    return chunks


def _meta(course_id, course_name, category, activity_type,
          source_table, content_type, module_name="", section_name="") -> Dict:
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


def _ingest_pages(cid, cname, cat) -> List[Dict]:
    chunks = []
    for page in moodle_db.get_pages(cid):
        text = extract_text_from_html((page.get("intro") or "") + " " + (page.get("content") or ""))
        if not text:
            continue
        m = _meta(cid, cname, cat, "page", "mdl_page", "text",
                  module_name=page["name"],
                  section_name=page.get("section_name", ""))
        chunks.extend(chunk_with_metadata(f"{page['name']}: {text}", m))
    return chunks


def _ingest_books(cid, cname, cat) -> List[Dict]:
    chunks = []
    for ch in moodle_db.get_book_chapters(cid):
        text = extract_text_from_html((ch.get("intro") or "") + " " + (ch.get("content") or ""))
        if not text:
            continue
        label = f"{ch['book_name']} — {ch['chapter_title']}"
        m = _meta(cid, cname, cat, "book", "mdl_book_chapters", "text",
                  module_name=label,
                  section_name=ch.get("section_name", ""))
        chunks.extend(chunk_with_metadata(f"{label}: {text}", m))
    return chunks


def _ingest_labels(cid, cname, cat) -> List[Dict]:
    chunks = []
    for lbl in moodle_db.get_labels(cid):
        text = extract_text_from_html(lbl.get("intro") or "")
        if not text:
            continue
        m = _meta(cid, cname, cat, "label", "mdl_label", "text",
                  module_name=lbl.get("name", ""),
                  section_name=lbl.get("section_name", ""))
        chunks.extend(chunk_with_metadata(text, m))
    return chunks


def _ingest_assignments(cid, cname, cat) -> List[Dict]:
    chunks = []
    for a in moodle_db.get_assignments(cid):
        text = extract_text_from_html(a.get("intro") or "")
        if not text:
            continue
        due = a.get("duedate", 0)
        due_str = f" Due: {due}" if due else ""
        m = _meta(cid, cname, cat, "assignment", "mdl_assign", "text",
                  module_name=a["name"],
                  section_name=a.get("section_name", ""))
        chunks.extend(chunk_with_metadata(f"Assignment: {a['name']}.{due_str} {text}", m))
    return chunks


def _ingest_urls(cid, cname, cat) -> List[Dict]:
    chunks = []
    for u in moodle_db.get_urls(cid):
        text = extract_text_from_html(u.get("intro") or "")
        url = u.get("externalurl", "")
        combined = clean_text(f"{u['name']} {text} URL: {url}")
        if len(combined) < 20:
            continue
        m = _meta(cid, cname, cat, "url", "mdl_url", "url",
                  module_name=u["name"],
                  section_name=u.get("section_name", ""))
        chunks.extend(chunk_with_metadata(combined, m))
    return chunks


def _ingest_glossaries(cid, cname, cat) -> List[Dict]:
    chunks = []
    for g in moodle_db.get_glossaries(cid):
        concept = clean_text(g.get("concept", ""))
        definition = extract_text_from_html(g.get("definition", ""))
        if not concept or not definition:
            continue
        m = _meta(cid, cname, cat, "glossary", "mdl_glossary_entries", "text",
                  module_name=g.get("glossary_name", ""))
        chunks.extend(chunk_with_metadata(f"{concept}: {definition}", m))
    return chunks


def _ingest_scorm(cid, cname, cat) -> List[Dict]:
    chunks = []
    for s in moodle_db.get_scorm(cid):
        text = extract_text_from_html(s.get("intro") or "")
        m = _meta(cid, cname, cat, "scorm", "mdl_scorm", "metadata",
                  module_name=s["name"])
        if text:
            chunks.extend(chunk_with_metadata(f"SCORM package: {s['name']}. {text}", m))
    return chunks


def _ingest_h5p(cid, cname, cat) -> List[Dict]:
    chunks = []
    for h in moodle_db.get_h5p(cid):
        text = extract_text_from_html(h.get("intro") or "")
        m = _meta(cid, cname, cat, "h5p", "mdl_h5pactivity", "metadata",
                  module_name=h["name"])
        if text:
            chunks.extend(chunk_with_metadata(f"H5P activity: {h['name']}. {text}", m))
    return chunks
