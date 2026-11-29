"""Utilitários compartilhados dos testes do backend."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app
from app.security import TOKEN_HEADER


def make_client() -> TestClient:
    """Cliente de teste que se comporta como a interface: host local + token de sessão."""
    client = TestClient(create_app(), base_url="http://127.0.0.1")
    token = client.get("/api/session").json()["token"]
    client.headers[TOKEN_HEADER] = token
    return client
