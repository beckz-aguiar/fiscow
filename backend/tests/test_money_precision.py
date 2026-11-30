"""Golden de precisão monetária (Spec 0001, T050 · Constituição Art. I §5)."""

from __future__ import annotations

from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal
from pathlib import Path

import polars as pl

from app.engine.executor import build_default_example_graph, execute_graph
from app.engine.store import DuckDBAuditStore
from app.parsers.nfe_xml import parse_nfe_directory

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "nfe"


def test_monetary_columns_are_exact_decimals() -> None:
    df = parse_nfe_directory(FIXTURES).approved_df
    for col in ("v_prod", "v_bc_icms", "v_icms", "v_prod_cabecalho", "v_nf_cabecalho"):
        assert df.schema[col] == pl.Decimal(precision=18, scale=2), col


def test_expected_icms_matches_decimal_reference(tmp_path: Path) -> None:
    result = execute_graph(build_default_example_graph(), runs_dir=tmp_path)
    with DuckDBAuditStore(tmp_path / f"{result.run_id}.duckdb") as store:
        df = store.read_node_table("regra_icms_aliquotas")

    assert df.height > 0
    for row in df.iter_rows(named=True):
        base = Decimal(row["v_bc_icms"])
        aliquota = Decimal(str(row["aliquota_esperada"])) / Decimal(100)
        raw = base * aliquota
        # DuckDB arredonda meio para cima; os dois modos coincidem quando não há empate exato
        expected_up = raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        expected_even = raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        assert row["valor_esperado"] in {expected_up, expected_even}
        assert row["diferenca"] == Decimal(row["v_icms"]) - row["valor_esperado"]
        assert row["base_calculo"] == Decimal(row["v_bc_icms"])


def test_sum_of_many_cents_has_no_float_drift() -> None:
    # 10 mil itens de R$ 0,10: em float a soma acumula erro; em Decimal fecha exato.
    values = [Decimal("0.10")] * 10_000
    df = pl.DataFrame({"v": values}, schema={"v": pl.Decimal(18, 2)})
    assert df["v"].sum() == Decimal("1000.00")
