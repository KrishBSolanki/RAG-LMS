import os
import logging
from typing import List, Dict
from ..db.moodle_mysql import moodle_db
from .chunker import chunk_with_metadata
from ..utils.cleaner import clean_text

logger = logging.getLogger(__name__)

# Moodle stores files as contenthash[0:2]/contenthash[2:4]/contenthash
MOODLE_DATA_ROOT = os.getenv("MOODLE_DATA_PATH", "/var/www/html/testlms/moodledata")


def _hash_to_path(contenthash: str) -> str:
    return os.path.join(
        MOODLE_DATA_ROOT, "filedir",
        contenthash[0:2], contenthash[2:4], contenthash
    )


def extract_pdf_text(filepath: str) -> str:
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(filepath)
        pages = [page.get_text() for page in doc]
        return clean_text("\n".join(pages))
    except Exception as e:
        logger.warning(f"PyMuPDF failed for {filepath}: {e}")
        return _fallback_pdf(filepath)


def _fallback_pdf(filepath: str) -> str:
    try:
        import pdfplumber
        with pdfplumber.open(filepath) as pdf:
            return clean_text("\n".join(
                p.extract_text() or "" for p in pdf.pages
            ))
    except Exception as e:
        logger.error(f"pdfplumber also failed: {e}")
        return ""


def ingest_pdfs(course_id: int, course_name: str, category: str = "") -> List[Dict]:
    chunks = []
    files = moodle_db.get_course_pdf_files(course_id)
    logger.info(f"pdf_ingestor: {len(files)} files found in course {course_id}")

    for f in files:
        fpath = _hash_to_path(f["contenthash"])
        if not os.path.exists(fpath):
            logger.warning(f"File not found on disk: {fpath} ({f['filename']})")
            continue

        text = ""
        mime = f.get("mimetype", "")
        if "pdf" in mime:
            text = extract_pdf_text(fpath)
        elif "plain" in mime:
            with open(fpath, "r", errors="replace") as fh:
                text = clean_text(fh.read())

        if not text:
            continue

        meta = {
            "course_id": course_id,
            "course_name": course_name,
            "category": category,
            "activity_type": "resource",
            "module_name": f["filename"],
            "section_name": "",
            "source_table": "mdl_files",
            "content_type": "pdf" if "pdf" in mime else "text",
            "filename": f["filename"],
            "visibility": "student",
        }
        chunks.extend(chunk_with_metadata(text, meta, chunk_size=450, overlap=70))

    logger.info(f"pdf_ingestor produced {len(chunks)} chunks from course {course_id}")
    return chunks
