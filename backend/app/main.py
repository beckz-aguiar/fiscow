"""Entrypoint da aplicação FastAPI do Fiscow (API local + Frontend compilado opcional)."""

from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.api.cadastros_routes import router as cadastros_router
from app.api.contract import install_contract_openapi
from app.api.guias_routes import packs_router as guias_packs_router
from app.api.guias_routes import router as guias_router
from app.api.raiox_routes import router as raiox_router
from app.api.routes import router
from app.api.sped_routes import router as sped_router
from app.api.sped_routes import uploads_router as sped_uploads_router
from app.config import FRONTEND_DIST_DIR
from app.security import TOKEN_HEADER, LocalApiGuardMiddleware, generate_session_token


def create_app() -> FastAPI:
    """Factory da aplicação FastAPI para desenvolvimento, testes e executável desktop."""
    application = FastAPI(
        title="Fiscow API",
        version=__version__,
        description=(
            "API local do Fiscow — Tax Analytics brasileiro open source, 100% determinístico, "
            "baseado em Polars + DuckDB e marca white-label modular."
        ),
        # Um esquema por modelo (sem variantes -Input/-Output): base dos tipos gerados (B-256)
        separate_input_output_schemas=False,
    )

    session_token = generate_session_token()
    application.state.session_token = session_token

    # O frontend é servido na mesma origem (build) ou via proxy do Vite (dev), então CORS
    # não é necessário. Só é habilitado explicitamente em desenvolvimento (FISCOW_DEV=1).
    if os.environ.get("FISCOW_DEV") == "1":
        application.add_middleware(
            CORSMiddleware,
            allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
            allow_credentials=False,
            allow_methods=["GET", "POST", "DELETE"],
            allow_headers=["Content-Type", TOKEN_HEADER],
        )
    application.add_middleware(LocalApiGuardMiddleware, session_token=session_token)

    @application.get("/api/session", include_in_schema=False)
    def get_session() -> dict[str, str]:
        """Entrega o token da sessão à própria interface (protegido por Host/Origin)."""
        return {"token": session_token, "header": TOKEN_HEADER}

    application.include_router(router)
    application.include_router(raiox_router)
    application.include_router(guias_router)
    application.include_router(guias_packs_router)
    application.include_router(sped_router)
    application.include_router(sped_uploads_router)
    application.include_router(cadastros_router)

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

    install_contract_openapi(application)
    return application


app = create_app()
