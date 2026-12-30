"""AgriMitra AI — Ultra-Lightweight Single-Process FastAPI Application."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .api import (
    agriculture_api,
    backup_api,
    calendar_api,
    chat,
    crop_doctor,
    farms,
    health,
    knowledge,
    market,
    profiles,
    settings_api,
    soil,
    voice,
    weather,
)
from .config import FRONTEND_DIST_DIR, get_settings
from .database import close_thread_connections, run_migrations


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    settings.ensure_directories()
    run_migrations(settings.database_path)
    yield
    close_thread_connections()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description="Ultra-lightweight local agricultural AI assistant PWA backend.",
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url=None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    # Register API routers
    app.include_router(health.router)
    app.include_router(settings_api.router)
    app.include_router(chat.router)
    app.include_router(voice.router)
    app.include_router(crop_doctor.router)
    app.include_router(farms.router)
    app.include_router(weather.router)
    app.include_router(agriculture_api.router)
    app.include_router(knowledge.router)
    app.include_router(market.router)
    app.include_router(soil.router)
    app.include_router(calendar_api.router)
    app.include_router(backup_api.router)
    app.include_router(profiles.router)

    # Serve built PWA frontend directly from FastAPI when available
    assets_dir = FRONTEND_DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found.")
        if FRONTEND_DIST_DIR.exists():
            candidate = (FRONTEND_DIST_DIR / full_path).resolve()
            dist_root = FRONTEND_DIST_DIR.resolve()
            if full_path and (dist_root in candidate.parents) and candidate.is_file():
                return FileResponse(str(candidate))
            index_file = FRONTEND_DIST_DIR / "index.html"
            if index_file.exists():
                return FileResponse(str(index_file))
        return JSONResponse(
            {
                "app": settings.app_name,
                "version": __version__,
                "status": "backend_running_frontend_not_built",
                "message": "Frontend static build not found at frontend/dist. Install Node.js LTS and run install.bat (or `cd frontend && npm install && npm run build`).",
                "api_docs": "/api/docs",
                "health": "/api/health",
            }
        )

    return app


app = create_app()
