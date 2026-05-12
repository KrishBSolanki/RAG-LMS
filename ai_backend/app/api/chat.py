from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional, Dict, Any

from app.services.chat_agent import chat

router = APIRouter()

class ChatRequest(BaseModel):
    query: Optional[str] = None
    message: Optional[str] = None
    messages: Optional[list] = None
    moodle_context: Optional[Dict[str, Any]] = None


@router.post("/chat")
async def chat_endpoint(req: ChatRequest):

    user_query = req.message or req.query

    if not user_query:
        return {"error": "No query provided"}

    response = chat(user_query, req.moodle_context)

    return response
