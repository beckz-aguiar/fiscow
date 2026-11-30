"""Data Lake local/compartilhável em Apache Parquet + Biblioteca de Queries SQL (DuckDB)."""

from __future__ import annotations

import re
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import polars as pl
import pyarrow.dataset as pa_ds

from app.config import resolve_lake_dir
from app.domain.models import (
    LakeCatalogResponse,
    LakeTableInfo,
    RunLakeQueryResponse,
    SavedQuery,
)
from app.engine.privacy import mask_personal_columns, to_display_row
from app.engine.route import RotaTratamento, build_route
from app.engine.sql_sandbox import query_rows
from app.engine.store import DuckDBAuditStore

SAFE_IDENT_RE = re.compile(r"[^a-zA-Z0-9_]")
FORBIDDEN_SQL_RE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|COPY|ATTACH|DETACH|"
    r"EXPORT|IMPORT|INSTALL|LOAD|PRAGMA|CALL|SET|VACUUM)\b",
    flags=re.IGNORECASE,
)


def _sanitize_identifier(raw: str, fallback: str = "tabela") -> str:
    cleaned = SAFE_IDENT_RE.sub("_", raw.strip()).strip("_").lower()
    if not cleaned:
        cleaned = fallback
    if cleaned[0].isdigit():
        cleaned = f"t_{cleaned}"
    return cleaned[:64]


def validate_readonly_sql(sql: str) -> str:
    """Garante que a consulta ao Data Lake seja 100% somente-leitura (SELECT / WITH)."""
    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned:
        raise ValueError("A consulta SQL não pode estar vazia.")
    if ";" in cleaned:
        raise ValueError("Execute apenas uma instrução SQL por vez (sem ponto-e-vírgula interno).")
    upper = cleaned.upper()
    if not (
        upper.startswith("SELECT ") or upper.startswith("WITH ") or upper.startswith("EXPLAIN ")
    ):
        raise ValueError(
            "Apenas consultas de leitura (SELECT / WITH) são permitidas no Data Lake."
        )
    if FORBIDDEN_SQL_RE.search(cleaned):
        raise ValueError(
            "Instrução SQL bloqueada: o Data Lake aceita somente consultas de leitura."
        )
    return cleaned


def publish_dataframe_to_lake(
    df: pl.DataFrame,
    table_name: str,
    *,
    run_id: str,
    node_id: str,
    kind: Literal["approved", "excluded"] = "approved",
    empresa_ref: str = "",
    descricao: str = "",
    lake_dir: str | None = None,
    rota: RotaTratamento | None = None,
) -> LakeTableInfo:
    """Grava uma tabela tratada em Parquet (CPF mascarado) + metadados + rota de tratamento."""
    lake_root = resolve_lake_dir(lake_dir)
    safe_name = _sanitize_identifier(table_name, fallback=f"{node_id}_{kind}")
    # Tabelas do Lake podem ser compartilhadas: dados pessoais saem mascarados
    masked = mask_personal_columns(df)
    parquet_path = lake_root / "tables" / f"{safe_name}.parquet"
    masked.write_parquet(parquet_path)

    published_at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    rota_path = lake_root / "tables" / f"{safe_name}.rota.json"
    if rota is not None:
        final = rota.model_copy(
            update={"tabela": safe_name, "linhas": masked.height, "colunas": list(masked.columns)}
        )
        rota_path.write_text(final.model_dump_json(indent=2), encoding="utf-8")
    info = LakeTableInfo(
        table_name=safe_name,
        file_path=str(parquet_path),
        empresa_ref=empresa_ref.strip(),
        descricao=descricao.strip(),
        source_run_id=run_id,
        source_node_id=node_id,
        source_kind=kind,
        row_count=masked.height,
        columns=list(masked.columns),
        published_at=published_at,
        tem_rota=rota_path.is_file(),
    )
    meta_path = lake_root / "tables" / f"{safe_name}.meta.json"
    meta_path.write_text(info.model_dump_json(indent=2), encoding="utf-8")
    return info


def publish_node_table_to_lake(
    run_db_path: Path,
    run_id: str,
    node_id: str,
    kind: Literal["approved", "excluded"],
    table_name: str,
    empresa_ref: str = "",
    descricao: str = "",
    lake_dir: str | None = None,
) -> LakeTableInfo:
    """Publica a saída de um nó já executado, reconstruindo a rota a partir da execução."""
    with DuckDBAuditStore(run_db_path) as store:
        df: pl.DataFrame = store.read_node_table(node_id, kind=kind)
        rid, executed_at, graph, order, summaries = store.load_run_state()
    rota = build_route(
        graph=graph,
        run_id=rid,
        executed_at=executed_at,
        execution_order=order,
        summaries=summaries,
        target_node=node_id,
    )
    return publish_dataframe_to_lake(
        df,
        table_name,
        run_id=run_id,
        node_id=node_id,
        kind=kind,
        empresa_ref=empresa_ref,
        descricao=descricao,
        lake_dir=lake_dir,
        rota=rota,
    )


def read_table_route(table_name: str, lake_dir: str | None = None) -> RotaTratamento:
    """Rota de tratamento gravada ao lado de uma tabela do Lake."""
    lake_root = resolve_lake_dir(lake_dir)
    safe_name = _sanitize_identifier(table_name, fallback="")
    path = lake_root / "tables" / f"{safe_name}.rota.json"
    if not safe_name or not path.is_file():
        raise FileNotFoundError("Esta tabela não tem rota de tratamento registrada.")
    return RotaTratamento.model_validate_json(path.read_text(encoding="utf-8"))


def list_lake_catalog(lake_dir: str | None = None) -> LakeCatalogResponse:
    """Lista todas as tabelas Parquet e consultas SQL salvas no Data Lake."""
    lake_root = resolve_lake_dir(lake_dir)
    tables_dir = lake_root / "tables"
    queries_dir = lake_root / "queries"

    tables: list[LakeTableInfo] = []
    for parquet_file in sorted(tables_dir.glob("*.parquet"), key=lambda p: p.stem.lower()):
        table_name = parquet_file.stem
        meta_file = tables_dir / f"{table_name}.meta.json"
        if meta_file.is_file():
            try:
                info = LakeTableInfo.model_validate_json(meta_file.read_text(encoding="utf-8"))
                info.file_path = str(parquet_file)
                info.tem_rota = (tables_dir / f"{table_name}.rota.json").is_file()
                tables.append(info)
                continue
            except Exception:  # noqa: BLE001
                pass

        # Fallback: lê schema/contagem direto do Parquet (útil se outra pessoa copiou um .parquet)
        df = pl.read_parquet(parquet_file)
        mtime = datetime.fromtimestamp(parquet_file.stat().st_mtime, tz=UTC).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        tables.append(
            LakeTableInfo(
                table_name=table_name,
                file_path=str(parquet_file),
                row_count=df.height,
                columns=list(df.columns),
                published_at=mtime,
            )
        )

    queries: list[SavedQuery] = []
    for qfile in sorted(queries_dir.glob("*.query.json"), key=lambda p: p.name.lower()):
        try:
            queries.append(SavedQuery.model_validate_json(qfile.read_text(encoding="utf-8")))
        except Exception:  # noqa: BLE001
            continue

    return LakeCatalogResponse(
        lake_dir=str(lake_root),
        tables=tables,
        queries=queries,
    )


def save_shared_query(
    titulo: str,
    sql: str,
    query_id: str | None = None,
    descricao: str = "",
    autor: str = "Equipe Fiscal",
    empresa_ref: str = "",
    tags: list[str] | None = None,
    lake_dir: str | None = None,
) -> SavedQuery:
    """Salva ou atualiza uma consulta SQL compartilhável (.query.json) no Data Lake."""
    validated_sql = validate_readonly_sql(sql)
    lake_root = resolve_lake_dir(lake_dir)
    queries_dir = lake_root / "queries"

    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    resolved_id = (
        _sanitize_identifier(query_id, fallback=f"q_{uuid.uuid4().hex[:8]}")
        if query_id
        else _sanitize_identifier(titulo, fallback=f"q_{uuid.uuid4().hex[:8]}")
    )

    qpath = queries_dir / f"{resolved_id}.query.json"
    created_at = now
    if qpath.is_file():
        try:
            existing = SavedQuery.model_validate_json(qpath.read_text(encoding="utf-8"))
            created_at = existing.created_at or now
        except Exception:  # noqa: BLE001
            pass

    saved = SavedQuery(
        query_id=resolved_id,
        titulo=titulo.strip(),
        descricao=descricao.strip(),
        autor=autor.strip() or "Equipe Fiscal",
        empresa_ref=empresa_ref.strip(),
        sql=validated_sql,
        tags=[t.strip() for t in (tags or []) if t.strip()],
        created_at=created_at,
        updated_at=now,
    )
    qpath.write_text(saved.model_dump_json(indent=2), encoding="utf-8")
    return saved


def delete_shared_query(query_id: str, lake_dir: str | None = None) -> bool:
    """Remove uma consulta salva do Data Lake."""
    lake_root = resolve_lake_dir(lake_dir)
    safe_id = _sanitize_identifier(query_id, fallback="")
    if not safe_id:
        return False
    qpath = lake_root / "queries" / f"{safe_id}.query.json"
    if qpath.is_file():
        qpath.unlink()
        return True
    return False


def delete_lake_table(table_name: str, lake_dir: str | None = None) -> bool:
    """Remove uma tabela Parquet e seus metadados do Data Lake."""
    lake_root = resolve_lake_dir(lake_dir)
    safe_name = _sanitize_identifier(table_name, fallback="")
    if not safe_name:
        return False
    pfile = lake_root / "tables" / f"{safe_name}.parquet"
    mfile = lake_root / "tables" / f"{safe_name}.meta.json"
    removed = False
    if pfile.is_file():
        pfile.unlink()
        removed = True
    if mfile.is_file():
        mfile.unlink()
    (lake_root / "tables" / f"{safe_name}.rota.json").unlink(missing_ok=True)
    return removed


def execute_lake_sql(
    sql: str,
    lake_dir: str | None = None,
    limit: int = 200,
) -> RunLakeQueryResponse:
    """Executa uma consulta SQL DuckDB somente-leitura sobre todas as tabelas Parquet do Lake."""
    validated_sql = validate_readonly_sql(sql)
    lake_root = resolve_lake_dir(lake_dir)
    tables_dir = lake_root / "tables"

    start = time.perf_counter()
    # As tabelas do Lake são lidas pelo PyArrow (lazy) e registradas no sandbox: o DuckDB
    # nunca recebe caminhos de arquivo e não consegue ler/gravar nada no disco (Spec 0001).
    datasets: dict[str, pa_ds.Dataset] = {}
    for parquet_file in sorted(tables_dir.glob("*.parquet"), key=lambda p: p.stem.lower()):
        safe_view = _sanitize_identifier(parquet_file.stem, fallback="tabela")
        datasets[safe_view] = pa_ds.dataset(str(parquet_file), format="parquet")

    columns, raw_rows = query_rows(validated_sql, datasets, limit=limit + 1)

    truncated = len(raw_rows) > limit
    display_rows = raw_rows[:limit]
    rows: list[dict[str, Any]] = [
        to_display_row(columns, row) for row in display_rows
    ]
    duration_ms = round((time.perf_counter() - start) * 1000, 2)

    return RunLakeQueryResponse(
        lake_dir=str(lake_root),
        columns=columns,
        rows=rows,
        row_count=len(rows),
        truncated=truncated,
        duration_ms=duration_ms,
    )
