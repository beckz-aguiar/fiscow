"""Retenção e eliminação de dados locais (LGPD) — Spec 0001, H5 · Constituição Art. II §4."""

from __future__ import annotations

import os
import re
import shutil
import time
from dataclasses import dataclass
from pathlib import Path

from app.domain.models import GraphDefinition

DEFAULT_RETENTION_DAYS = 30
SAFE_ID_RE = re.compile(r"^[a-zA-Z0-9_-]+$")


@dataclass(frozen=True)
class PurgeReport:
    runs_removed: int
    uploads_removed: int


def retention_days_from_env() -> int:
    """Dias de retenção (`FISCOW_RETENTION_DAYS`); 0 desliga a limpeza automática."""
    raw = os.environ.get("FISCOW_RETENTION_DAYS", "")
    try:
        return max(0, int(raw)) if raw else DEFAULT_RETENTION_DAYS
    except ValueError:
        return DEFAULT_RETENTION_DAYS


def _older_than(path: Path, cutoff: float) -> bool:
    try:
        return path.stat().st_mtime < cutoff
    except OSError:
        return False


def _remove_run_files(runs_dir: Path, run_id: str) -> bool:
    removed = False
    for suffix in (".duckdb", ".duckdb.wal"):
        candidate = runs_dir / f"{run_id}{suffix}"
        if candidate.is_file():
            candidate.unlink()
            removed = True
    return removed


def purge_expired_data(
    runs_dir: Path,
    uploads_dir: Path,
    max_age_days: int,
    now: float | None = None,
) -> PurgeReport:
    """Remove execuções e lotes de upload mais antigos que `max_age_days`."""
    if max_age_days <= 0:
        return PurgeReport(0, 0)
    cutoff = (now if now is not None else time.time()) - max_age_days * 86_400

    runs_removed = 0
    if runs_dir.is_dir():
        # Inclui subpastas (ex.: runs/sped/ com os arquivos SPED processados)
        for db_file in runs_dir.rglob("*.duckdb"):
            if _older_than(db_file, cutoff) and _remove_run_files(db_file.parent, db_file.stem):
                runs_removed += 1

    uploads_removed = 0
    if uploads_dir.is_dir():
        for batch in uploads_dir.iterdir():
            if batch.is_dir() and _older_than(batch, cutoff):
                shutil.rmtree(batch, ignore_errors=True)
                uploads_removed += 1

    return PurgeReport(runs_removed, uploads_removed)


def upload_batches_referenced(graph: GraphDefinition) -> list[str]:
    """Lotes `uploads/<lote>` referenciados pelas caixas de importação de um fluxo."""
    batches: list[str] = []
    for node in graph.nodes:
        source = str(node.config.get("source_dir", "")).replace("\\", "/").strip()
        if source.startswith("uploads/"):
            batch = source.removeprefix("uploads/").strip("/")
            if SAFE_ID_RE.match(batch):
                batches.append(batch)
    return sorted(set(batches))


def delete_run_data(
    runs_dir: Path,
    uploads_dir: Path,
    run_id: str,
    graph: GraphDefinition | None,
) -> dict[str, int]:
    """Apaga a execução e os lotes de XML enviados que ela usou."""
    if not SAFE_ID_RE.match(run_id):
        raise ValueError("Identificador de execução inválido.")
    removed_run = _remove_run_files(runs_dir, run_id)
    removed_batches = 0
    if graph is not None:
        for batch in upload_batches_referenced(graph):
            batch_dir = (uploads_dir / batch).resolve()
            try:
                batch_dir.relative_to(uploads_dir.resolve())
            except ValueError:
                continue
            if batch_dir.is_dir():
                shutil.rmtree(batch_dir, ignore_errors=True)
                removed_batches += 1
    return {"runs_removed": int(removed_run), "upload_batches_removed": removed_batches}
