"""Endpoints REST fortemente tipados do Fiscow (execução DAG, uploads XML, auditoria e dossiê)."""

from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse

from app.config import (
    RUNS_DIR,
    ensure_uploads_dir,
    load_raw_brand_config,
    resolve_brand_asset_path,
    resolve_data_directory,
)
from app.domain.models import (
    AuditInspectionPage,
    BrandConfigFile,
    DetectProfileRequest,
    DetectProfileResponse,
    DirectoryInspectResponse,
    DossierExportRequest,
    DossierResult,
    GraphDefinition,
    LakeCatalogResponse,
    LakeTableInfo,
    LegalRulePack,
    PublishLakeTableRequest,
    RunFlowRequest,
    RunFlowResponse,
    RunLakeQueryRequest,
    RunLakeQueryResponse,
    SavedQuery,
    SaveQueryRequest,
    UploadBatchResponse,
)
from app.engine.dag import CycleDetectedError, GraphValidationError
from app.engine.datalake import (
    delete_lake_table,
    delete_shared_query,
    execute_lake_sql,
    list_lake_catalog,
    publish_node_table_to_lake,
    save_shared_query,
)
from app.engine.executor import build_default_example_graph, execute_graph
from app.engine.store import DuckDBAuditStore
from app.reporting.dossier import compile_dossier
from app.rules.loader import list_rule_packs
from app.rules.opportunities import detect_company_profile_from_xmls

router = APIRouter(prefix="/api", tags=["fiscow"])

SAFE_RUN_ID_RE = re.compile(r"^[a-zA-Z0-9_-]+$")
SAFE_FILENAME_RE = re.compile(r"[^a-zA-Z0-9._-]")


def _get_run_db_path(run_id: str, runs_dir: Path | None = None) -> Path:
    if not SAFE_RUN_ID_RE.match(run_id):
        raise HTTPException(status_code=400, detail="Identificador de execução (run_id) inválido.")
    target_dir = runs_dir or RUNS_DIR
    db_path = (target_dir / f"{run_id}.duckdb").resolve()
    try:
        db_path.relative_to(target_dir.resolve())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Caminho de execução inválido.") from exc
    if not db_path.is_file():
        raise HTTPException(
            status_code=404,
            detail=f"Execução '{run_id}' não encontrada. Execute o fluxo novamente.",
        )
    return db_path


@router.get("/health")
def health_check() -> dict[str, str]:
    """Verificação simples de disponibilidade da API local."""
    return {"status": "ok", "engine": "polars+duckdb", "version": "0.1.0"}


@router.get("/brand/default", response_model=BrandConfigFile)
def get_default_brand_config() -> BrandConfigFile:
    """Retorna a configuração de marca definida pelo desenvolvedor em brand.config.json."""
    raw = load_raw_brand_config()
    return BrandConfigFile.model_validate(raw)


@router.get("/brand/assets/{variant}")
def get_brand_asset(variant: Literal["full", "compact"]) -> FileResponse:
    """Serve os arquivos locais de logotipo configurados em brand.config.json."""
    cfg = BrandConfigFile.model_validate(load_raw_brand_config())
    rel_path = cfg.logoFullPath if variant == "full" else cfg.logoCompactPath
    asset_path = resolve_brand_asset_path(rel_path)
    if asset_path is None:
        raise HTTPException(status_code=404, detail=f"Ativo de marca '{variant}' não encontrado.")
    return FileResponse(asset_path)


@router.get("/rules-packs", response_model=list[LegalRulePack])
def get_rules_packs() -> list[LegalRulePack]:
    """Lista todos os pacotes declarativos YAML disponíveis em rules_packs/."""
    return list_rule_packs()


@router.get("/sources/inspect", response_model=DirectoryInspectResponse)
def inspect_source_directory(
    source_dir: str = Query(default="fixtures/nfe"),
) -> DirectoryInspectResponse:
    """Verifica rapidamente quantos arquivos XML existem em uma pasta local ou lote enviado."""
    try:
        resolved = resolve_data_directory(source_dir)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not resolved.exists() or not resolved.is_dir():
        return DirectoryInspectResponse(
            source_dir=source_dir,
            resolved_path=str(resolved),
            exists=False,
            xml_count=0,
            files=[],
        )

    xml_files = sorted(
        [p.name for p in resolved.glob("*.xml")],
        key=lambda name: name.lower(),
    )
    return DirectoryInspectResponse(
        source_dir=source_dir,
        resolved_path=str(resolved),
        exists=True,
        xml_count=len(xml_files),
        files=xml_files[:200],
    )


@router.post("/uploads/nfe", response_model=UploadBatchResponse)
async def upload_nfe_xmls(files: list[UploadFile] = File(...)) -> UploadBatchResponse:  # noqa: B008
    """Recebe arquivos XML de NF-e do computador do usuário e cria um lote local isolado."""
    if not files:
        raise HTTPException(status_code=400, detail="Nenhum arquivo XML enviado.")

    batch_id = f"lote_{uuid.uuid4().hex[:10]}"
    batch_dir = ensure_uploads_dir() / batch_id
    batch_dir.mkdir(parents=True, exist_ok=True)

    saved_names: list[str] = []
    for idx, upload in enumerate(files, start=1):
        raw_name = Path(upload.filename or f"nfe_{idx}.xml").name
        if not raw_name.lower().endswith(".xml"):
            continue
        safe_name = SAFE_FILENAME_RE.sub("_", raw_name)
        target = batch_dir / safe_name
        if target.exists():
            target = batch_dir / f"{idx:03d}_{safe_name}"
        content = await upload.read()
        target.write_bytes(content)
        saved_names.append(target.name)

    if not saved_names:
        raise HTTPException(
            status_code=400,
            detail="Nenhum arquivo .xml válido foi encontrado nos arquivos enviados.",
        )

    saved_names.sort(key=str.lower)
    return UploadBatchResponse(
        batch_id=batch_id,
        source_dir=f"uploads/{batch_id}",
        files_count=len(saved_names),
        files=saved_names,
    )


@router.post("/profile/detect", response_model=DetectProfileResponse)
def detect_profile(payload: DetectProfileRequest) -> DetectProfileResponse:
    """Detecta automaticamente dados objetivos da empresa a partir dos XMLs de NF-e."""
    try:
        return detect_company_profile_from_xmls(payload.source_dir)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/runs/{run_id}/nodes/{node_id}/export-csv")
def export_node_csv(
    run_id: str,
    node_id: str,
    kind: Literal["approved", "excluded"] = Query(default="approved"),
    delimiter: str = Query(default=";"),
) -> PlainTextResponse:
    """Exporta os registros de um nó em CSV UTF-8 com BOM (compatível com Excel PT-BR)."""
    db_path = _get_run_db_path(run_id)
    sep = delimiter[0] if delimiter else ";"
    try:
        with DuckDBAuditStore(db_path) as store:
            df = store.read_node_table(node_id, kind=kind)
        csv_text = "\ufeff" + df.write_csv(separator=sep)
        return PlainTextResponse(
            content=csv_text,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="{node_id}_{kind}.csv"'
            },
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/flows/default", response_model=GraphDefinition)
def get_default_flow() -> GraphDefinition:
    """Retorna o fluxo didático de exemplo pré-conectado com os 4 nós do MVP."""
    return build_default_example_graph()


@router.post("/flows/run", response_model=RunFlowResponse)
def run_flow(payload: RunFlowRequest) -> RunFlowResponse:
    """Executa um grafo DAG de forma determinística e persiste a Trilha de Exclusões no DuckDB."""
    try:
        return execute_graph(
            graph=payload.graph,
            brand_theme=payload.brand_theme,
        )
    except CycleDetectedError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (GraphValidationError, FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/runs/{run_id}/nodes/{node_id}/records",
    response_model=AuditInspectionPage,
)
def inspect_node_records(
    run_id: str,
    node_id: str,
    kind: Literal["approved", "excluded"] = Query(default="approved"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> AuditInspectionPage:
    """Consulta paginada de registros aprovados ou excluídos direto no DuckDB da sessão."""
    db_path = _get_run_db_path(run_id)
    try:
        with DuckDBAuditStore(db_path) as store:
            return store.inspect_node(
                run_id=run_id,
                node_id=node_id,
                kind=kind,
                limit=limit,
                offset=offset,
            )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/runs/{run_id}/dossier", response_model=DossierResult)
def regenerate_dossier(run_id: str, payload: DossierExportRequest) -> DossierResult:
    """Recompila o Dossiê (HTML + Markdown) de uma execução existente aplicando o tema ativo."""
    db_path = _get_run_db_path(run_id)
    try:
        with DuckDBAuditStore(db_path) as store:
            loaded_run_id, _executed_at, graph, execution_order, summaries = store.load_run_state()
            return compile_dossier(
                run_id=loaded_run_id,
                graph=graph,
                execution_order=execution_order,
                summaries=summaries,
                store=store,
                brand_theme=payload.brand_theme,
                title=payload.title,
            )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# === ROTAS DO DATA LAKE PARQUET + QUERIES COMPARTILHÁVEIS ===


@router.get("/lake/catalog", response_model=LakeCatalogResponse)
def get_lake_catalog(lake_dir: str | None = Query(default=None)) -> LakeCatalogResponse:
    """Lista tabelas Parquet e consultas SQL compartilhadas no Data Lake."""
    return list_lake_catalog(lake_dir=lake_dir)


@router.post("/lake/tables/publish", response_model=LakeTableInfo)
def publish_table_to_lake(payload: PublishLakeTableRequest) -> LakeTableInfo:
    """Publica o resultado (aprovados ou excluídos) de um nó como Parquet no Data Lake."""
    db_path = _get_run_db_path(payload.run_id)
    try:
        return publish_node_table_to_lake(
            run_db_path=db_path,
            run_id=payload.run_id,
            node_id=payload.node_id,
            kind=payload.kind,
            table_name=payload.table_name,
            empresa_ref=payload.empresa_ref,
            descricao=payload.descricao,
            lake_dir=payload.lake_dir,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/lake/tables/{table_name}")
def remove_lake_table(
    table_name: str,
    lake_dir: str | None = Query(default=None),
) -> dict[str, bool]:
    """Remove uma tabela Parquet publicada do Data Lake."""
    removed = delete_lake_table(table_name=table_name, lake_dir=lake_dir)
    if not removed:
        raise HTTPException(
            status_code=404, detail=f"Tabela '{table_name}' não encontrada no lake."
        )
    return {"deleted": True}


@router.post("/lake/queries", response_model=SavedQuery)
def save_lake_query(payload: SaveQueryRequest) -> SavedQuery:
    """Salva uma consulta SQL compartilhável (.query.json) no Data Lake da empresa."""
    try:
        return save_shared_query(
            titulo=payload.titulo,
            sql=payload.sql,
            query_id=payload.query_id,
            descricao=payload.descricao,
            autor=payload.autor,
            empresa_ref=payload.empresa_ref,
            tags=payload.tags,
            lake_dir=payload.lake_dir,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/lake/queries/{query_id}")
def remove_lake_query(
    query_id: str,
    lake_dir: str | None = Query(default=None),
) -> dict[str, bool]:
    """Exclui uma consulta salva do Data Lake."""
    removed = delete_shared_query(query_id=query_id, lake_dir=lake_dir)
    if not removed:
        raise HTTPException(status_code=404, detail=f"Consulta '{query_id}' não encontrada.")
    return {"deleted": True}


@router.post("/lake/queries/run", response_model=RunLakeQueryResponse)
def run_lake_query(payload: RunLakeQueryRequest) -> RunLakeQueryResponse:
    """Executa uma consulta SQL DuckDB somente-leitura diretamente sobre os Parquets do Lake."""
    try:
        return execute_lake_sql(
            sql=payload.sql,
            lake_dir=payload.lake_dir,
            limit=payload.limit,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc
