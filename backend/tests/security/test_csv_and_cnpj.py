"""CSV sem injeção de fórmulas e CNPJ alfanumérico (Spec 0015)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import polars as pl
import pytest

from app.engine.csv_safety import neutralize_formulas
from app.rules.opportunities import _format_cnpj


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ('=HYPERLINK("http://x";"clique")', '\'=HYPERLINK("http://x";"clique")'),
        ("+SUM(A1:A2)", "'+SUM(A1:A2)"),
        ("-2+3", "'-2+3"),
        ("@SUM(A1)", "'@SUM(A1)"),
        ("\tcmd", "'\tcmd"),
        ("-12,50", "-12,50"),  # número em texto: intacto
        ("+5511", "+5511"),
        ("Parafuso M6", "Parafuso M6"),
        ("a=b", "a=b"),  # só o início importa
        (None, None),
    ],
)
def test_formula_like_text_is_neutralized(value: str | None, expected: str | None) -> None:
    df = pl.DataFrame({"x_prod": [value]}, schema={"x_prod": pl.String})
    assert neutralize_formulas(df)["x_prod"].to_list() == [expected]


def test_non_text_columns_are_untouched() -> None:
    df = pl.DataFrame(
        {
            "v": [Decimal("-1.00")],
            "n": [-5],
            "d": [date(2026, 1, 1)],
        },
        schema={"v": pl.Decimal(18, 2), "n": pl.Int64, "d": pl.Date},
    )
    assert neutralize_formulas(df).equals(df)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("12345678000195", "12.345.678/0001-95"),
        ("12.ABC.345/01DE-35", "12.ABC.345/01DE-35"),
        ("12abc34501de35", "12.ABC.345/01DE-35"),
        ("12ABC34501DEXX", "12ABC34501DEXX"),  # dígitos verificadores precisam ser números
        ("123", "123"),
    ],
)
def test_cnpj_numeric_and_alphanumeric(raw: str, expected: str) -> None:
    assert _format_cnpj(raw) == expected
