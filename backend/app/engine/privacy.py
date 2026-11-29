"""Aplicação das regras de privacidade e normalização de saída sobre tabelas (Polars/DuckDB)."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal
from typing import Any

import polars as pl

from app.domain.privacy import PERSONAL_DOCUMENT_COLUMNS, mask_cpf


def mask_personal_columns(df: pl.DataFrame) -> pl.DataFrame:
    """Mascara colunas de CPF de um DataFrame (vetorizado, sem `map_elements`)."""
    targets = [col for col in df.columns if col in PERSONAL_DOCUMENT_COLUMNS]
    if not targets:
        return df
    exprs: list[pl.Expr] = []
    for col in targets:
        digits = pl.col(col).cast(pl.Utf8).str.replace_all(r"\D", "")
        exprs.append(
            pl.when(pl.col(col).is_null())
            .then(pl.lit(None, dtype=pl.Utf8))
            .when(pl.col(col).cast(pl.Utf8).str.strip_chars() == "")
            .then(pl.lit(""))
            .when(digits.str.len_chars() == 11)
            .then(
                pl.concat_str(
                    [
                        pl.lit("***."),
                        digits.str.slice(3, 3),
                        pl.lit("."),
                        digits.str.slice(6, 3),
                        pl.lit("-**"),
                    ]
                )
            )
            .otherwise(pl.lit("***"))
            .alias(col)
        )
    return df.with_columns(exprs)


def _display_value(value: Any) -> Any:
    # Decimal é exato no armazenamento; na API JSON trafega como número para exibição.
    if isinstance(value, Decimal):
        return float(value)
    return value


def to_display_row(
    columns: Sequence[str],
    row: Sequence[Any],
    reveal_personal: bool = False,
) -> dict[str, Any]:
    """Converte uma linha crua do DuckDB em dicionário pronto para a interface."""
    out: dict[str, Any] = {}
    for col, value in zip(columns, row, strict=False):
        if not reveal_personal and col in PERSONAL_DOCUMENT_COLUMNS:
            out[col] = mask_cpf(value)
        else:
            out[col] = _display_value(value)
    return out
