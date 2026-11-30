"""Compilação de condições declarativas (Filtro e Conferir impostos) para expressões Polars."""

from __future__ import annotations

import polars as pl

from app.domain.models import FilterCondition
from app.engine.dag import GraphValidationError
from app.engine.tools.registry import coerce_filter_value


def build_condition_expr(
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
