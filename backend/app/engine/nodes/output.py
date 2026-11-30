"""Etapas de saída: Planilha CSV, Dossiê, Tabela tratada no Lake e Anotação."""

from __future__ import annotations

import time

import polars as pl

from app.domain.models import (
    BrandTheme,
    DossierResult,
    GraphDefinition,
    NodeDefinition,
    NodeExecutionSummary,
)
from app.engine.datalake import publish_dataframe_to_lake
from app.engine.nodes.base import RunContext, read_parent_dataframe, read_parent_frames, register
from app.engine.route import build_route
from app.engine.store import DuckDBAuditStore
from app.reporting.dossier import compile_dossier


def _execute_export_csv(
    node: NodeDefinition,
    parent_ids: list[str],
    store: DuckDBAuditStore,
) -> NodeExecutionSummary:
    start = time.perf_counter()
    input_df = read_parent_dataframe(node, parent_ids, store)
    empty_excluded = input_df.head(0).with_columns(
        pl.lit("").cast(pl.Utf8).alias("motivo_exclusao"),
        pl.lit("").cast(pl.Utf8).alias("regra_id"),
    )
    store.save_node_tables(node.id, input_df, empty_excluded)
    sep = str(node.config.get("delimiter", ";"))

    return NodeExecutionSummary(
        node_id=node.id,
        node_type=node.type,
        label=node.label,
        descricao_simples=node.descricao_simples,
        base_legal=node.base_legal,
        input_count=input_df.height,
        approved_count=input_df.height,
        excluded_count=0,
        duration_ms=round((time.perf_counter() - start) * 1000, 2),
        metrics={
            "delimiter": sep,
            "filename": str(node.config.get("filename", "fiscow_export.csv")),
        },
    )


def _execute_dossier_export(
    node: NodeDefinition,
    parent_ids: list[str],
    run_id: str,
    graph: GraphDefinition,
    execution_order: list[str],
    summaries: dict[str, NodeExecutionSummary],
    store: DuckDBAuditStore,
    brand_theme: BrandTheme | None,
) -> tuple[NodeExecutionSummary, DossierResult]:
    start = time.perf_counter()
    # O Dossiê aceita várias entradas (ex.: PIS e COFINS): une pelo nome das colunas
    frames = read_parent_frames(node, parent_ids, store)
    input_df = pl.concat(frames, how="diagonal_relaxed") if len(frames) > 1 else frames[0]
    empty_excluded = input_df.head(0).with_columns(
        pl.lit("").cast(pl.Utf8).alias("motivo_exclusao"),
        pl.lit("").cast(pl.Utf8).alias("regra_id"),
    )
    store.save_node_tables(node.id, input_df, empty_excluded)

    summary = NodeExecutionSummary(
        node_id=node.id,
        node_type=node.type,
        label=node.label,
        descricao_simples=node.descricao_simples,
        base_legal=node.base_legal,
        input_count=input_df.height,
        approved_count=input_df.height,
        excluded_count=0,
        duration_ms=round((time.perf_counter() - start) * 1000, 2),
        metrics={"formatos": ["html", "markdown"]},
    )
    summaries[node.id] = summary
    store.save_node_summary(summary)

    dossier_title = node.config.get("title")
    dossier = compile_dossier(
        run_id=run_id,
        graph=graph,
        execution_order=[nid for nid in execution_order if nid in summaries],
        summaries=summaries,
        store=store,
        brand_theme=brand_theme,
        title=str(dossier_title) if dossier_title else None,
        secoes=[str(s) for s in node.config["secoes"]]
        if isinstance(node.config.get("secoes"), list)
        else None,
    )
    return (summary, dossier)


def _execute_lake_publish(
    node: NodeDefinition,
    parent_ids: list[str],
    store: DuckDBAuditStore,
    *,
    graph: GraphDefinition,
    run_id: str,
    executed_at: str,
    execution_order: list[str],
    summaries: dict[str, NodeExecutionSummary],
    lake_dir: str | None,
) -> NodeExecutionSummary:
    """Caixa "Salvar tabela tratada": grava o resultado no Data Lake com a rota (Spec 0005)."""
    start = time.perf_counter()
    input_df = read_parent_dataframe(node, parent_ids, store)
    empty_excluded = input_df.head(0).with_columns(
        pl.lit("").cast(pl.Utf8).alias("motivo_exclusao"),
        pl.lit("").cast(pl.Utf8).alias("regra_id"),
    )
    store.save_node_tables(node.id, input_df, empty_excluded)
    table_name = str(node.config.get("table_name") or f"tabela_{graph.graph_id}")
    pending = NodeExecutionSummary(
        node_id=node.id,
        node_type=node.type,
        label=node.label,
        descricao_simples=node.descricao_simples,
        base_legal=node.base_legal,
        input_count=input_df.height,
        approved_count=input_df.height,
        excluded_count=0,
        duration_ms=0.0,
        metrics={"tabela": table_name},
    )
    rota = build_route(
        graph=graph,
        run_id=run_id,
        executed_at=executed_at,
        execution_order=execution_order,
        summaries={**summaries, node.id: pending},
        target_node=node.id,
    )
    info = publish_dataframe_to_lake(
        input_df,
        table_name,
        run_id=run_id,
        node_id=node.id,
        empresa_ref=graph.company_profile.razao_social,
        descricao=str(node.config.get("descricao") or node.descricao_simples),
        lake_dir=lake_dir,
        rota=rota,
    )
    return pending.model_copy(
        update={
            "duration_ms": round((time.perf_counter() - start) * 1000, 2),
            "metrics": {
                "tabela": info.table_name,
                "arquivo": info.file_path,
                "linhas": info.row_count,
                "colunas": len(info.columns),
                "rota_passos": len(rota.passos),
            },
        }
    )


@register("export_csv")
def _run_export_csv(
    node: NodeDefinition, parent_ids: list[str], ctx: RunContext
) -> NodeExecutionSummary:
    return _execute_export_csv(node, parent_ids, ctx.store)


@register("dossier_export", entradas="varias")
def _run_dossier(
    node: NodeDefinition, parent_ids: list[str], ctx: RunContext
) -> NodeExecutionSummary:
    summary, ctx.dossier = _execute_dossier_export(
        node=node,
        parent_ids=parent_ids,
        run_id=ctx.run_id,
        graph=ctx.graph,
        execution_order=ctx.execution_order,
        summaries=ctx.summaries,
        store=ctx.store,
        brand_theme=ctx.brand_theme,
    )
    return summary


@register("lake_publish")
def _run_lake_publish(
    node: NodeDefinition, parent_ids: list[str], ctx: RunContext
) -> NodeExecutionSummary:
    return _execute_lake_publish(
        node,
        parent_ids,
        ctx.store,
        graph=ctx.graph,
        run_id=ctx.run_id,
        executed_at=ctx.executed_at,
        execution_order=ctx.execution_order,
        summaries=ctx.summaries,
        lake_dir=ctx.lake_dir,
    )


@register("note", entradas="nenhuma")
def _run_note(node: NodeDefinition, parent_ids: list[str], ctx: RunContext) -> NodeExecutionSummary:
    return NodeExecutionSummary(
        node_id=node.id,
        node_type=node.type,
        label=node.label,
        descricao_simples=node.descricao_simples,
        base_legal=node.base_legal,
        input_count=0,
        approved_count=0,
        excluded_count=0,
        duration_ms=0.0,
        metrics={"kind": "annotation"},
    )
