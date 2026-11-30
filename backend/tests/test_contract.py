"""Contrato OpenAPI que gera os tipos do frontend (Spec 0016, B-256)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import get_args

from app.engine.tools import TIPOS
from app.engine.tools.schema import TipoColuna
from app.main import create_app

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "export_openapi.py"


def _schemas() -> dict[str, dict]:  # type: ignore[type-arg]
    return create_app().openapi()["components"]["schemas"]


def test_factory_defaults_are_required_in_the_contract() -> None:
    schemas = _schemas()
    assert {"config", "base_legal", "position"} <= set(schemas["NodeDefinition"]["required"])
    assert "metrics" in schemas["NodeExecutionSummary"]["required"]
    # Campo com default simples continua opcional para quem envia (ex.: portas da ligação)
    assert "target_handle" not in schemas["EdgeDefinition"].get("required", [])


def test_untyped_routes_now_have_models() -> None:
    schemas = _schemas()
    for nome in ("GuiaAtualizacao", "GuiaUpdateJob", "FuncaoFormula", "RunManifest"):
        assert nome in schemas, nome


def test_column_kinds_match_the_tool_types() -> None:
    assert set(get_args(TipoColuna)) == set(TIPOS)


def test_committed_openapi_is_up_to_date() -> None:
    spec = importlib.util.spec_from_file_location("export_openapi", SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.TARGET.read_text(encoding="utf-8") == mod.render(), (
        "Rode scripts/export_openapi.py e `npm run gen:types` no frontend."
    )
