from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel
from typing import Optional
from ..services.global_indexer import index_all, index_single_course
import logging

router = APIRouter(prefix="/admin", tags=["admin"])
logger = logging.getLogger(__name__)

_indexing_status = {"running": False, "last_result": None}


class IndexRequest(BaseModel):
    delete_existing: bool = False
    course_id: Optional[int] = None


def _run_index(delete_existing: bool):
    global _indexing_status
    _indexing_status["running"] = True
    try:
        result = index_all(delete_existing=delete_existing)
        _indexing_status["last_result"] = result
    except Exception as e:
        logger.error(f"Indexing failed: {e}")
        _indexing_status["last_result"] = {"error": str(e)}
    finally:
        _indexing_status["running"] = False


@router.post("/index")
def trigger_index(req: IndexRequest, background_tasks: BackgroundTasks):
    """Trigger full global index (runs in background)."""
    if _indexing_status["running"]:
        raise HTTPException(status_code=409, detail="Indexing already in progress")

    if req.course_id:
        result = index_single_course(req.course_id)
        return {"status": "done", "result": result}

    background_tasks.add_task(_run_index, req.delete_existing)
    return {"status": "started", "message": "Global indexing running in background"}


@router.get("/index/status")
def index_status():
    return _indexing_status


@router.get("/courses")
def list_courses():
    from ..db.moodle_mysql import moodle_db
    return moodle_db.get_all_courses()
