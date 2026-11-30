"""Registro das ferramentas genéricas: validação + aplicação, em um só lugar (Spec 0009).

O executor usa ``run_tool`` para todas elas, com o mesmo comportamento:
lê a entrada → valida a configuração (mensagens claras) → aplica → grava resultado e excluídos.
O painel do Estúdio usa ``validate_tool`` para mostrar os mesmos erros antes de executar.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import polars as pl

from app.engine.tools.formula import apply_formulas, validate_formulas
from app.engine.tools.preparo import (
    apply_cleaning,
    apply_rank,
    apply_select,
    apply_sort,
    validate_aggregations,
    validate_cleaning,
    validate_rank,
    validate_select,
    validate_sort,
)

Schema = dict[str, pl.DataType]
Validator = Callable[[dict[str, Any], Schema], list[str]]
Applier = Callable[
    [pl.DataFrame, dict[str, Any]], "pl.DataFrame | tuple[pl.DataFrame, pl.DataFrame]"
]

OPERADORES_POR_TIPO: dict[str, set[str]] = {
    "texto": {
        "eq",
        "neq",
        "in",
        "not_in",
        "contains",
        "is_null",
        "not_null",
        "gt",
        "gte",
        "lt",
        "lte",
    },
    "numero": {"eq", "neq", "in", "not_in", "gt", "gte", "lt", "lte", "is_null", "not_null"},
    "data": {"eq", "neq", "gt", "gte", "lt", "lte", "is_null", "not_null"},
    "logico": {"eq", "neq", "is_null", "not_null"},
}


def _familia(dtype: pl.DataType) -> str:
    if dtype == pl.Boolean:
        return "logico"
    if dtype.is_numeric():
        return "numero"
    if dtype in (pl.Date,) or isinstance(dtype, pl.Datetime):
        return "data"
    return "texto"


def validate_filter(config: dict[str, Any], schema: Schema) -> list[str]:
    erros = []
    conds = config.get("conditions") or []
    if config.get("logica", "e") not in {"e", "ou"}:
        erros.append("Combine as condições com E ou OU.")
    for i, c in enumerate(conds, start=1):
        campo = str(c.get("campo") or "")
        op = str(c.get("operador") or "")
        if campo not in schema:
            erros.append(
                f"Condição {i}: a coluna '{campo or '(vazia)'}' não existe nos dados de entrada."
            )
            continue
        familia = _familia(schema[campo])
        if op not in OPERADORES_POR_TIPO[familia]:
            erros.append(
                f"Condição {i}: o operador escolhido não vale para a coluna '{campo}' ({familia})."
            )
        if op not in {"is_null", "not_null"} and c.get("valor") in (None, "", []):
            erros.append(f"Condição {i}: informe o valor para comparar.")
    return erros


TOOLS: dict[str, tuple[Validator, Applier | None]] = {
    "formula": (validate_formulas, apply_formulas),
    "select_columns": (validate_select, apply_select),
    "sort_rows": (validate_sort, apply_sort),
    "rank_rows": (validate_rank, apply_rank),
    "data_cleaning": (validate_cleaning, apply_cleaning),
    # Ferramentas existentes ampliadas: só a validação mora aqui; a execução segue no executor
    "audit_filter": (validate_filter, None),
    "group_aggregate": (validate_aggregations, None),
}


def validate_tool(node_type: str, config: dict[str, Any], schema: Schema) -> list[str]:
    spec = TOOLS.get(node_type)
    return spec[0](config, schema) if spec else []


def apply_tool(
    node_type: str, df: pl.DataFrame, config: dict[str, Any]
) -> tuple[pl.DataFrame, pl.DataFrame | None]:
    applier = TOOLS[node_type][1]
    assert applier is not None
    out = applier(df, config)
    if isinstance(out, tuple):
        return out[0], out[1]
    return out, None
