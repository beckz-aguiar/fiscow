"""Executor DAG determinístico dos 4 nós do MVP v0.1 (Polars + DuckDB)."""

from __future__ import annotations

import time
import uuid
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import polars as pl

from app.config import ensure_runs_dir, resolve_data_directory, resolve_sped_source
from app.domain.models import (
    BrandTheme,
    CompanyProfile,
    DossierResult,
    EdgeDefinition,
    FilterCondition,
    GraphDefinition,
    LegalCitation,
    LegalRule,
    NodeDefinition,
    NodeExecutionSummary,
    NodePosition,
    RunFlowResponse,
)
from app.engine.dag import GraphValidationError, topological_sort_graph
from app.engine.datalake import validate_readonly_sql
from app.engine.sped_explorer import SpedExplorer, open_sped_file
from app.engine.sql_sandbox import query_to_polars
from app.engine.store import DuckDBAuditStore
from app.parsers.nfe_xml import parse_nfe_directory
from app.reporting.dossier import compile_dossier
from app.rules.loader import load_rule_pack


def _build_condition_expr(condition: FilterCondition, available_columns: list[str]) -> pl.Expr:
    """Compila uma FilterCondition declarativa para expressão Polars (sem SQL/eval arbitrário)."""
    col_name = condition.campo
    if col_name not in available_columns:
        raise GraphValidationError(
            f"Campo '{col_name}' referenciado no filtro não existe nos dados de entrada."
        )

    col = pl.col(col_name)
    op = condition.operador
    val = condition.valor

    if op == "eq":
        return col.eq(val)
    if op == "neq":
        return col.ne(val)
    if op == "in":
        values = val if isinstance(val, list) else [val]
        return col.is_in(values)
    if op == "not_in":
        values = val if isinstance(val, list) else [val]
        return ~col.is_in(values)
    if op == "gt":
        return col.gt(val)
    if op == "gte":
        return col.ge(val)
    if op == "lt":
        return col.lt(val)
    if op == "lte":
        return col.le(val)
    if op == "is_null":
        return col.is_null()
    if op == "not_null":
        return col.is_not_null()
    if op == "contains":
        return col.cast(pl.Utf8).str.contains(str(val), literal=True)

    raise GraphValidationError(f"Operador de filtro não suportado: '{op}'.")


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


def _read_parent_dataframe(
    node: NodeDefinition,
    parent_ids: list[str],
    store: DuckDBAuditStore,
) -> pl.DataFrame:
    if not parent_ids:
        raise GraphValidationError(
            f"O nó '{node.id}' ({node.type}) exige pelo menos um nó de entrada conectado."
        )
    frames = [store.read_node_table(pid, kind="approved") for pid in parent_ids]
    if len(frames) == 1:
        return frames[0]
    return pl.concat(frames, how="vertical_relaxed")


def _execute_ingest_nfe(
    node: NodeDefinition,
    store: DuckDBAuditStore,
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
        },
    )


def _execute_audit_filter(
    node: NodeDefinition,
    parent_ids: list[str],
    store: DuckDBAuditStore,
) -> NodeExecutionSummary:
    start = time.perf_counter()
    input_df = _read_parent_dataframe(node, parent_ids, store)
    raw_conditions = node.config.get("conditions", [])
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
        cond_expr = _build_condition_expr(cond, input_df.columns).fill_null(False)
        pass_exprs.append(cond_expr)
        reason_text = _default_exclusion_reason(cond)
        reason_exprs.append(
            pl.when(~cond_expr)
            .then(pl.lit(reason_text))
            .otherwise(pl.lit(None, dtype=pl.Utf8))
        )

    combined_pass = pass_exprs[0]
    for expr in pass_exprs[1:]:
        combined_pass = combined_pass & expr

    evaluated = input_df.with_columns(
        combined_pass.alias("_fiscow_pass"),
        pl.concat_str(reason_exprs, separator=" | ", ignore_nulls=True).alias("motivo_exclusao"),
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


def _execute_legal_rule_apply(
    node: NodeDefinition,
    parent_ids: list[str],
    store: DuckDBAuditStore,
) -> NodeExecutionSummary:
    start = time.perf_counter()
    input_df = _read_parent_dataframe(node, parent_ids, store)
    pack_ref = str(node.config.get("rule_pack", "exemplo_revisao_icms"))
    pack = load_rule_pack(pack_ref)

    enriched_schema: dict[str, pl.DataType] = {
        **dict(zip(input_df.columns, input_df.dtypes, strict=False)),
        "regra_id": pl.String(),
        "regra_titulo": pl.String(),
        "dispositivo_legal": pl.String(),
        "aliquota_esperada": pl.Float64(),
        "icms_esperado": pl.Decimal(precision=18, scale=2),
        "diferenca_icms": pl.Decimal(precision=18, scale=2),
        "situacao_fiscal": pl.String(),
    }
    excluded_schema: dict[str, pl.DataType] = {
        **dict(zip(input_df.columns, input_df.dtypes, strict=False)),
        "motivo_exclusao": pl.String(),
        "regra_id": pl.String(),
    }

    if input_df.height == 0:
        empty_approved = pl.DataFrame(schema=enriched_schema)
        empty_excluded = pl.DataFrame(schema=excluded_schema)
        store.save_node_tables(node.id, empty_approved, empty_excluded)
        return NodeExecutionSummary(
            node_id=node.id,
            node_type=node.type,
            label=node.label,
            descricao_simples=node.descricao_simples,
            base_legal=node.base_legal,
            input_count=0,
            approved_count=0,
            excluded_count=0,
            duration_ms=round((time.perf_counter() - start) * 1000, 2),
            metrics={"pack_id": pack.pack_id, "pack_versao": pack.versao},
            applied_rules=pack.regras,
        )

    # Avaliação declarativa determinística por prioridade de regra no YAML
    remaining_df = input_df.with_row_index("_row_idx")
    matched_frames: list[pl.DataFrame] = []
    applied_rule_objs: list[LegalRule] = []

    for rule in pack.regras:
        if remaining_df.height == 0:
            break
        if rule.condicoes:
            rule_expr = _build_condition_expr(rule.condicoes[0], remaining_df.columns).fill_null(
                False
            )
            for cond in rule.condicoes[1:]:
                rule_expr = rule_expr & _build_condition_expr(
                    cond, remaining_df.columns
                ).fill_null(False)
        else:
            rule_expr = pl.lit(True)

        matched = remaining_df.filter(rule_expr)
        if matched.height > 0:
            applied_rule_objs.append(rule)
            matched_enriched = matched.with_columns(
                pl.lit(rule.rule_id).alias("regra_id"),
                pl.lit(rule.titulo).alias("regra_titulo"),
                pl.lit(rule.dispositivo_legal).alias("dispositivo_legal"),
                pl.lit(float(rule.aliquota_esperada)).alias("aliquota_esperada"),
                # Fração da alíquota e tolerância em Decimal: o ICMS esperado é calculado
                # com aritmética decimal exata (Constituição Art. I §5)
                pl.lit(
                    Decimal(str(rule.aliquota_esperada)) / Decimal(100),
                    dtype=pl.Decimal(precision=12, scale=8),
                ).alias("_aliquota_fracao"),
                pl.lit(
                    Decimal(str(rule.tolerancia_valor)),
                    dtype=pl.Decimal(precision=18, scale=2),
                ).alias("_tolerancia_valor"),
            )
            matched_frames.append(matched_enriched)
            remaining_df = remaining_df.filter(~rule_expr)

    if matched_frames:
        matched_all = pl.concat(matched_frames, how="vertical").drop("_row_idx")
        # Cálculo determinístico em DuckDB SQL puro (zero-copy Arrow)
        tmp_view = "_tmp_rule_input"
        store.conn.register(tmp_view, matched_all.to_arrow())
        try:
            approved_df = store.query_sql_to_polars(
                f"""
                WITH calc AS (
                    SELECT
                        *,
                        CAST(
                            ROUND(v_bc_icms * _aliquota_fracao, 2) AS DECIMAL(18, 2)
                        ) AS icms_esperado
                    FROM "{tmp_view}"
                )
                SELECT
                    * EXCLUDE (_tolerancia_valor, _aliquota_fracao),
                    CAST(v_icms - icms_esperado AS DECIMAL(18, 2)) AS diferenca_icms,
                    CASE
                        WHEN ABS(v_icms - icms_esperado) <= _tolerancia_valor
                            THEN 'CONFORME'
                        WHEN v_icms > icms_esperado
                            THEN 'DIVERGENTE_A_MAIOR'
                        ELSE 'DIVERGENTE_A_MENOR'
                    END AS situacao_fiscal
                FROM calc
                ORDER BY chave_nfe, n_item
                """
            )
        finally:
            store.conn.unregister(tmp_view)
    else:
        approved_df = pl.DataFrame(schema=enriched_schema)

    if remaining_df.height > 0:
        excluded_df = (
            remaining_df.drop("_row_idx")
            .with_columns(
                pl.lit(
                    f"Item não enquadrado em nenhuma regra vigente do pacote '{pack.pack_id}'"
                ).alias("motivo_exclusao"),
                pl.lit("UNMATCHED_LEGAL_RULE").alias("regra_id"),
            )
            .sort(["chave_nfe", "n_item"])
        )
    else:
        excluded_df = pl.DataFrame(schema=excluded_schema)

    store.save_node_tables(node.id, approved_df, excluded_df)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)

    total_bc = round(float(approved_df["v_bc_icms"].sum()), 2) if approved_df.height else 0.0
    total_dest = round(float(approved_df["v_icms"].sum()), 2) if approved_df.height else 0.0
    total_esp = round(float(approved_df["icms_esperado"].sum()), 2) if approved_df.height else 0.0
    total_dif = round(float(approved_df["diferenca_icms"].sum()), 2) if approved_df.height else 0.0
    conformes = (
        int(approved_df.filter(pl.col("situacao_fiscal") == "CONFORME").height)
        if approved_df.height
        else 0
    )
    divergentes = approved_df.height - conformes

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
            "pack_id": pack.pack_id,
            "pack_nome": pack.nome,
            "pack_versao": pack.versao,
            "tributo": pack.tributo,
            "total_bc_icms": total_bc,
            "total_icms_destacado": total_dest,
            "total_icms_esperado": total_esp,
            "total_diferenca_icms": total_dif,
            "itens_conformes": conformes,
            "itens_divergentes": divergentes,
        },
        applied_rules=applied_rule_objs or pack.regras,
    )


def _execute_group_aggregate(
    node: NodeDefinition,
    parent_ids: list[str],
    store: DuckDBAuditStore,
) -> NodeExecutionSummary:
    start = time.perf_counter()
    input_df = _read_parent_dataframe(node, parent_ids, store)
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
            or col in {"icms_esperado", "diferenca_icms"}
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


def _execute_sql_transform(
    node: NodeDefinition,
    parent_ids: list[str],
    store: DuckDBAuditStore,
) -> NodeExecutionSummary:
    start = time.perf_counter()
    input_df = _read_parent_dataframe(node, parent_ids, store)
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


def _execute_export_csv(
    node: NodeDefinition,
    parent_ids: list[str],
    store: DuckDBAuditStore,
) -> NodeExecutionSummary:
    start = time.perf_counter()
    input_df = _read_parent_dataframe(node, parent_ids, store)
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
    input_df = _read_parent_dataframe(node, parent_ids, store)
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
    )
    return (summary, dossier)


def execute_graph(
    graph: GraphDefinition,
    brand_theme: BrandTheme | None = None,
    runs_dir: Path | None = None,
    run_id: str | None = None,
) -> RunFlowResponse:
    """Executa um grafo fiscal em ordem topológica determinística e persiste no DuckDB."""
    ordered_nodes, parents_map = topological_sort_graph(graph)
    execution_order = [node.id for node in ordered_nodes]

    resolved_run_id = run_id or f"run_{uuid.uuid4().hex[:12]}"
    executed_at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    db_dir = ensure_runs_dir(runs_dir)
    db_path = db_dir / f"{resolved_run_id}.duckdb"

    summaries: dict[str, NodeExecutionSummary] = {}
    dossier_result: DossierResult | None = None

    with DuckDBAuditStore(db_path) as store:
        store.save_run_metadata(resolved_run_id, executed_at, graph, execution_order)

        for node in ordered_nodes:
            parent_ids = parents_map[node.id]
            if node.type == "ingest_nfe_xml":
                summary = _execute_ingest_nfe(node, store)
            elif node.type == "ingest_sped":
                summary = _execute_ingest_sped(node, store)
            elif node.type == "audit_filter":
                summary = _execute_audit_filter(node, parent_ids, store)
            elif node.type == "legal_rule_apply":
                summary = _execute_legal_rule_apply(node, parent_ids, store)
            elif node.type == "group_aggregate":
                summary = _execute_group_aggregate(node, parent_ids, store)
            elif node.type == "sql_transform":
                summary = _execute_sql_transform(node, parent_ids, store)
            elif node.type == "export_csv":
                summary = _execute_export_csv(node, parent_ids, store)
            elif node.type == "dossier_export":
                summary, dossier_result = _execute_dossier_export(
                    node=node,
                    parent_ids=parent_ids,
                    run_id=resolved_run_id,
                    graph=graph,
                    execution_order=execution_order,
                    summaries=summaries,
                    store=store,
                    brand_theme=brand_theme,
                )
            elif node.type == "note":
                summary = NodeExecutionSummary(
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
            else:
                raise GraphValidationError(f"Tipo de nó desconhecido: '{node.type}'.")

            summaries[node.id] = summary
            store.save_node_summary(summary)

    return RunFlowResponse(
        run_id=resolved_run_id,
        executed_at=executed_at,
        graph_id=graph.graph_id,
        graph_name=graph.name,
        execution_order=execution_order,
        nodes=summaries,
        dossier=dossier_result,
    )


def build_default_example_graph() -> GraphDefinition:
    """Constrói o fluxo didático pré-carregado no MVP v0.1 para demonstração em < 1 minuto."""
    return GraphDefinition(
        graph_id="fluxo_revisao_icms_v01",
        name="Revisão Didática de ICMS em NF-e de Saída",
        description=(
            "Fluxo de exemplo pronto para demonstrar Data Quality Fiscal na entrada, "
            "Trilha de Exclusões auditável, aplicação de pacote YAML com base legal e "
            "compilação do Dossiê Didático."
        ),
        company_profile=CompanyProfile(
            razao_social="Indústria & Distribuição Paulista Exemplo Ltda",
            cnpj="12.345.678/0001-95",
            uf_sede="SP",
            ramo_atividade="industria",
            regime_tributario="lucro_real",
            caracteristicas=[
                "usa_materiais_intermediarios",
                "opera_interestadual",
                "possui_frete_insumos",
                "consome_energia_eletrica_producao",
            ],
        ),
        nodes=[
            NodeDefinition(
                id="ingestao_nfe",
                type="ingest_nfe_xml",
                label="Importar XML NF-e",
                descricao_simples=(
                    "Lê o lote de XMLs de NF-e, normaliza cabeçalho e itens em Polars e "
                    "executa o check-up automático de integridade (duplicidades, canceladas, "
                    "divergência de totais e lacunas de sequência)."
                ),
                base_legal=LegalCitation(
                    dispositivo_legal="Ajuste SINIEF nº 07/2005 (NF-e) — Leiaute XML SEFAZ",
                    vigencia_inicio="2005-10-05",
                    fonte="CONFAZ / Portal NF-e",
                ),
                config={"source_dir": "fixtures/nfe"},
                position=NodePosition(x=50, y=130),
            ),
            NodeDefinition(
                id="filtro_vendas_autorizadas",
                type="audit_filter",
                label="Filtro Vendas Autorizadas",
                descricao_simples=(
                    "Mantém apenas notas fiscais com status AUTORIZADA e CFOP de venda de "
                    "mercadoria (5102 interna ou 6102 interestadual). Notas canceladas e "
                    "remessas seguem para a Trilha de Exclusões com motivo explícito."
                ),
                base_legal=LegalCitation(
                    dispositivo_legal=(
                        "Convênio S/Nº de 1970 (Tabela CFOP) e Ajuste SINIEF nº 07/2005"
                    ),
                    vigencia_inicio="1970-12-15",
                    fonte="CONFAZ",
                ),
                config={
                    "conditions": [
                        {
                            "campo": "status_nfe",
                            "operador": "eq",
                            "valor": "AUTORIZADA",
                            "motivo_exclusao": (
                                "NF-e não autorizada (cancelada ou denegada na SEFAZ)"
                            ),
                        },
                        {
                            "campo": "cfop",
                            "operador": "in",
                            "valor": ["5102", "6102"],
                            "motivo_exclusao": (
                                "CFOP fora do escopo de vendas tributadas (exigido: 5102 ou 6102)"
                            ),
                        },
                    ]
                },
                position=NodePosition(x=300, y=130),
            ),
            NodeDefinition(
                id="regra_icms_aliquotas",
                type="legal_rule_apply",
                label="Conferência ICMS (YAML)",
                descricao_simples=(
                    "Aplica as regras declarativas do pacote exemplo_revisao_icms.yaml em "
                    "DuckDB para comparar o ICMS destacado em cada item com a alíquota legal "
                    "esperada por UF de origem/destino e CFOP."
                ),
                base_legal=LegalCitation(
                    dispositivo_legal=(
                        "RICMS/SP art. 52, I e Resolução do Senado Federal nº 22/1989"
                    ),
                    vigencia_inicio="2000-11-30",
                    fonte="rules_packs/exemplo_revisao_icms.yaml",
                ),
                config={"rule_pack": "exemplo_revisao_icms"},
                position=NodePosition(x=550, y=130),
            ),
            NodeDefinition(
                id="dossie_auditoria",
                type="dossier_export",
                label="Dossiê e Memória",
                descricao_simples=(
                    "Compila o passo a passo da revisão tributária, achados de Data Quality, "
                    "Trilha de Exclusões e memória de cálculo linha a linha em HTML e Markdown."
                ),
                base_legal=LegalCitation(
                    dispositivo_legal=(
                        "Documentação determinística de auditoria interna (CTN art. 195)"
                    ),
                    vigencia_inicio="1966-10-25",
                    fonte="Fiscow Reporting Engine",
                ),
                config={"title": "Dossiê de Revisão de ICMS — Saídas NF-e"},
                position=NodePosition(x=800, y=130),
            ),
        ],
        edges=[
            EdgeDefinition(id="e1", source="ingestao_nfe", target="filtro_vendas_autorizadas"),
            EdgeDefinition(
                id="e2", source="filtro_vendas_autorizadas", target="regra_icms_aliquotas"
            ),
            EdgeDefinition(id="e3", source="regra_icms_aliquotas", target="dossie_auditoria"),
        ],
    )
