"""Rotas do Explorador SPED (Spec 0002). Somente leitura: o arquivo original nunca é alterado."""

from __future__ import annotations

import shutil
import uuid
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from pydantic import BaseModel

from app.config import ensure_uploads_dir, resolve_sped_source
from app.domain.sped import (
    SpedAlert,
    SpedFileSummary,
    SpedOpenRequest,
    SpedRecordDetail,
    SpedSearchResult,
    SpedTreePage,
    SpedUploadResponse,
)
from app.engine.sped_explorer import SpedExplorer, open_sped_file
from app.parsers.sped_efd import MAX_SPED_FILE_BYTES
from app.parsers.sped_layout import load_layout

router = APIRouter(prefix="/api/sped", tags=["sped"])
uploads_router = APIRouter(prefix="/api/uploads", tags=["sped"])

UPLOAD_CHUNK_BYTES = 1024 * 1024
SPED_SUFFIXES = {".txt"}


def _explorer(sped_id: str) -> SpedExplorer:
    try:
        return SpedExplorer(sped_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@uploads_router.post("/sped", response_model=SpedUploadResponse)
async def upload_sped(file: UploadFile = File(...)) -> SpedUploadResponse:  # noqa: B008
    """Recebe um arquivo SPED (.txt) em streaming e guarda em um lote local isolado."""
    name = Path(file.filename or "sped.txt").name
    if Path(name).suffix.lower() not in SPED_SUFFIXES:
        raise HTTPException(status_code=400, detail="Envie um arquivo SPED em formato .txt.")
    safe_name = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in name)
    batch = f"sped_{uuid.uuid4().hex[:10]}"
    batch_dir = ensure_uploads_dir() / batch
    batch_dir.mkdir(parents=True, exist_ok=True)
    target = batch_dir / safe_name
    total = 0
    with target.open("wb") as fh:
        while chunk := await file.read(UPLOAD_CHUNK_BYTES):
            total += len(chunk)
            if total > MAX_SPED_FILE_BYTES:
                fh.close()
                shutil.rmtree(batch_dir, ignore_errors=True)
                raise HTTPException(status_code=413, detail="Arquivo SPED maior que 4 GB.")
            fh.write(chunk)
    return SpedUploadResponse(
        source_path=f"uploads/{batch}/{safe_name}", arquivo=safe_name, tamanho_bytes=total
    )


@router.post("/open", response_model=SpedFileSummary)
def open_sped(payload: SpedOpenRequest) -> SpedFileSummary:
    """Processa o arquivo (ou reaproveita o processamento anterior) e devolve o Mapa."""
    try:
        return open_sped_file(resolve_sped_source(payload.source_path))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class SpedRegistroOpcao(BaseModel):
    """Um registro que a caixinha "Trazer arquivo SPED" sabe transformar em tabela."""

    codigo: str
    nome: str
    bloco: str
    nivel: int


@router.get("/layouts/{kind}/registros", response_model=list[SpedRegistroOpcao])
def registros_do_leiaute(
    kind: Literal["efd_icms_ipi", "efd_contribuicoes"],
) -> list[SpedRegistroOpcao]:
    """Registros com campos descritos no leiaute desta escrituração (0.3.3): é a mesma lista que
    a leitura do fluxo usa, então a caixinha nunca oferece um registro que não sabe ler."""
    layout = load_layout(kind)
    return [
        SpedRegistroOpcao(codigo=reg.codigo, nome=reg.nome, bloco=reg.codigo[0], nivel=reg.nivel)
        for reg in layout.registros
        if reg.campos
    ]


@router.get("/{sped_id}/summary", response_model=SpedFileSummary)
def get_summary(sped_id: str) -> SpedFileSummary:
    return _explorer(sped_id).summary()


@router.get("/{sped_id}/nodes", response_model=SpedTreePage)
def get_children(
    sped_id: str,
    parent: int | None = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=200, ge=1, le=1000),
) -> SpedTreePage:
    """Filhos diretos de uma linha (ou as raízes, sem `parent`), paginados."""
    return _explorer(sped_id).children(parent, offset=offset, limit=limit)


@router.get("/{sped_id}/records/{linha}", response_model=SpedRecordDetail)
def get_record(
    sped_id: str,
    linha: int,
    reveal_personal: bool = Query(default=False),
) -> SpedRecordDetail:
    """Ficha do registro: campos explicados, caminho até a raiz, linha original e alertas."""
    try:
        return _explorer(sped_id).record(linha, reveal_personal=reveal_personal)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{sped_id}/alerts", response_model=list[SpedAlert])
def get_alerts(sped_id: str, limit: int = Query(default=500, ge=1, le=5000)) -> list[SpedAlert]:
    return _explorer(sped_id).alerts(limit=limit)


@router.get("/{sped_id}/search", response_model=SpedSearchResult)
def search(
    sped_id: str,
    q: str = Query(min_length=1, max_length=120),
    limit: int = Query(default=50, ge=1, le=200),
) -> SpedSearchResult:
    """Busca por registro (C170), número de linha ("linha 15234"), chave ou texto."""
    return _explorer(sped_id).search(q, limit=limit)
