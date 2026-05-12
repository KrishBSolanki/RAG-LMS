import os
import pymysql
import pymysql.cursors
import logging
from typing import List, Dict, Any, Optional
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class MoodleDB:
    def __init__(self):
        self.config = {
            "host": os.getenv("MYSQL_HOST", "localhost"),
            "port": int(os.getenv("MYSQL_PORT", 3306)),
            "user": os.getenv("MYSQL_USER", "root"),
            "password": os.getenv("MYSQL_PASSWORD", ""),
            "database": os.getenv("MYSQL_DB", "moodle"),
            "charset": "utf8mb4",
            "cursorclass": pymysql.cursors.DictCursor,
        }

    @contextmanager
    def connection(self):
        conn = pymysql.connect(**self.config)
        try:
            yield conn
        finally:
            conn.close()

    def _module_id(self, conn, name: str) -> Optional[int]:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM mdl_modules WHERE name=%s", (name,))
            row = cur.fetchone()
            return row["id"] if row else None

    # ── Courses ──────────────────────────────────────────────

    def get_all_courses(self) -> List[Dict]:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT c.id, c.fullname, c.shortname, c.summary, c.visible,
                           cc.name AS category_name
                    FROM mdl_course c
                    LEFT JOIN mdl_course_categories cc ON cc.id = c.category
                    WHERE c.visible = 1 AND c.id != 1
                    ORDER BY c.id
                """)
                return cur.fetchall()

    def get_course_sections(self, course_id: int) -> List[Dict]:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT id, course, section, name, summary, visible
                    FROM mdl_course_sections
                    WHERE course = %s AND visible = 1
                    ORDER BY section
                """, (course_id,))
                return cur.fetchall()

    # ── Activity types ────────────────────────────────────────

    def get_pages(self, course_id: int) -> List[Dict]:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT p.id, p.course, p.name, p.intro, p.content,
                           cm.id AS cm_id, cs.name AS section_name,
                           cs.section AS section_number
                    FROM mdl_page p
                    JOIN mdl_course_modules cm
                        ON cm.instance = p.id
                        AND cm.module = (SELECT id FROM mdl_modules WHERE name='page')
                        AND cm.course = p.course
                    LEFT JOIN mdl_course_sections cs ON cs.id = cm.section
                    WHERE p.course = %s AND cm.visible = 1
                """, (course_id,))
                return cur.fetchall()

    def get_book_chapters(self, course_id: int) -> List[Dict]:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT b.id AS book_id, b.name AS book_name, b.intro,
                           bc.id AS chapter_id, bc.title AS chapter_title,
                           bc.content, bc.pagenum,
                           cm.id AS cm_id, cs.name AS section_name
                    FROM mdl_book b
                    JOIN mdl_book_chapters bc ON bc.bookid = b.id AND bc.hidden = 0
                    JOIN mdl_course_modules cm
                        ON cm.instance = b.id
                        AND cm.module = (SELECT id FROM mdl_modules WHERE name='book')
                        AND cm.course = b.course
                    LEFT JOIN mdl_course_sections cs ON cs.id = cm.section
                    WHERE b.course = %s AND cm.visible = 1
                    ORDER BY b.id, bc.pagenum
                """, (course_id,))
                return cur.fetchall()

    def get_labels(self, course_id: int) -> List[Dict]:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT l.id, l.course, l.name, l.intro,
                           cs.name AS section_name
                    FROM mdl_label l
                    JOIN mdl_course_modules cm
                        ON cm.instance = l.id
                        AND cm.module = (SELECT id FROM mdl_modules WHERE name='label')
                        AND cm.course = l.course
                    LEFT JOIN mdl_course_sections cs ON cs.id = cm.section
                    WHERE l.course = %s AND cm.visible = 1
                """, (course_id,))
                return cur.fetchall()

    def get_assignments(self, course_id: int) -> List[Dict]:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT a.id, a.course, a.name, a.intro, a.duedate,
                           a.allowsubmissionsfromdate,
                           cs.name AS section_name
                    FROM mdl_assign a
                    JOIN mdl_course_modules cm
                        ON cm.instance = a.id
                        AND cm.module = (SELECT id FROM mdl_modules WHERE name='assign')
                        AND cm.course = a.course
                    LEFT JOIN mdl_course_sections cs ON cs.id = cm.section
                    WHERE a.course = %s AND cm.visible = 1
                """, (course_id,))
                return cur.fetchall()

    def get_urls(self, course_id: int) -> List[Dict]:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT u.id, u.course, u.name, u.intro, u.externalurl,
                           cs.name AS section_name
                    FROM mdl_url u
                    JOIN mdl_course_modules cm
                        ON cm.instance = u.id
                        AND cm.module = (SELECT id FROM mdl_modules WHERE name='url')
                        AND cm.course = u.course
                    LEFT JOIN mdl_course_sections cs ON cs.id = cm.section
                    WHERE u.course = %s AND cm.visible = 1
                """, (course_id,))
                return cur.fetchall()

    def get_forums(self, course_id: int) -> List[Dict]:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT f.id, f.course, f.name, f.intro, f.type
                    FROM mdl_forum f
                    JOIN mdl_course_modules cm
                        ON cm.instance = f.id
                        AND cm.module = (SELECT id FROM mdl_modules WHERE name='forum')
                        AND cm.course = f.course
                    WHERE f.course = %s AND cm.visible = 1
                """, (course_id,))
                return cur.fetchall()

    def get_forum_posts(self, forum_id: int, limit: int = 300) -> List[Dict]:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT fp.id, fp.subject, fp.message, fp.created,
                           fd.name AS discussion_name, fd.forum
                    FROM mdl_forum_posts fp
                    JOIN mdl_forum_discussions fd ON fd.id = fp.discussion
                    WHERE fd.forum = %s
                    ORDER BY fp.created DESC
                    LIMIT %s
                """, (forum_id, limit))
                return cur.fetchall()

    def get_quizzes(self, course_id: int) -> List[Dict]:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT q.id, q.course, q.name, q.intro,
                           cs.name AS section_name
                    FROM mdl_quiz q
                    JOIN mdl_course_modules cm
                        ON cm.instance = q.id
                        AND cm.module = (SELECT id FROM mdl_modules WHERE name='quiz')
                        AND cm.course = q.course
                    LEFT JOIN mdl_course_sections cs ON cs.id = cm.section
                    WHERE q.course = %s AND cm.visible = 1
                """, (course_id,))
                return cur.fetchall()

    def get_quiz_questions(self, quiz_id: int) -> List[Dict]:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT q.id, q.name, q.questiontext, q.qtype,
                           q.generalfeedback,
                           GROUP_CONCAT(qa.answer ORDER BY qa.fraction DESC SEPARATOR ' | ') AS answers
                    FROM mdl_question q
                    JOIN mdl_quiz_slots qs ON qs.questionid = q.id
                    LEFT JOIN mdl_question_answers qa ON qa.question = q.id
                    WHERE qs.quizid = %s
                    GROUP BY q.id
                    ORDER BY qs.slot
                """, (quiz_id,))
                return cur.fetchall()

    def get_glossaries(self, course_id: int) -> List[Dict]:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT g.id AS glossary_id, g.name AS glossary_name,
                           ge.id AS entry_id, ge.concept, ge.definition
                    FROM mdl_glossary g
                    JOIN mdl_glossary_entries ge
                        ON ge.glossaryid = g.id AND ge.approved = 1
                    JOIN mdl_course_modules cm
                        ON cm.instance = g.id
                        AND cm.module = (SELECT id FROM mdl_modules WHERE name='glossary')
                        AND cm.course = g.course
                    WHERE g.course = %s AND cm.visible = 1
                """, (course_id,))
                return cur.fetchall()

    def get_scorm(self, course_id: int) -> List[Dict]:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT s.id, s.name, s.intro, s.reference
                    FROM mdl_scorm s
                    JOIN mdl_course_modules cm
                        ON cm.instance = s.id
                        AND cm.module = (SELECT id FROM mdl_modules WHERE name='scorm')
                        AND cm.course = s.course
                    WHERE s.course = %s AND cm.visible = 1
                """, (course_id,))
                return cur.fetchall()

    def get_h5p(self, course_id: int) -> List[Dict]:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT h.id, h.name, h.intro
                    FROM mdl_h5pactivity h
                    JOIN mdl_course_modules cm
                        ON cm.instance = h.id
                        AND cm.module = (SELECT id FROM mdl_modules WHERE name='h5pactivity')
                        AND cm.course = h.course
                    WHERE h.course = %s AND cm.visible = 1
                """, (course_id,))
                return cur.fetchall()

    def get_course_pdf_files(self, course_id: int) -> List[Dict]:
        """Return PDF/DOCX files attached to this course's modules."""
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT f.id, f.filename, f.mimetype, f.filesize,
                           f.contenthash, f.filepath, f.contextid
                    FROM mdl_files f
                    JOIN mdl_context ctx ON ctx.id = f.contextid
                    WHERE ctx.contextlevel = 70
                      AND ctx.instanceid IN (
                          SELECT id FROM mdl_course_modules WHERE course = %s
                      )
                      AND f.filename != '.'
                      AND f.mimetype IN (
                          'application/pdf',
                          'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                          'application/msword',
                          'text/plain'
                      )
                    ORDER BY f.id
                """, (course_id,))
                return cur.fetchall()


moodle_db = MoodleDB()
