"""Etapas de entrada: XML NF-e, arquivo SPED, banco SQLite, arquivos Parquet e arquivos CSV."""

from __future__ import annotations

import hashlib
import time
from pathlib import Path

import polars as pl

from app.config import resolve_data_directory, resolve_sped_source
from app.domain.models import (
    ManifestInput,
    NodeDefinition,
    NodeExecutionSummary,
)
from app.engine.dag import GraphValidationError
from app.engine.nodes.base import RunContext, register
from app.engine.sped_explorer import SpedExplorer, open_sped_file
from app.engine.store import DuckDBAuditStore
from app.parsers.csv_source import ler_csv
from app.parsers.nfe_xml import parse_nfe_directory
from app.parsers.parquet_source import ler_parquet
from app.parsers.sqlite_source import read_sqlite_table


def _execute_ingest_nfe(
    node: NodeDefinition,
    store: DuckDBAuditStore,
    sink: list[ManifestInput] | None = None,
) -> NodeExecutionSummary:
    start = time.perf_counter()
    source_dir_str = str(node.config.get("source_dir", "fixtures/nfe"))
    directory = resolve_data_directory(source_dir_str)
    output = parse_nfe_directory(directory)

    store.save_node_tables(node.id, output.approved_df, output.excluded_df)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)

    return NodeExecutionSummary(
        node_id=node.id,
        node_type=node.type,
        label=node.label,
        descricao_simples=node.descricao_simples,
        base_legal=node.base_legal,
        input_count=output.total_input_rows,
        approved_count=output.approved_df.height,
        excluded_count=output.excluded_df.height,
        duration_ms=duration_ms,
        metrics={
            "source_dir": source_dir_str,
            "lote_sha256": _lote_sha256(output.arquivos_sha256, node.id, sink),
            "arquivos_lidos": output.data_quality.arquivos_lidos,
            "notas_unicas": output.data_quality.notas_unicas,
            "total_erros_dq": output.data_quality.total_erros,
            "total_alertas_dq": output.data_quality.total_alertas,
        },
        data_quality=output.data_quality,
    )


def _execute_ingest_sped(
    node: NodeDefinition,
    store: DuckDBAuditStore,
) -> NodeExecutionSummary:
    """Caixa "Importar SPED": entrega a tabela de um registro (ex.: C170) com campos nomeados.

    Registros com alerta estrutural (ex.: item sem nota) vão para a Trilha de Exclusões.
    """
    start = time.perf_counter()
    source = str(node.config.get("source_path", "exemplo"))
    registro = str(node.config.get("registro", "C170")).strip().upper()
    summary = open_sped_file(resolve_sped_source(source))
    approved_df, excluded_df = SpedExplorer(summary.sped_id).register_table(registro)
    store.save_node_tables(node.id, approved_df, excluded_df)

    return NodeExecutionSummary(
        node_id=node.id,
        node_type=node.type,
        label=node.label,
        descricao_simples=node.descricao_simples,
        base_legal=node.base_legal,
        input_count=approved_df.height + excluded_df.height,
        approved_count=approved_df.height,
        excluded_count=excluded_df.height,
        duration_ms=round((time.perf_counter() - start) * 1000, 2),
        metrics={
            "arquivo": summary.arquivo,
            "registro": registro,
            "sped_id": summary.sped_id,
            "empresa": summary.empresa,
            "periodo": f"{summary.periodo_inicio} a {summary.periodo_fim}",
            "alertas_estruturais_arquivo": summary.total_alertas,
            "sha256": summary.sha256,
            "sped_nome": summary.layout_nome,
            "sped_kind": summary.sped,
        },
    )


def _execute_ingest_database(
    node: NodeDefinition,
    store: DuckDBAuditStore,
) -> NodeExecutionSummary:
    """Caixa "Banco de dados" (Spec 0008, H8): lê uma tabela de um banco SQLite, somente leitura."""
    start = time.perf_counter()
    engine = str(node.config.get("engine", "sqlite"))
    if engine != "sqlite":
        raise GraphValidationError(f"Banco '{engine}' ainda não é suportado (somente SQLite).")
    db_path = str(node.config.get("db_path", "")).strip()
    table = str(node.config.get("table", "")).strip()
    if not db_path or not table:
        raise GraphValidationError(
            f"Na ferramenta '{node.label}', escolha o arquivo do banco e a tabela a importar."
        )
    try:
        df, metrics = read_sqlite_table(Path(db_path), table)
    except (FileNotFoundError, ValueError) as exc:
        raise GraphValidationError(f"Ferramenta '{node.label}': {exc}") from exc
    store.save_node_tables(node.id, df, df.head(0))
    return NodeExecutionSummary(
        node_id=node.id,
        node_type=node.type,
        label=node.label,
        descricao_simples=node.descricao_simples,
        base_legal=node.base_legal,
        input_count=df.height,
        approved_count=df.height,
        excluded_count=0,
        duration_ms=round((time.perf_counter() - start) * 1000, 2),
        metrics=metrics,
    )


def _execute_ingest_parquet(
    node: NodeDefinition,
    store: DuckDBAuditStore,
    sink: list[ManifestInput] | None = None,
) -> NodeExecutionSummary:
    """Caixa "Arquivos Parquet" (Spec 0024): um arquivo ou uma pasta, somente leitura."""
    start = time.perf_counter()
    caminho = str(node.config.get("source_path", "")).strip()
    if not caminho:
        raise GraphValidationError(
            f"Na ferramenta '{node.label}', escolha o arquivo ou a pasta com os Parquets."
        )
    try:
        df, leitura = ler_parquet(Path(caminho))
    except (FileNotFoundError, ValueError) as exc:
        raise GraphValidationError(f"Ferramenta '{node.label}': {exc}") from exc
    except (OSError, pl.exceptions.PolarsError) as exc:
        raise GraphValidationError(
            f"Ferramenta '{node.label}': não foi possível ler o Parquet ({type(exc).__name__})."
        ) from exc
    store.save_node_tables(node.id, df, df.head(0))
    if sink is not None:
        for rel, sha in leitura.arquivos:
            sink.append(ManifestInput(node_id=node.id, arquivo=rel, sha256=sha))
    return NodeExecutionSummary(
        node_id=node.id,
        node_type=node.type,
        label=node.label,
        descricao_simples=node.descricao_simples,
        base_legal=node.base_legal,
        input_count=df.height,
        approved_count=df.height,
        excluded_count=0,
        duration_ms=round((time.perf_counter() - start) * 1000, 2),
        metrics={
            "caminho": leitura.caminho,
            "arquivos_lidos": len(leitura.arquivos),
            "lote_sha256": leitura.lote_sha256,
            "linhas": leitura.linhas,
            "colunas": leitura.colunas,
        },
    )


def _execute_ingest_csv(
    node: NodeDefinition,
    store: DuckDBAuditStore,
    sink: list[ManifestInput] | None = None,
) -> NodeExecutionSummary:
    """Entrada CSV (Spec 0024): um arquivo ou uma pasta, todas as colunas como texto."""
    start = time.perf_counter()
    caminho = str(node.config.get("source_path", "")).strip()
    if not caminho:
        raise GraphValidationError(
            f"Na ferramenta '{node.label}', escolha o arquivo ou a pasta com os CSVs."
        )
    try:
        df, leitura = ler_csv(
            Path(caminho),
            separador=str(node.config.get("separador", "auto")),
            codificacao=str(node.config.get("codificacao", "auto")),
        )
    except (FileNotFoundError, ValueError) as exc:
        raise GraphValidationError(f"Ferramenta '{node.label}': {exc}") from exc
    except (OSError, pl.exceptions.PolarsError) as exc:
        raise GraphValidationError(
            f"Ferramenta '{node.label}': não foi possível ler o CSV ({type(exc).__name__})."
        ) from exc
    store.save_node_tables(node.id, df, df.head(0))
    if sink is not None:
        for rel, sha in leitura.arquivos:
            sink.append(ManifestInput(node_id=node.id, arquivo=rel, sha256=sha))
    return NodeExecutionSummary(
        node_id=node.id,
        node_type=node.type,
        label=node.label,
        descricao_simples=node.descricao_simples,
        base_legal=node.base_legal,
        input_count=df.height,
        approved_count=df.height,
        excluded_count=0,
        duration_ms=round((time.perf_counter() - start) * 1000, 2),
        metrics={
            "caminho": leitura.caminho,
            "arquivos_lidos": len(leitura.arquivos),
            "lote_sha256": leitura.lote_sha256,
            "linhas": leitura.linhas,
            "colunas": leitura.colunas,
            "separador": leitura.separador,
            "codificacao": leitura.codificacao,
        },
    )


def _lote_sha256(
    arquivos: tuple[tuple[str, str], ...],
    node_id: str = "",
    sink: list[ManifestInput] | None = None,
) -> str:
    """Hash determinístico do lote: SHA-256 dos hashes dos XMLs, em ordem de nome.

    Os hashes vêm da própria leitura do parser (cada XML é aberto uma vez só). Com ``sink``,
    registra também o hash de cada arquivo para o manifesto de execução.
    """
    digest = hashlib.sha256()
    for nome, sha in sorted(arquivos, key=lambda a: a[0].lower()):
        digest.update(nome.encode("utf-8"))
        digest.update(bytes.fromhex(sha))
        if sink is not None:
            sink.append(ManifestInput(node_id=node_id, arquivo=nome, sha256=sha))
    return digest.hexdigest()


@register("ingest_nfe_xml", entradas="nenhuma")
def _run_ingest_nfe(
    node: NodeDefinition, parent_ids: list[str], ctx: RunContext
) -> NodeExecutionSummary:
    return _execute_ingest_nfe(node, ctx.store, ctx.entradas)


@register("ingest_sped", entradas="nenhuma")
def _run_ingest_sped(
    node: NodeDefinition, parent_ids: list[str], ctx: RunContext
) -> NodeExecutionSummary:
    summary = _execute_ingest_sped(node, ctx.store)
    ctx.entradas.append(
        ManifestInput(
            node_id=node.id,
            arquivo=Path(str(summary.metrics.get("arquivo", ""))).name,
            sha256=str(summary.metrics.get("sha256", "")),
        )
    )
    return summary


@register("ingest_database", entradas="nenhuma")
def _run_ingest_database(
    node: NodeDefinition, parent_ids: list[str], ctx: RunContext
) -> NodeExecutionSummary:
    summary = _execute_ingest_database(node, ctx.store)
    db_name = Path(str(node.config.get("db_path", "")).strip()).name
    # O leitor SQLite já calcula o hash do arquivo (sem ler o banco duas vezes)
    ctx.entradas.append(
        ManifestInput(node_id=node.id, arquivo=db_name, sha256=str(summary.metrics["sha256"]))
    )
    return summary


@register("ingest_parquet", entradas="nenhuma")
def _run_ingest_parquet(
    node: NodeDefinition, parent_ids: list[str], ctx: RunContext
) -> NodeExecutionSummary:
    return _execute_ingest_parquet(node, ctx.store, ctx.entradas)


@register("ingest_csv", entradas="nenhuma")
def _run_ingest_csv(
    node: NodeDefinition, parent_ids: list[str], ctx: RunContext
) -> NodeExecutionSummary:
    return _execute_ingest_csv(node, ctx.store, ctx.entradas)
