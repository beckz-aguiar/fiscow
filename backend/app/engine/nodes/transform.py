"""Etapas de transformação: Filtro, Agregação, ferramentas genéricas, SQL e União."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

import polars as pl

from app.domain.models import (
    FilterCondition,
    NodeDefinition,
    NodeExecutionSummary,
)
from app.engine.conditions import build_condition_expr as _build_condition_expr
from app.engine.dag import GraphValidationError
from app.engine.datalake import validate_readonly_sql
from app.engine.nodes.base import RunContext, read_parent_dataframe, read_parent_frames, register
from app.engine.sql_sandbox import query_to_polars
from app.engine.store import DuckDBAuditStore
from app.engine.tools.preparo import aggregation_exprs
from app.engine.tools.registry import apply_tool, validate_tool


def _default_exclusion_reason(condition: FilterCondition) -> str:
    if condition.motivo_exclusao:
        return condition.motivo_exclusao

    labels = {
        "eq": "igual a",
        "neq": "diferente de",
        "in": "contido em",
        "not_in": "fora de",
        "gt": "maior que",
        "gte": "maior ou igual a",
        "lt": "menor que",
        "lte": "menor ou igual a",
        "is_null": "vazio",
        "not_null": "preenchido",
        "contains": "contendo",
    }
    op_label = labels.get(condition.operador, condition.operador)
    return f"Não atendeu à condição: {condition.campo} {op_label} {condition.valor!r}"


def _execute_audit_filter(
    node: NodeDefinition,
    parent_ids: list[str],
    store: DuckDBAuditStore,
) -> NodeExecutionSummary:
    start = time.perf_counter()
    input_df = read_parent_dataframe(node, parent_ids, store)
    raw_conditions = node.config.get("conditions", [])
    _raise_if_invalid(node, input_df)
    conditions = [FilterCondition.model_validate(item) for item in raw_conditions]

    if input_df.height == 0 or not conditions:
        empty_excluded = input_df.head(0).with_columns(
            pl.lit("").cast(pl.Utf8).alias("motivo_exclusao"),
            pl.lit("").cast(pl.Utf8).alias("regra_id"),
        )
        store.save_node_tables(node.id, input_df, empty_excluded)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        return NodeExecutionSummary(
            node_id=node.id,
            node_type=node.type,
            label=node.label,
            descricao_simples=node.descricao_simples,
            base_legal=node.base_legal,
            input_count=input_df.height,
            approved_count=input_df.height,
            excluded_count=0,
            duration_ms=duration_ms,
            metrics={"condicoes_avaliadas": len(conditions)},
        )

    reason_exprs: list[pl.Expr] = []
    pass_exprs: list[pl.Expr] = []
    for cond in conditions:
        cond_expr = _build_condition_expr(cond, input_df.columns, input_df.schema).fill_null(False)
        pass_exprs.append(cond_expr)
        reason_text = _default_exclusion_reason(cond)
        reason_exprs.append(
            pl.when(~cond_expr).then(pl.lit(reason_text)).otherwise(pl.lit(None, dtype=pl.Utf8))
        )

    # Combinação das condições (Spec 0009): E (padrão, todas) ou OU (pelo menos uma)
    logica = str(node.config.get("logica", "e"))
    combined_pass = pass_exprs[0]
    for expr in pass_exprs[1:]:
        combined_pass = combined_pass | expr if logica == "ou" else combined_pass & expr

    motivo = pl.concat_str(reason_exprs, separator=" | ", ignore_nulls=True)
    if logica == "ou":
        motivo = pl.concat_str(
            [pl.lit("Não atendeu a nenhuma das condições: "), motivo], ignore_nulls=True
        )
    evaluated = input_df.with_columns(
        combined_pass.alias("_fiscow_pass"),
        motivo.alias("motivo_exclusao"),
    )

    approved_df = evaluated.filter(pl.col("_fiscow_pass")).drop(["_fiscow_pass", "motivo_exclusao"])
    excluded_df = (
        evaluated.filter(~pl.col("_fiscow_pass"))
        .drop("_fiscow_pass")
        .with_columns(pl.lit(f"FILTER_{node.id.upper()}").alias("regra_id"))
    )

    if {"chave_nfe", "n_item"}.issubset(set(approved_df.columns)):
        approved_df = approved_df.sort(["chave_nfe", "n_item"])
        excluded_df = excluded_df.sort(["chave_nfe", "n_item"])

    store.save_node_tables(node.id, approved_df, excluded_df)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)

    return NodeExecutionSummary(
        node_id=node.id,
        node_type=node.type,
        label=node.label,
        descricao_simples=node.descricao_simples,
        base_legal=node.base_legal,
        input_count=input_df.height,
        approved_count=approved_df.height,
        excluded_count=excluded_df.height,
        duration_ms=duration_ms,
        metrics={
            "condicoes_avaliadas": len(conditions),
            "taxa_aprovacao_pct": round((approved_df.height / input_df.height) * 100, 2)
            if input_df.height
            else 100.0,
        },
    )


def _execute_group_aggregate(
    node: NodeDefinition,
    parent_ids: list[str],
    store: DuckDBAuditStore,
) -> NodeExecutionSummary:
    start = time.perf_counter()
    input_df = read_parent_dataframe(node, parent_ids, store)
    raw_group_by = node.config.get("group_by", ["cfop", "uf_dest"])
    group_cols = [
        str(col)
        for col in (raw_group_by if isinstance(raw_group_by, list) else [raw_group_by])
        if str(col) in input_df.columns
    ]

    empty_excluded = input_df.head(0).with_columns(
        pl.lit("").cast(pl.Utf8).alias("motivo_exclusao"),
        pl.lit("").cast(pl.Utf8).alias("regra_id"),
    )

    if input_df.height == 0 or not group_cols:
        store.save_node_tables(node.id, input_df, empty_excluded)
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
            metrics={"group_by": group_cols},
        )

    if node.config.get("agregacoes") is not None:
        # Cálculos escolhidos pelo usuário (Spec 0009); sem eles, segue o modo clássico abaixo
        _raise_if_invalid(node, input_df)
        grouped_df = (
            input_df.group_by(group_cols, maintain_order=False)
            .agg(aggregation_exprs(node.config))
            .sort(group_cols, nulls_last=True)
        )
        store.save_node_tables(node.id, grouped_df, empty_excluded)
        return NodeExecutionSummary(
            node_id=node.id,
            node_type=node.type,
            label=node.label,
            descricao_simples=node.descricao_simples,
            base_legal=node.base_legal,
            input_count=input_df.height,
            approved_count=grouped_df.height,
            excluded_count=0,
            duration_ms=round((time.perf_counter() - start) * 1000, 2),
            metrics={"group_by": group_cols, "grupos": grouped_df.height},
        )

    agg_exprs: list[pl.Expr] = [pl.len().alias("qtd_registros")]
    # Soma colunas monetárias da NF-e (v_*) e do SPED (VL_*), além dos cálculos das regras
    money_cols = [
        col
        for col, dtype in input_df.schema.items()
        if col not in group_cols
        and dtype.is_numeric()
        and not col.endswith("_cabecalho")  # total da nota repetido em cada item
        and (
            col.startswith(("v_", "VL_"))
            or col in {"valor_destacado", "valor_esperado", "diferenca"}
        )
    ]
    for num_col in money_cols:
        agg_exprs.append(pl.col(num_col).sum().round(2).alias(f"total_{num_col}"))

    grouped_df = input_df.group_by(group_cols).agg(agg_exprs).sort(group_cols)
    store.save_node_tables(node.id, grouped_df, empty_excluded)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)

    return NodeExecutionSummary(
        node_id=node.id,
        node_type=node.type,
        label=node.label,
        descricao_simples=node.descricao_simples,
        base_legal=node.base_legal,
        input_count=input_df.height,
        approved_count=grouped_df.height,
        excluded_count=0,
        duration_ms=duration_ms,
        metrics={"group_by": group_cols, "grupos": grouped_df.height},
    )


def _raise_if_invalid(node: NodeDefinition, input_df: pl.DataFrame) -> None:
    erros = validate_tool(node.type, node.config, dict(input_df.schema))
    if erros:
        raise GraphValidationError(f"Ferramenta '{node.label}': " + " ".join(erros))


ToolMetrics = Callable[[dict[str, Any], pl.DataFrame], dict[str, Any]]
TOOL_METRICS: dict[str, ToolMetrics] = {
    "formula": lambda cfg, df: {
        "colunas_criadas": [str(f.get("coluna")) for f in cfg.get("formulas", [])]
    },
    "select_columns": lambda cfg, df: {"colunas_saida": df.width},
    "sort_rows": lambda cfg, df: {"criterios": len(cfg.get("ordenacao", []))},
    "rank_rows": lambda cfg, df: {"coluna_posicao": str(cfg.get("nome_coluna", ""))},
    "data_cleaning": lambda cfg, df: {"tratamentos": len(cfg.get("operacoes", []))},
}


def _execute_tool(
    node: NodeDefinition,
    parent_ids: list[str],
    store: DuckDBAuditStore,
) -> NodeExecutionSummary:
    """Fórmula, Selecionar, Ordenar, Ranking e Limpeza: o mesmo ciclo para todas."""
    start = time.perf_counter()
    input_df = read_parent_dataframe(node, parent_ids, store)
    _raise_if_invalid(node, input_df)
    try:
        result_df, excluded = apply_tool(node.type, input_df, node.config)
    except ValueError as exc:  # ex.: valor que não converte para o tipo escolhido
        raise GraphValidationError(f"Ferramenta '{node.label}': {exc}") from exc
    if excluded is None:
        excluded = input_df.head(0).with_columns(pl.lit("").cast(pl.Utf8).alias("motivo_exclusao"))
    excluded = excluded.with_columns(pl.lit(f"TOOL_{node.id.upper()}").alias("regra_id"))
    store.save_node_tables(node.id, result_df, excluded)
    return NodeExecutionSummary(
        node_id=node.id,
        node_type=node.type,
        label=node.label,
        descricao_simples=node.descricao_simples,
        base_legal=node.base_legal,
        input_count=input_df.height,
        approved_count=result_df.height,
        excluded_count=excluded.height,
        duration_ms=round((time.perf_counter() - start) * 1000, 2),
        metrics=TOOL_METRICS[node.type](node.config, result_df),
    )


def _execute_sql_transform(
    node: NodeDefinition,
    parent_ids: list[str],
    store: DuckDBAuditStore,
) -> NodeExecutionSummary:
    start = time.perf_counter()
    input_df = read_parent_dataframe(node, parent_ids, store)
    raw_sql = str(node.config.get("sql", "SELECT * FROM input")).strip()
    validated_sql = validate_readonly_sql(raw_sql)

    empty_excluded = input_df.head(0).with_columns(
        pl.lit("").cast(pl.Utf8).alias("motivo_exclusao"),
        pl.lit("").cast(pl.Utf8).alias("regra_id"),
    )

    # SQL do usuário roda em conexão isolada e travada, nunca na conexão da sessão (Spec 0001)
    result_df = query_to_polars(validated_sql, {"input": input_df.to_arrow()})

    store.save_node_tables(node.id, result_df, empty_excluded)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)

    return NodeExecutionSummary(
        node_id=node.id,
        node_type=node.type,
        label=node.label,
        descricao_simples=node.descricao_simples,
        base_legal=node.base_legal,
        input_count=input_df.height,
        approved_count=result_df.height,
        excluded_count=0,
        duration_ms=duration_ms,
        metrics={"colunas_saida": len(result_df.columns)},
    )


def _execute_union(
    node: NodeDefinition,
    parent_ids: list[str],
    store: DuckDBAuditStore,
    labels: dict[str, str],
) -> NodeExecutionSummary:
    """Ferramenta "Unir tabelas": empilha as entradas pelo nome das colunas (Spec 0016).

    Colunas que existem só em uma das entradas ficam vazias nas linhas das outras. Opcionalmente
    acrescenta a coluna ``origem_etapa`` com o nome da etapa de onde cada linha veio.
    """
    start = time.perf_counter()
    frames = read_parent_frames(node, parent_ids, store)
    if node.config.get("coluna_origem"):
        frames = [
            df.with_columns(pl.lit(labels.get(pid, pid)).alias("origem_etapa"))
            for pid, df in zip(parent_ids, frames, strict=True)
        ]
    try:
        result = pl.concat(frames, how="diagonal_relaxed") if len(frames) > 1 else frames[0]
    except (pl.exceptions.SchemaError, pl.exceptions.ComputeError) as exc:
        raise GraphValidationError(
            f"'{node.label}': as entradas têm colunas com o mesmo nome e tipos incompatíveis "
            f"({exc}). Ajuste o tipo com 'Selecionar colunas' antes de unir."
        ) from exc
    empty_excluded = result.head(0).with_columns(
        pl.lit("").cast(pl.Utf8).alias("motivo_exclusao"),
        pl.lit("").cast(pl.Utf8).alias("regra_id"),
    )
    store.save_node_tables(node.id, result, empty_excluded)
    return NodeExecutionSummary(
        node_id=node.id,
        node_type=node.type,
        label=node.label,
        descricao_simples=node.descricao_simples,
        base_legal=node.base_legal,
        input_count=sum(df.height for df in frames),
        approved_count=result.height,
        excluded_count=0,
        duration_ms=round((time.perf_counter() - start) * 1000, 2),
        metrics={
            "entradas": len(frames),
            "linhas_por_entrada": [df.height for df in frames],
            "colunas_saida": result.width,
        },
    )


@register("audit_filter")
def _run_audit_filter(
    node: NodeDefinition, parent_ids: list[str], ctx: RunContext
) -> NodeExecutionSummary:
    return _execute_audit_filter(node, parent_ids, ctx.store)


@register("group_aggregate")
def _run_group_aggregate(
    node: NodeDefinition, parent_ids: list[str], ctx: RunContext
) -> NodeExecutionSummary:
    return _execute_group_aggregate(node, parent_ids, ctx.store)


@register("sql_transform")
def _run_sql(node: NodeDefinition, parent_ids: list[str], ctx: RunContext) -> NodeExecutionSummary:
    return _execute_sql_transform(node, parent_ids, ctx.store)


@register("union", entradas="varias")
def _run_union(
    node: NodeDefinition, parent_ids: list[str], ctx: RunContext
) -> NodeExecutionSummary:
    return _execute_union(node, parent_ids, ctx.store, {n.id: n.label for n in ctx.graph.nodes})


def _run_tool(node: NodeDefinition, parent_ids: list[str], ctx: RunContext) -> NodeExecutionSummary:
    return _execute_tool(node, parent_ids, ctx.store)


for _tipo in TOOL_METRICS:
    register(_tipo)(_run_tool)
