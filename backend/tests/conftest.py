"""Utilitários compartilhados dos testes do backend."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import create_app
from app.rules import guias, loader
from app.security import TOKEN_HEADER


@pytest.fixture(autouse=True)
def _isolated_user_rules(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> Path:
    """Edições de regras e pacotes do usuário vão para uma pasta temporária em cada teste."""
    base = tmp_path_factory.mktemp("usuario")
    (base / "overrides").mkdir()
    (base / "packs").mkdir()
    monkeypatch.setattr(guias, "overrides_dir", lambda: base / "overrides")
    monkeypatch.setattr(loader, "user_packs_dir", lambda: base / "packs")
    # Guias atualizados pelo botão "Atualizar" também ficam isolados por teste
    (base / "guias").mkdir()
    monkeypatch.setattr(guias, "guias_atualizados_dir", lambda: base / "guias")
    guias.load_guia.cache_clear()
    # O fluxo de exemplo salva a tabela tratada no Lake padrão: nunca na pasta real
    monkeypatch.setattr(config, "DEFAULT_LAKE_DIR", base / "datalake")
    return base


def make_client() -> TestClient:
    """Cliente de teste que se comporta como a interface: host local + token de sessão."""
    client = TestClient(create_app(), base_url="http://127.0.0.1")
    token = client.get("/api/session").json()["token"]
    client.headers[TOKEN_HEADER] = token
    return client
