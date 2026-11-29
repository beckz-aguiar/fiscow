"""Regressão de segurança: API local acessível só pelo app (Spec 0001, H2) e uploads (H3)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api import routes
from app.main import create_app
from app.security import TOKEN_HEADER
from tests.conftest import make_client


def test_request_without_token_is_rejected() -> None:
    client = TestClient(create_app(), base_url="http://127.0.0.1")
    res = client.get("/api/rules-packs")
    assert res.status_code == 401
    assert "detail" in res.json()


def test_request_with_wrong_token_is_rejected() -> None:
    client = TestClient(create_app(), base_url="http://127.0.0.1")
    res = client.get("/api/rules-packs", headers={TOKEN_HEADER: "errado"})
    assert res.status_code == 401


def test_public_routes_do_not_need_token() -> None:
    client = TestClient(create_app(), base_url="http://127.0.0.1")
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/brand/assets/compact").status_code == 200
    assert client.get("/api/session").json()["token"]


def test_foreign_host_is_rejected_dns_rebinding() -> None:
    client = TestClient(create_app(), base_url="http://evil.example")
    assert client.get("/api/health").status_code == 400
    assert client.get("/api/session").status_code == 400


def test_foreign_origin_is_rejected_csrf() -> None:
    client = make_client()
    res = client.get("/api/rules-packs", headers={"Origin": "https://evil.example"})
    assert res.status_code == 403


def test_local_origin_is_accepted() -> None:
    client = make_client()
    res = client.get("/api/rules-packs", headers={"Origin": "http://localhost:5173"})
    assert res.status_code == 200


def test_no_cors_headers_in_production() -> None:
    client = make_client()
    res = client.options(
        "/api/flows/run",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in res.headers


def test_upload_rejects_file_above_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(routes, "MAX_UPLOAD_FILE_BYTES", 1024)
    monkeypatch.setattr(routes, "ensure_uploads_dir", lambda: tmp_path)
    client = make_client()
    res = client.post(
        "/api/uploads/nfe",
        files=[("files", ("grande.xml", b"<a>" + b"x" * 4096 + b"</a>", "text/xml"))],
    )
    assert res.status_code == 413
    assert list(tmp_path.iterdir()) == []  # lote parcial é removido


def test_upload_rejects_too_many_files(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(routes, "MAX_UPLOAD_FILES", 2)
    client = make_client()
    files = [("files", (f"n{i}.xml", b"<a/>", "text/xml")) for i in range(3)]
    assert client.post("/api/uploads/nfe", files=files).status_code == 413
