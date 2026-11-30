"""Executor DAG determinístico dos 4 nós do MVP v0.1 (Polars + DuckDB)."""

from __future__ import annotations

import hashlib
import time
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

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
    LegalRulePack,
    NodeDefinition,
    NodeExecutionSummary,
    NodePosition,
    RunFlowResponse,
)
from app.engine.dag import GraphValidationError, topological_sort_graph
from app.engine.datalake import publish_dataframe_to_lake, validate_readonly_sql
from app.engine.route import build_route
from app.engine.sped_explorer import SpedExplorer, open_sped_file
from app.engine.sql_sandbox import query_to_polars
from app.engine.store import DuckDBAuditStore
from app.engine.tools.preparo import aggregation_exprs
from app.engine.tools.registry import apply_tool, coerce_filter_value, validate_tool
from app.parsers.nfe_xml import parse_nfe_directory
from app.parsers.sqlite_source import read_sqlite_table
from app.reporting.dossier import compile_dossier
from app.rules.loader import load_rule_pack


def _build_condition_expr(
    condition: FilterCondition,
    available_columns: list[str],
    schema: pl.Schema | None = None,
) -> pl.Expr:
    """Compila uma FilterCondition declarativa para expressão Polars (sem SQL/eval arbitrário).

    Com ``schema`` (Filtro, Spec 0009), o valor digitado é convertido para o tipo da coluna.
    """
    col_name = condition.campo
    if col_name not in available_columns:
        raise GraphValidationError(
            f"Campo '{col_name}' referenciado no filtro não existe nos dados de entrada."
        )

    col = pl.col(col_name)
    op = condition.operador
    val = condition.valor
    if schema is not None and op not in {"contains", "is_null", "not_null"}:
        try:
            val = coerce_filter_value(val, schema[col_name])
        except ValueError as exc:
            raise GraphValidationError(f"Filtro, coluna '{col_name}': {exc}") from exc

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
            f"A ferramenta '{node.label}' precisa de uma etapa anterior ligada a ela."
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
            "lote_sha256": _lote_sha256(directory),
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


def _execute_audit_filter(
    node: NodeDefinition,
    parent_ids: list[str],
    store: DuckDBAuditStore,
) -> NodeExecutionSummary:
    start = time.perf_counter()
    input_df = _read_parent_dataframe(node, parent_ids, store)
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


def _to_money(expr: pl.Expr) -> pl.Expr:
    return expr.cast(pl.Decimal(precision=18, scale=2), strict=False).fill_null(Decimal("0"))


_RULE_OUTPUT_SCHEMA: dict[str, pl.DataType] = {
    "regra_id": pl.String(),
    "regra_titulo": pl.String(),
    "dispositivo_legal": pl.String(),
    "tributo": pl.String(),
    "base_calculo": pl.Decimal(precision=18, scale=2),
    "aliquota_aplicada": pl.Float64(),
    "aliquota_esperada": pl.Float64(),
    "valor_destacado": pl.Decimal(precision=18, scale=2),
    "valor_esperado": pl.Decimal(precision=18, scale=2),
    "diferenca": pl.Decimal(precision=18, scale=2),
    "situacao_fiscal": pl.String(),
}


def _rule_frame(matched: pl.DataFrame, rule: LegalRule, pack: LegalRulePack) -> pl.DataFrame:
    """Calcula, em Decimal exato, o valor esperado de uma regra sobre as linhas que ela pegou."""
    campo_base = rule.campo_base or pack.campo_base
    campo_valor = rule.campo_valor or pack.campo_valor
    campo_aliq = rule.campo_aliquota or pack.campo_aliquota
    for col in (campo_base, campo_valor):
        if col not in matched.columns:
            raise GraphValidationError(
                f"A regra '{rule.rule_id}' usa a coluna '{col}', que não existe nos dados "
                "de entrada. "
                "Confira se o pacote de conferência combina com a origem (NF-e ou SPED)."
            )
    if rule.aliquota_do_campo:
        if rule.aliquota_do_campo not in matched.columns:
            raise GraphValidationError(
                f"A regra '{rule.rule_id}' usa a alíquota da coluna '{rule.aliquota_do_campo}', "
                "que não existe nos dados de entrada."
            )
        aliq_expr = pl.col(rule.aliquota_do_campo).cast(pl.Float64, strict=False).fill_null(0.0)
    else:
        aliq_expr = pl.lit(float(rule.aliquota_esperada or 0.0))
    base = _to_money(pl.col(campo_base))
    # Fração da alíquota com 8 casas: base × fração arredondada em centavos (Constituição Art. I §5)
    fracao = (aliq_expr / 100.0).round(8).cast(pl.Decimal(precision=12, scale=8))
    esperado = (base * fracao).round(2).cast(pl.Decimal(precision=18, scale=2))
    destacado = _to_money(pl.col(campo_valor))
    diferenca = (destacado - esperado).cast(pl.Decimal(precision=18, scale=2))
    tolerancia = pl.lit(
        Decimal(str(rule.tolerancia_valor)), dtype=pl.Decimal(precision=18, scale=2)
    )
    aplicada = (
        pl.col(campo_aliq).cast(pl.Float64, strict=False)
        if campo_aliq and campo_aliq in matched.columns
        else pl.lit(None, dtype=pl.Float64)
    )
    return matched.with_columns(
        pl.lit(rule.rule_id).alias("regra_id"),
        pl.lit(rule.titulo).alias("regra_titulo"),
        pl.lit(rule.dispositivo_legal).alias("dispositivo_legal"),
        pl.lit(rule.tributo or pack.tributo).alias("tributo"),
        base.alias("base_calculo"),
        aplicada.alias("aliquota_aplicada"),
        aliq_expr.cast(pl.Float64).alias("aliquota_esperada"),
        destacado.alias("valor_destacado"),
        esperado.alias("valor_esperado"),
        diferenca.alias("diferenca"),
    ).with_columns(
        pl.when(pl.col("diferenca").abs() <= tolerancia)
        .then(pl.lit("CONFORME"))
        .when(pl.col("diferenca") > 0)
        .then(pl.lit("DIVERGENTE_A_MAIOR"))
        .otherwise(pl.lit("DIVERGENTE_A_MENOR"))
        .alias("situacao_fiscal")
    )


def _execute_legal_rule_apply(
    node: NodeDefinition,
    parent_ids: list[str],
    store: DuckDBAuditStore,
) -> NodeExecutionSummary:
    """Caixa "Conferir impostos": aplica um pacote editável de conferências (Spec 0004, H3).

    Regras são avaliadas na ordem do pacote; cada linha é conferida pela primeira regra cujas
    condições ela atende. Linhas sem regra aplicável vão para a Trilha de Exclusões.
    """
    start = time.perf_counter()
    input_df = _read_parent_dataframe(node, parent_ids, store)
    pack_ref = str(node.config.get("rule_pack", "exemplo_revisao_icms"))
    pack = load_rule_pack(pack_ref)
    excluded_schema: dict[str, pl.DataType] = {
        **dict(zip(input_df.columns, input_df.dtypes, strict=False)),
        "motivo_exclusao": pl.String(),
        "regra_id": pl.String(),
    }
    sort_cols = [c for c in ("chave_nfe", "n_item", "arquivo", "linha") if c in input_df.columns]

    remaining_df = input_df.with_row_index("_row_idx")
    frames: list[pl.DataFrame] = []
    applied_rules: list[LegalRule] = []
    for rule in pack.regras:
        if remaining_df.height == 0:
            break
        rule_expr: pl.Expr = pl.lit(True)
        for cond in rule.condicoes:
            rule_expr = rule_expr & _build_condition_expr(cond, remaining_df.columns).fill_null(
                False
            )
        matched = remaining_df.filter(rule_expr)
        if matched.height > 0:
            applied_rules.append(rule)
            frames.append(_rule_frame(matched, rule, pack))
            remaining_df = remaining_df.filter(~rule_expr)

    if frames:
        approved_df = pl.concat(frames, how="vertical_relaxed").sort("_row_idx").drop("_row_idx")
        if sort_cols:
            approved_df = approved_df.sort(sort_cols)
    else:
        approved_df = pl.DataFrame(
            schema={
                **dict(zip(input_df.columns, input_df.dtypes, strict=False)),
                **_RULE_OUTPUT_SCHEMA,
            }
        )

    if remaining_df.height > 0:
        excluded_df = remaining_df.drop("_row_idx").with_columns(
            pl.lit(f"Item não enquadrado em nenhuma regra vigente do pacote '{pack.nome}'").alias(
                "motivo_exclusao"
            ),
            pl.lit("UNMATCHED_LEGAL_RULE").alias("regra_id"),
        )
        if sort_cols:
            excluded_df = excluded_df.sort(sort_cols)
    else:
        excluded_df = pl.DataFrame(schema=excluded_schema)

    store.save_node_tables(node.id, approved_df, excluded_df)

    def _total(col: str) -> float:
        return round(float(approved_df[col].sum()), 2) if approved_df.height else 0.0

    conformes = (
        int(approved_df.filter(pl.col("situacao_fiscal") == "CONFORME").height)
        if approved_df.height
        else 0
    )
    tributos = (
        sorted(set(approved_df["tributo"].to_list())) if approved_df.height else [pack.tributo]
    )
    return NodeExecutionSummary(
        node_id=node.id,
        node_type=node.type,
        label=node.label,
        descricao_simples=node.descricao_simples,
        base_legal=node.base_legal,
        input_count=input_df.height,
        approved_count=approved_df.height,
        excluded_count=excluded_df.height,
        duration_ms=round((time.perf_counter() - start) * 1000, 2),
        metrics={
            "pack_id": pack.pack_id,
            "pack_nome": pack.nome,
            "pack_versao": pack.versao,
            "pack_origem": pack.origem,
            "tributo": ", ".join(tributos),
            "total_base": _total("base_calculo"),
            "total_destacado": _total("valor_destacado"),
            "total_esperado": _total("valor_esperado"),
            "total_diferenca": _total("diferenca"),
            "itens_conformes": conformes,
            "itens_divergentes": approved_df.height - conformes,
        },
        applied_rules=applied_rules or pack.regras,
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
    input_df = _read_parent_dataframe(node, parent_ids, store)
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
        secoes=[str(s) for s in node.config["secoes"]]
        if isinstance(node.config.get("secoes"), list)
        else None,
    )
    return (summary, dossier)


def _lote_sha256(directory: Path) -> str:
    """Hash determinístico do lote: SHA-256 dos hashes dos XMLs, em ordem de nome."""
    digest = hashlib.sha256()
    for xml in sorted(directory.glob("*.xml"), key=lambda p: p.name.lower()):
        digest.update(xml.name.encode("utf-8"))
        digest.update(hashlib.sha256(xml.read_bytes()).digest())
    return digest.hexdigest()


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
    input_df = _read_parent_dataframe(node, parent_ids, store)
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


def execute_graph(
    graph: GraphDefinition,
    brand_theme: BrandTheme | None = None,
    runs_dir: Path | None = None,
    run_id: str | None = None,
    lake_dir: str | None = None,
) -> RunFlowResponse:
    """Executa um grafo fiscal em ordem topológica determinística e persiste no DuckDB."""
    ordered_nodes, parents_map = topological_sort_graph(graph)
    # O Dossiê resume a análise inteira: roda por último (depois das tabelas tratadas),
    # desde que nenhuma caixa dependa dele. A ordem continua determinística.
    has_children = {edge.source for edge in graph.edges}
    final_nodes = [
        n for n in ordered_nodes if n.type == "dossier_export" and n.id not in has_children
    ]
    ordered_nodes = [n for n in ordered_nodes if n not in final_nodes] + final_nodes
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
            elif node.type == "ingest_database":
                summary = _execute_ingest_database(node, store)
            elif node.type == "audit_filter":
                summary = _execute_audit_filter(node, parent_ids, store)
            elif node.type == "legal_rule_apply":
                summary = _execute_legal_rule_apply(node, parent_ids, store)
            elif node.type in TOOL_METRICS:
                summary = _execute_tool(node, parent_ids, store)
            elif node.type == "group_aggregate":
                summary = _execute_group_aggregate(node, parent_ids, store)
            elif node.type == "sql_transform":
                summary = _execute_sql_transform(node, parent_ids, store)
            elif node.type == "lake_publish":
                summary = _execute_lake_publish(
                    node,
                    parent_ids,
                    store,
                    graph=graph,
                    run_id=resolved_run_id,
                    executed_at=executed_at,
                    execution_order=execution_order,
                    summaries=summaries,
                    lake_dir=lake_dir,
                )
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
                position=NodePosition(x=800, y=60),
            ),
            NodeDefinition(
                id="tabela_tratada",
                type="lake_publish",
                label="Tabela tratada no Lake",
                descricao_simples=(
                    "Grava os itens conferidos no Data Lake (Parquet) com a rota de tratamento: "
                    "de onde vieram os dados e o que foi feito em cada passo."
                ),
                config={
                    "table_name": "icms_saidas_conferido",
                    "descricao": "Itens de venda autorizados com ICMS conferido pela regra legal",
                },
                position=NodePosition(x=800, y=230),
            ),
        ],
        edges=[
            EdgeDefinition(id="e1", source="ingestao_nfe", target="filtro_vendas_autorizadas"),
            EdgeDefinition(
                id="e2", source="filtro_vendas_autorizadas", target="regra_icms_aliquotas"
            ),
            EdgeDefinition(id="e3", source="regra_icms_aliquotas", target="dossie_auditoria"),
            EdgeDefinition(id="e4", source="regra_icms_aliquotas", target="tabela_tratada"),
        ],
    )
