from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.chat import router as chat_router
from app.api.dashboard import router as dashboard_router
from app.api.documents import router as documents_router
from app.api.evaluation import router as evaluation_router
from app.config import settings
from app.services.rag_service import rag_service


@asynccontextmanager
async def lifespan(_: FastAPI):
    rag_service.initialize_and_index()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard_router)
app.include_router(chat_router)
app.include_router(documents_router)
app.include_router(evaluation_router)


@app.get("/api/health")
def health_check() -> dict:
    return {
        "status": "ok",
        "app": settings.app_name,
        "gemini_configured": settings.has_gemini_key,
        "gemini_model": settings.gemini_model,
        "embedding_model": settings.embedding_model,
    }
