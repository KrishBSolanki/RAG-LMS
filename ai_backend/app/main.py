from fastapi import FastAPI
from app.api.chat import router as chat_router
from app.api.index_course import router as index_router
from app.api.admin import router as admin_router



app = FastAPI(title="Moodle AI RAG")

app.include_router(chat_router)
app.include_router(index_router)
app.include_router(admin_router)

@app.get("/")
async def root():
    return {"status": "running"}
