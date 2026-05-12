from fastapi import APIRouter
from app.services.index_course import index_course

router = APIRouter()

@router.post("/index-course/{course_id}")
async def index_course_api(course_id: int):
    return index_course(course_id)
