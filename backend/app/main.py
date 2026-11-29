"""Entrypoint da aplicação FastAPI do Fiscow."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router


def create_app() -> FastAPI:
    """Factory da aplicação FastAPI para uso em produção local e testes."""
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
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(router)
    return application


app = create_app()
