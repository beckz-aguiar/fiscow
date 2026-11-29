"""Entrypoint da aplicação FastAPI do Fiscow (API local + Frontend compilado opcional)."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.config import FRONTEND_DIST_DIR


def create_app() -> FastAPI:
    """Factory da aplicação FastAPI para desenvolvimento, testes e executável desktop."""
    application = FastAPI(
        title="Fiscow API",
        version="0.1.0",
        description=(
            "API local do Fiscow — Tax Analytics brasileiro open source, 100% determinístico, "
            "baseado em Polars + DuckDB e marca white-label modular."
        ),
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
            "http://localhost:8000",
            "http://127.0.0.1:8000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(router)

    # Quando o build de produção do frontend existe (ex.: Fiscow.exe), serve a UI diretamente
    if FRONTEND_DIST_DIR.is_dir() and (FRONTEND_DIST_DIR / "index.html").is_file():
        assets_dir = FRONTEND_DIST_DIR / "assets"
        if assets_dir.is_dir():
            application.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

        brand_dir = FRONTEND_DIST_DIR / "brand"
        if brand_dir.is_dir():
            application.mount("/brand", StaticFiles(directory=brand_dir), name="brand")

        index_html = FRONTEND_DIST_DIR / "index.html"

        @application.get("/", include_in_schema=False)
        def serve_spa_root() -> FileResponse:
            return FileResponse(index_html)

        @application.get("/{full_path:path}", include_in_schema=False)
        def serve_spa_fallback(full_path: str) -> FileResponse:
            if full_path.startswith("api/"):
                raise HTTPException(status_code=404, detail="Endpoint não encontrado.")
            candidate = (FRONTEND_DIST_DIR / full_path).resolve()
            try:
                candidate.relative_to(FRONTEND_DIST_DIR.resolve())
                if candidate.is_file():
                    return FileResponse(candidate)
            except ValueError:
                pass
            return FileResponse(index_html)

    return application


app = create_app()
