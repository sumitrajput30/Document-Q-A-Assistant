from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from fastapi.staticfiles import StaticFiles

from app.api.routes import chat, documents
from app.core.settings import get_settings

settings = get_settings()
frontend_dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
app = FastAPI(title=settings.app_name, version="1.0.0", debug=settings.debug)
origins = {settings.frontend_url, *[origin.strip() for origin in settings.allowed_origins.split(",") if origin.strip()]}
app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(origin for origin in origins if origin),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(documents.router)
app.include_router(chat.router)


@app.get("/", tags=["health"])
def root():
    index = frontend_dist / "index.html"
    if index.is_file():
        return FileResponse(index)
    return {"name": settings.app_name, "status": "ok"}


@app.get("/health", tags=["health"])
def health():
    configured = bool(settings.gemini_api_key) if settings.llm_provider == "gemini" else bool(settings.openai_api_key)
    return {"status": "ok", "llm_provider": settings.llm_provider, "llm_configured": configured}


if frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")

