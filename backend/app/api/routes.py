"""Endpoints REST fortemente tipados do Fiscow (execução DAG, uploads XML, auditoria e dossiê)."""

from __future__ import annotations

import re
import shutil
import sqlite3
import uuid
from pathlib import Path
from typing import Any, Literal

import polars as pl
from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse, Response
from pydantic import BaseModel, Field

from app import __version__
from app.config import (
    RUNS_DIR,
    UPLOADS_DIR,
    ensure_uploads_dir,
    load_raw_brand_config,
    resolve_brand_asset_path,
    resolve_data_directory,
)
from app.domain.migrations import FlowVersionError, migrate_graph_dict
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
    RunManifest,
    SavedQuery,
    SaveQueryRequest,
    UploadBatchResponse,
)
from app.engine.csv_safety import neutralize_formulas
from app.engine.dag import CycleDetectedError, GraphValidationError
from app.engine.datalake import (
    delete_lake_table,
    delete_shared_query,
    execute_lake_sql,
    list_lake_catalog,
    publish_node_table_to_lake,
    read_table_route,
    save_shared_query,
)
from app.engine.executor import build_default_example_graph, execute_graph
from app.engine.lineage import (
    ExclusionReason,
    LineageResponse,
    exclusion_reasons,
    trace_record,
)
from app.engine.privacy import mask_personal_columns
from app.engine.retention import delete_run_data
from app.engine.route import RotaTratamento
from app.engine.store import DuckDBAuditStore
from app.engine.tools import TIPOS, polars_type
from app.engine.tools.formula import FUNCOES_DOC
from app.engine.tools.registry import validate_tool
from app.engine.tools.schema import (
    ColunaInfo,
    EsquemaEntrada,
    describe,
    preview_input_schema,
    schema_from_run,
)
from app.parsers.csv_source import CsvConjunto, descrever_csv
from app.parsers.parquet_source import (
    ParquetConjunto,
    ParquetListagem,
    descrever_conjunto,
    listar_arquivos,
    listar_pasta,
)
from app.parsers.sped_efd import MAX_SPED_FILE_BYTES
from app.parsers.sqlite_source import SqliteInspectResponse, inspect_sqlite
from app.reporting.dossier import compile_dossier
from app.reporting.pdf import PdfUnavailableError, html_to_pdf
from app.reporting.sections import DOSSIER_SECTIONS, DossierSection
from app.rules.loader import list_rule_packs
from app.rules.opportunities import detect_company_profile_from_xmls
from app.ui_ready import UI_READY

router = APIRouter(prefix="/api", tags=["fiscow"])

SAFE_RUN_ID_RE = re.compile(r"^[a-zA-Z0-9_-]+$")
SAFE_FILENAME_RE = re.compile(r"[^a-zA-Z0-9._-]")

# Limites de upload (Spec 0001, H3): protegem disco e memória contra lotes gigantes.
MAX_UPLOAD_FILE_BYTES = 25 * 1024 * 1024
MAX_UPLOAD_FILES = 20_000
MAX_UPLOAD_BATCH_BYTES = 2 * 1024 * 1024 * 1024
UPLOAD_CHUNK_BYTES = 1024 * 1024


class UploadLimitError(Exception):
    """Lote de upload excedeu algum limite configurado."""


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


@router.post("/app/ready")
def app_ready() -> dict[str, bool]:
    """A interface terminou de carregar (usado pela tela de inicialização do desktop)."""
    UI_READY.set()
    return {"ok": True}


@router.get("/health")
def health_check() -> dict[str, str]:
    """Verificação simples de disponibilidade da API local."""
    return {"status": "ok", "engine": "polars+duckdb", "version": __version__}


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
    if len(files) > MAX_UPLOAD_FILES:
        raise HTTPException(
            status_code=413,
            detail=(
                f"O lote tem {len(files)} arquivos; o limite por envio é {MAX_UPLOAD_FILES}. "
                "Para lotes grandes, use o botão 'Abrir Pasta'."
            ),
        )

    batch_id = f"lote_{uuid.uuid4().hex[:10]}"
    batch_dir = ensure_uploads_dir() / batch_id
    batch_dir.mkdir(parents=True, exist_ok=True)

    saved_names: list[str] = []
    batch_bytes = 0
    try:
        for idx, upload in enumerate(files, start=1):
            raw_name = Path(upload.filename or f"nfe_{idx}.xml").name
            # XML de NF-e e TXT do SPED (Spec 0019): o lote do Raio-X pode trazer os dois
            eh_txt = raw_name.lower().endswith(".txt")
            if not (raw_name.lower().endswith(".xml") or eh_txt):
                continue
            limite = MAX_SPED_FILE_BYTES if eh_txt else MAX_UPLOAD_FILE_BYTES
            safe_name = SAFE_FILENAME_RE.sub("_", raw_name)
            target = batch_dir / safe_name
            if target.exists():
                target = batch_dir / f"{idx:03d}_{safe_name}"
            file_bytes = 0
            with target.open("wb") as fh:
                while chunk := await upload.read(UPLOAD_CHUNK_BYTES):
                    file_bytes += len(chunk)
                    if not eh_txt:  # o limite do lote vale para os XML; cada SPED tem o seu
                        batch_bytes += len(chunk)
                    if file_bytes > limite:
                        raise UploadLimitError(
                            f"O arquivo '{raw_name}' passa de {limite // (1024 * 1024)} MB."
                        )
                    if batch_bytes > MAX_UPLOAD_BATCH_BYTES:
                        raise UploadLimitError(
                            "O lote passa de 2 GB. Para lotes grandes, use 'Abrir Pasta'."
                        )
                    fh.write(chunk)
            saved_names.append(target.name)
    except UploadLimitError as exc:
        shutil.rmtree(batch_dir, ignore_errors=True)
        raise HTTPException(status_code=413, detail=str(exc)) from exc

    if not saved_names:
        shutil.rmtree(batch_dir, ignore_errors=True)
        raise HTTPException(
            status_code=400,
            detail="Nenhum arquivo .xml (nota fiscal) ou .txt (SPED) nos arquivos enviados.",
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
    delimiter: Literal[";", ","] = Query(default=";"),
    reveal_personal: bool = Query(default=False),
) -> PlainTextResponse:
    """Exporta os registros de um nó em CSV UTF-8 com BOM (compatível com Excel PT-BR)."""
    db_path = _get_run_db_path(run_id)
    sep = delimiter
    try:
        with DuckDBAuditStore(db_path) as store:
            df = store.read_node_table(node_id, kind=kind)
        if not reveal_personal:
            df = mask_personal_columns(df)
        # OWASP CSV Injection: texto iniciado por = + - @ recebe apostrofo (ver csv_safety)
        csv_text = "\ufeff" + neutralize_formulas(df).write_csv(separator=sep)
        return PlainTextResponse(
            content=csv_text,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{node_id}_{kind}.csv"'},
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=404, detail="Dados do nó não encontrados nesta execução."
        ) from exc


@router.delete("/runs/{run_id}")
def delete_run(run_id: str) -> dict[str, int]:
    """Apaga os dados de uma análise: banco da execução e lotes de XML enviados (LGPD)."""
    db_path = _get_run_db_path(run_id)
    graph: GraphDefinition | None = None
    try:
        with DuckDBAuditStore(db_path) as store:
            _rid, _at, graph, _order, _summaries = store.load_run_state()
    except Exception:  # noqa: BLE001
        graph = None
    try:
        return delete_run_data(RUNS_DIR, UPLOADS_DIR, run_id, graph)
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=409,
            detail="Não foi possível apagar os dados agora. Feche outras janelas e tente de novo.",
        ) from exc


@router.get("/runs/{run_id}/lineage", response_model=LineageResponse)
def get_lineage(
    run_id: str,
    chave_nfe: str | None = Query(default=None, max_length=60),
    n_item: int | None = Query(default=None, ge=0),
    arquivo: str | None = Query(default=None, max_length=260),
    linha: int | None = Query(default=None, ge=1),
) -> LineageResponse:
    """ "De onde veio?": o caminho de um registro pelas caixas do fluxo (Spec 0003, H4)."""
    db_path = _get_run_db_path(run_id)
    key: dict[str, Any]
    if chave_nfe is not None and n_item is not None:
        key = {"chave_nfe": chave_nfe, "n_item": n_item}
    elif arquivo is not None and linha is not None:
        key = {"arquivo": arquivo, "linha": linha}
    else:
        raise HTTPException(
            status_code=400,
            detail="Informe chave_nfe + n_item (NF-e) ou arquivo + linha (SPED).",
        )
    try:
        with DuckDBAuditStore(db_path) as store:
            return trace_record(store, run_id, key)
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/runs/{run_id}/nodes/{node_id}/exclusion-reasons", response_model=list[ExclusionReason]
)
def get_exclusion_reasons(run_id: str, node_id: str) -> list[ExclusionReason]:
    """Excluídos agrupados por motivo, para o funil de aprovação (Spec 0003, H5)."""
    db_path = _get_run_db_path(run_id)
    with DuckDBAuditStore(db_path) as store:
        return exclusion_reasons(store, node_id)


class MigrateFlowResponse(BaseModel):
    graph: GraphDefinition
    avisos: list[str]
    versao_original: int


@router.post("/flows/migrate", response_model=MigrateFlowResponse)
def migrate_flow(payload: dict[str, Any]) -> MigrateFlowResponse:
    """Converte um fluxo salvo (.fiscow.json) para o formato atual e explica o que mudou."""
    original = payload.get("schema_version", 1)
    try:
        migrated, avisos = migrate_graph_dict(payload)
        graph = GraphDefinition.model_validate(migrated)
    except FlowVersionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=400, detail="Arquivo de fluxo inválido: confira se é um .fiscow.json."
        ) from exc
    return MigrateFlowResponse(
        graph=graph, avisos=avisos, versao_original=original if isinstance(original, int) else 1
    )


@router.get("/runs/{run_id}/manifest", response_model=RunManifest)
def get_run_manifest(run_id: str) -> RunManifest:
    """Manifesto da execução: hashes das entradas, versões, pacotes e grafo (Spec 0016)."""
    db_path = _get_run_db_path(run_id)
    with DuckDBAuditStore(db_path) as store:
        raw = store.load_manifest_json()
    if raw is None:
        raise HTTPException(
            status_code=404,
            detail="Esta execução não tem manifesto (foi feita numa versão anterior à 0.2.5).",
        )
    return RunManifest.model_validate_json(raw)


@router.get("/flows/default", response_model=GraphDefinition)
def get_default_flow() -> GraphDefinition:
    """Retorna o fluxo didático de exemplo pré-conectado com os 4 nós do MVP."""
    return build_default_example_graph()


# === FERRAMENTAS DO ESTÚDIO (Spec 0009) ===


class InputSchemaRequest(BaseModel):
    graph: GraphDefinition
    node_id: str = Field(min_length=1, max_length=120)


class ToolValidateRequest(BaseModel):
    node_type: str = Field(min_length=1, max_length=40)
    config: dict[str, Any]
    colunas: list[ColunaInfo]


@router.post("/tools/input-schema", response_model=EsquemaEntrada)
def tool_input_schema(payload: InputSchemaRequest) -> EsquemaEntrada:
    """Colunas que chegam à ferramenta, executando só as etapas anteriores (pasta temporária)."""
    try:
        schema = preview_input_schema(payload.graph, payload.node_id)
    except (CycleDetectedError, GraphValidationError, FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return EsquemaEntrada(colunas=describe(schema), origem="previa")


@router.get("/runs/{run_id}/nodes/{node_id}/input-schema", response_model=EsquemaEntrada)
def tool_input_schema_from_run(
    run_id: str, node_id: str, parents: str = Query(min_length=1)
) -> EsquemaEntrada:
    """Colunas que chegaram à ferramenta na última execução (lê só o esquema, não os dados)."""
    db_path = _get_run_db_path(run_id)
    ids = [p for p in parents.split(",") if p]
    try:
        schema = schema_from_run(db_path, ids)
    except Exception as exc:  # noqa: BLE001 — tabela ausente: a etapa anterior não rodou nessa execução
        raise HTTPException(
            status_code=404, detail="As etapas anteriores não estão nesta execução."
        ) from exc
    return EsquemaEntrada(colunas=describe(schema), origem="ultima_execucao")


@router.post("/tools/validate")
def tool_validate(payload: ToolValidateRequest) -> dict[str, list[str]]:
    """Confere a configuração de uma ferramenta com as colunas que chegam a ela."""
    schema = {c.nome: polars_type(c.tipo) for c in payload.colunas if c.tipo in TIPOS}
    return {"erros": validate_tool(payload.node_type, payload.config, schema)}


class FuncaoFormula(BaseModel):
    nome: str
    modelo: str
    descricao: str


@router.get("/tools/formula/funcoes", response_model=list[FuncaoFormula])
def formula_functions() -> list[dict[str, str]]:
    """Funções disponíveis na ferramenta Fórmula, para o editor."""
    return FUNCOES_DOC


@router.post("/flows/run", response_model=RunFlowResponse)
def run_flow(payload: RunFlowRequest) -> RunFlowResponse:
    """Executa um grafo DAG de forma determinística e persiste a Trilha de Exclusões no DuckDB."""
    try:
        return execute_graph(
            graph=payload.graph,
            brand_theme=payload.brand_theme,
            lake_dir=payload.lake_dir,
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
    reveal_personal: bool = Query(default=False),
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
                reveal_personal=reveal_personal,
            )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/runs/{run_id}/dossier", response_model=DossierResult)
def regenerate_dossier(
    run_id: str, payload: DossierExportRequest, impressao: bool = False
) -> DossierResult:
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
                secoes=payload.secoes,
                impressao=impressao,
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


class SqliteInspectRequest(BaseModel):
    path: str = Field(min_length=1, max_length=1024)


@router.post("/database/sqlite/inspect", response_model=SqliteInspectResponse)
def inspect_sqlite_database(payload: SqliteInspectRequest) -> SqliteInspectResponse:
    """Conecta (somente leitura) a um banco SQLite e lista tabelas, colunas e linhas."""
    try:
        return inspect_sqlite(Path(payload.path))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (ValueError, sqlite3.DatabaseError) as exc:
        detail = f"Não foi possível abrir o banco: {exc}"
        raise HTTPException(status_code=400, detail=detail) from exc


class ParquetInspectRequest(BaseModel):
    path: str = Field(min_length=1, max_length=1024)


class ParquetListarRequest(BaseModel):
    """Uma pasta (``pasta``) ou arquivos escolhidos um a um (``arquivos``)."""

    pasta: str | None = Field(default=None, max_length=1024)
    arquivos: list[str] = Field(default_factory=list, max_length=2000)


@router.post("/parquet/inspect", response_model=ParquetConjunto)
def inspect_parquet(payload: ParquetInspectRequest) -> ParquetConjunto:
    """Arquivos, linhas e colunas de um arquivo ou pasta Parquet, só pelos metadados (Spec 0024)."""
    try:
        return descrever_conjunto(Path(payload.path))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (ValueError, OSError, pl.exceptions.PolarsError) as exc:
        detail = str(exc) if isinstance(exc, ValueError) else "Não foi possível ler o Parquet."
        raise HTTPException(status_code=400, detail=detail) from exc


@router.post("/parquet/listar", response_model=ParquetListagem)
def listar_parquet(payload: ParquetListarRequest) -> ParquetListagem:
    """Entradas Parquet de uma pasta ou de arquivos escolhidos (várias caixas de uma vez)."""
    try:
        if payload.pasta:
            return listar_pasta(Path(payload.pasta))
        if payload.arquivos:
            return listar_arquivos([Path(a) for a in payload.arquivos])
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    raise HTTPException(status_code=400, detail="Escolha uma pasta ou arquivos Parquet.")


class CsvInspectRequest(BaseModel):
    path: str = Field(min_length=1, max_length=1024)
    separador: str = Field(default="auto", max_length=8)
    codificacao: str = Field(default="auto", max_length=20)


@router.post("/csv/inspect", response_model=CsvConjunto)
def inspect_csv(payload: CsvInspectRequest) -> CsvConjunto:
    """Arquivos, linhas, colunas, separador e codificação de um CSV ou pasta de CSVs (Spec 0024)."""
    try:
        return descrever_csv(Path(payload.path), payload.separador, payload.codificacao)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (ValueError, OSError, pl.exceptions.PolarsError) as exc:
        detail = str(exc) if isinstance(exc, ValueError) else "Não foi possível ler o CSV."
        raise HTTPException(status_code=400, detail=detail) from exc


@router.get("/dossier/secoes", response_model=list[DossierSection])
def list_dossier_sections() -> list[DossierSection]:
    """Seções que o Dossiê produz e que o usuário pode incluir ou não (Spec 0008, H9)."""
    return list(DOSSIER_SECTIONS)


@router.post("/runs/{run_id}/dossier/pdf")
def dossier_pdf(run_id: str, payload: DossierExportRequest) -> Response:
    """Dossiê em PDF: regenerado a partir da execução e impresso pelo Edge local (sem rede)."""
    dossier = regenerate_dossier(run_id, payload, impressao=True)
    try:
        data = html_to_pdf(dossier.html)
    except PdfUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="dossie_{run_id}.pdf"'},
    )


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


@router.get("/lake/tables/{table_name}/rota", response_model=RotaTratamento)
def get_table_route(
    table_name: str,
    lake_dir: str | None = Query(default=None),
) -> RotaTratamento:
    """Rota de tratamento de uma tabela tratada do Data Lake (Spec 0005)."""
    try:
        return read_table_route(table_name, lake_dir=lake_dir)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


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
