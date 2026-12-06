from fastapi import FastAPI

from app.api.routes import router

app = FastAPI(
    title="RAG Production System",
    description="Asistente consultivo de soporte técnico con fuentes documentales.",
    version="0.1.0",
)
app.include_router(router, prefix="/api/v1")
