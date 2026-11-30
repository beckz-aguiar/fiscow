"""Proteção contra injeção de fórmulas em planilhas (CSV aberto no Excel/LibreOffice).

Um texto vindo de um XML ou SPED que comece com ``=``, ``+``, ``-``, ``@``, TAB ou CR pode ser
interpretado como fórmula ao abrir o CSV (ex.: ``=HYPERLINK(...)``). Seguindo a recomendação da
OWASP ("CSV Injection"), essas células recebem um apóstrofo no início: o Excel mostra o texto
como está, sem executar nada. Números legítimos em texto (``-12,50``, ``+55``) não são alterados.
Só colunas de texto são tocadas; colunas numéricas e datas saem intactas.
"""

from __future__ import annotations

import polars as pl

_FORMULA_START = r"^[=+\-@\t\r]"
_PLAIN_NUMBER = r"^[+-]?\d[\d.,]*$"


def neutralize_formulas(df: pl.DataFrame) -> pl.DataFrame:
    text_cols = [name for name, dtype in df.schema.items() if dtype == pl.String]
    if not text_cols:
        return df
    return df.with_columns(
        pl.when(pl.col(c).str.contains(_FORMULA_START) & ~pl.col(c).str.contains(_PLAIN_NUMBER))
        .then(pl.lit("'") + pl.col(c))
        .otherwise(pl.col(c))
        .alias(c)
        for c in text_cols
    )
