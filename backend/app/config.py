"""Configurações e resolução determinística de caminhos do Fiscow (dev e executável)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any


def is_frozen_executable() -> bool:
    """Indica se o Fiscow está rodando empacotado via PyInstaller."""
    return bool(getattr(sys, "frozen", False))


def user_data_dir() -> Path:
    """Diretório gravável de dados do usuário fora da pasta de instalação."""
    if not is_frozen_executable():
        return Path(__file__).resolve().parent.parent
    local_app_data = os.environ.get("LOCALAPPDATA")
    base = Path(local_app_data) if local_app_data else (Path.home() / "AppData" / "Local")
    return base / "Fiscow"


def _resolve_roots() -> tuple[Path, Path]:
    if is_frozen_executable():
        exe_dir = Path(sys.executable).resolve().parent
        meipass_dir = Path(getattr(sys, "_MEIPASS", exe_dir)).resolve()
        return (exe_dir, meipass_dir)
    backend_root = Path(__file__).resolve().parent.parent
    repo_root = backend_root.parent
    return (repo_root, backend_root)


REPO_ROOT, BACKEND_ROOT = _resolve_roots()


def _first_existing(*candidates: Path) -> Path:
    for path in candidates:
        if path.exists():
            return path
    return candidates[0]


BRAND_CONFIG_PATH = _first_existing(
    REPO_ROOT / "brand.config.json",
    BACKEND_ROOT / "brand.config.json",
)
RULES_PACKS_DIR = _first_existing(
    REPO_ROOT / "rules_packs",
    BACKEND_ROOT / "rules_packs",
)
LAYOUTS_DIR = _first_existing(
    REPO_ROOT / "layouts",
    BACKEND_ROOT / "layouts",
)
SPED_EXAMPLE_FILE = _first_existing(
    REPO_ROOT / "fixtures" / "sped" / "efd_icms_ipi_exemplo.txt",
    BACKEND_ROOT / "tests" / "fixtures" / "sped" / "efd_icms_ipi_exemplo.txt",
)
RAIOX_EXEMPLO_DIR = _first_existing(
    REPO_ROOT / "fixtures" / "raiox",
    BACKEND_ROOT / "tests" / "fixtures" / "raiox",
)
CADASTROS_EXEMPLO_DIR = _first_existing(
    REPO_ROOT / "fixtures" / "sped" / "cadastros",
    BACKEND_ROOT / "tests" / "fixtures" / "sped" / "cadastros",
)
SPED_EXAMPLE_CONTRIB_FILE = _first_existing(
    REPO_ROOT / "fixtures" / "sped" / "efd_contribuicoes_exemplo.txt",
    BACKEND_ROOT / "tests" / "fixtures" / "sped" / "efd_contribuicoes_exemplo.txt",
)
GLOSSARY_FILE = _first_existing(
    REPO_ROOT / "content" / "glossario.json",
    REPO_ROOT / "frontend" / "src" / "content" / "glossario.json",
    BACKEND_ROOT / "content" / "glossario.json",
)
DEFAULT_FIXTURES_DIR = _first_existing(
    REPO_ROOT / "fixtures" / "nfe",
    BACKEND_ROOT / "fixtures" / "nfe",
    BACKEND_ROOT / "tests" / "fixtures" / "nfe",
)
FRONTEND_DIST_DIR = _first_existing(
    REPO_ROOT / "frontend_dist",
    BACKEND_ROOT / "frontend_dist",
    REPO_ROOT / "frontend" / "dist",
)

USER_DATA_ROOT = user_data_dir()
RUNS_DIR = USER_DATA_ROOT / "runs"
UPLOADS_DIR = USER_DATA_ROOT / "uploads"
DEFAULT_LAKE_DIR = USER_DATA_ROOT / "datalake"


def ensure_runs_dir(base_dir: Path | None = None) -> Path:
    """Garante que o diretório local de execuções DuckDB exista."""
    target = base_dir or RUNS_DIR
    target.mkdir(parents=True, exist_ok=True)
    return target


def ensure_uploads_dir(base_dir: Path | None = None) -> Path:
    """Garante que o diretório local de uploads de XMLs exista."""
    target = base_dir or UPLOADS_DIR
    target.mkdir(parents=True, exist_ok=True)
    return target


def resolve_lake_dir(lake_dir: str | None = None) -> Path:
    """Resolve a pasta do Data Lake (local ou pasta compartilhada em rede/OneDrive)."""
    if not lake_dir or not lake_dir.strip():
        target = DEFAULT_LAKE_DIR
    else:
        candidate = Path(lake_dir.strip())
        target = candidate if candidate.is_absolute() else (USER_DATA_ROOT / candidate).resolve()
    (target / "tables").mkdir(parents=True, exist_ok=True)
    (target / "queries").mkdir(parents=True, exist_ok=True)
    return target


def load_raw_brand_config(config_path: Path | None = None) -> dict[str, Any]:
    """Lê o arquivo central brand.config.json (definido pelo desenvolvedor)."""
    path = config_path or BRAND_CONFIG_PATH
    with path.open("r", encoding="utf-8") as fh:
        data: dict[str, Any] = json.load(fh)
    return data


def resolve_brand_asset_path(relative_path: str) -> Path | None:
    """Resolve com segurança um caminho de ativo de marca dentro da pasta do aplicativo."""
    for base in (REPO_ROOT, BACKEND_ROOT):
        candidate = (base / relative_path).resolve()
        try:
            candidate.relative_to(base.resolve())
        except ValueError:
            continue
        if candidate.is_file():
            return candidate
    return None


def resolve_data_directory(source_dir: str) -> Path:
    """Resolve o diretório de origem de XMLs (fixtures, uploads gerenciados ou pasta local)."""
    normalized = source_dir.strip().replace("\\", "/")
    if normalized in {"", "fixtures/nfe", "default"}:
        return DEFAULT_FIXTURES_DIR
    if normalized == "fixtures/raiox":
        return RAIOX_EXEMPLO_DIR

    if normalized.startswith("uploads/"):
        rel = normalized.removeprefix("uploads/").strip("/")
        candidate = (UPLOADS_DIR / rel).resolve()
        try:
            candidate.relative_to(UPLOADS_DIR.resolve())
        except ValueError as exc:
            raise ValueError("Caminho de upload inválido.") from exc
        return candidate

    candidate = Path(source_dir.strip())
    if candidate.is_absolute():
        return candidate

    for root in (USER_DATA_ROOT, REPO_ROOT, BACKEND_ROOT):
        resolved = (root / candidate).resolve()
        if resolved.exists():
            return resolved
    return (REPO_ROOT / candidate).resolve()


def resolve_sped_source(source_path: str) -> Path:
    """Resolve o arquivo SPED: exemplo didático, lote enviado (contido) ou caminho local."""
    cleaned = source_path.strip().replace("\\", "/")
    if cleaned in {"", "exemplo", "default"}:
        return SPED_EXAMPLE_FILE
    if cleaned == "exemplo_contribuicoes":
        return SPED_EXAMPLE_CONTRIB_FILE
    if cleaned.startswith("uploads/"):
        candidate = (UPLOADS_DIR / cleaned.removeprefix("uploads/")).resolve()
        try:
            candidate.relative_to(UPLOADS_DIR.resolve())
        except ValueError as exc:
            raise ValueError("Caminho de upload inválido.") from exc
    else:
        candidate = Path(source_path.strip()).expanduser().resolve()
    if candidate.suffix.lower() not in {".txt"}:
        raise ValueError("Selecione um arquivo SPED em formato .txt.")
    if not candidate.is_file():
        raise FileNotFoundError("Arquivo SPED não encontrado.")
    return candidate
