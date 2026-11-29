"""Configurações e resolução determinística de caminhos do monorepo Fiscow."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_ROOT.parent
BRAND_CONFIG_PATH = REPO_ROOT / "brand.config.json"
RULES_PACKS_DIR = REPO_ROOT / "rules_packs"
DEFAULT_FIXTURES_DIR = BACKEND_ROOT / "tests" / "fixtures" / "nfe"
RUNS_DIR = BACKEND_ROOT / "runs"


def ensure_runs_dir(base_dir: Path | None = None) -> Path:
    """Garante que o diretório local de execuções DuckDB exista."""
    target = base_dir or RUNS_DIR
    target.mkdir(parents=True, exist_ok=True)
    return target


def load_raw_brand_config(config_path: Path | None = None) -> dict[str, Any]:
    """Lê o arquivo central brand.config.json da raiz do repositório."""
    path = config_path or BRAND_CONFIG_PATH
    with path.open("r", encoding="utf-8") as fh:
        data: dict[str, Any] = json.load(fh)
    return data


def resolve_brand_asset_path(relative_path: str) -> Path | None:
    """Resolve com segurança um caminho de ativo de marca dentro da raiz do projeto."""
    candidate = (REPO_ROOT / relative_path).resolve()
    try:
        candidate.relative_to(REPO_ROOT.resolve())
    except ValueError:
        return None
    if candidate.is_file():
        return candidate
    return None


def resolve_data_directory(source_dir: str) -> Path:
    """Resolve o diretório de origem de XMLs de forma segura e amigável."""
    normalized = source_dir.strip().replace("\\", "/")
    if normalized in {"", "fixtures/nfe", "default"}:
        return DEFAULT_FIXTURES_DIR

    candidate = Path(source_dir)
    if candidate.is_absolute():
        return candidate

    for root in (REPO_ROOT, BACKEND_ROOT):
        resolved = (root / candidate).resolve()
        if resolved.exists():
            return resolved
    return (REPO_ROOT / candidate).resolve()
