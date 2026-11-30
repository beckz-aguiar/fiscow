"""Conferência de impostos honesta (Spec 0015): dado ausente, vigência e fonte obrigatória."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

import polars as pl
import pytest
from defusedxml import ElementTree as SafeET
from pydantic import ValidationError

from app.domain.models import LegalRule, LegalRulePack
from app.engine.conferencia import (
    CONFORME,
    DADOS_INSUFICIENTES,
    DIVERGENTE_A_MAIOR,
    REGRA_FORA_DA_VIGENCIA,
    REGRA_NAO_ENQUADRADA,
    apply_rule_pack,
    document_date_column,
)
from app.parsers.nfe_xml import _extract_icms_fields
from app.rules.loader import _bundled_packs, list_rule_packs, load_rule_pack

MONEY = pl.Decimal(precision=18, scale=2)


def _rule(**kw: Any) -> LegalRule:
    base: dict[str, Any] = {
        "rule_id": "R18",
        "titulo": "Interna 18%",
        "descricao_simples": "Teste",
        "dispositivo_legal": "Lei de teste, art. 1º",
        "vigencia_inicio": "2020-01-01",
        "fonte": "Diário oficial de teste",
        "condicoes": [{"campo": "cfop", "operador": "eq", "valor": "5102"}],
        "aliquota_esperada": 18.0,
    }
    base.update(kw)
    return LegalRule.model_validate(base)


def _pack(*rules: LegalRule) -> LegalRulePack:
    return LegalRulePack(
        pack_id="teste",
        nome="Pacote de teste",
        versao="1.0.0",
        tributo="ICMS",
        descricao="Teste",
        regras=list(rules),
    )


def _df(rows: list[dict[str, Any]]) -> pl.DataFrame:
    return pl.DataFrame(
        rows,
        schema={
            "chave_nfe": pl.String,
            "n_item": pl.Int64,
            "data_emissao": pl.String,
            "cfop": pl.String,
            "v_bc_icms": MONEY,
            "p_icms": pl.Float64,
            "v_icms": MONEY,
        },
    )


def _row(item: int, data: str | None, bc: str | None, icms: str | None) -> dict[str, Any]:
    return {
        "chave_nfe": "1" * 44,
        "n_item": item,
        "data_emissao": data,
        "cfop": "5102",
        "v_bc_icms": Decimal(bc) if bc is not None else None,
        "p_icms": 18.0,
        "v_icms": Decimal(icms) if icms is not None else None,
    }


# ---------------------------------------------------------------- dado ausente não vira zero


def test_missing_base_is_insufficient_data_not_zero() -> None:
    df = _df(
        [
            _row(1, "2025-03-10", "100.00", "18.00"),
            _row(2, "2025-03-10", None, "18.00"),  # sem base
            _row(3, "2025-03-10", "100.00", None),  # sem valor
        ]
    )
    result = apply_rule_pack(df, _pack(_rule()))
    situacao = dict(result.approved.select("n_item", "situacao_fiscal").iter_rows())
    assert situacao == {1: CONFORME, 2: DADOS_INSUFICIENTES, 3: DADOS_INSUFICIENTES}
    insuf = result.approved.filter(pl.col("situacao_fiscal") == DADOS_INSUFICIENTES)
    assert insuf["diferenca"].null_count() == insuf.height
    m = result.metrics
    assert (m["itens_conformes"], m["itens_divergentes"], m["itens_dados_insuficientes"]) == (
        1,
        0,
        2,
    )
    # Totais só com itens completos: destacado e esperado continuam comparáveis
    assert m["total_destacado"] == 18.0
    assert m["total_esperado"] == 18.0


def test_missing_rate_column_value_is_insufficient_data() -> None:
    df = _df([_row(1, "2025-03-10", "100.00", "18.00")]).with_columns(
        pl.lit(None, dtype=pl.Float64).alias("p_icms")
    )
    rule = _rule(aliquota_esperada=None, aliquota_do_campo="p_icms")
    result = apply_rule_pack(df, _pack(rule))
    assert result.approved["situacao_fiscal"].to_list() == [DADOS_INSUFICIENTES]


def test_divergence_still_detected() -> None:
    df = _df([_row(1, "2025-03-10", "100.00", "20.00")])
    result = apply_rule_pack(df, _pack(_rule()))
    assert result.approved["situacao_fiscal"].to_list() == [DIVERGENTE_A_MAIOR]
    assert result.approved["diferenca"].to_list() == [Decimal("2.00")]


# ---------------------------------------------------------------- vigência aplicada


def test_vigencia_boundaries_are_inclusive_and_outside_goes_to_excluded() -> None:
    rule = _rule(vigencia_inicio="2020-01-01", vigencia_fim="2026-12-31")
    df = _df(
        [
            _row(1, "2019-12-31", "100.00", "18.00"),  # antes do início
            _row(2, "2020-01-01", "100.00", "18.00"),  # primeiro dia
            _row(3, "2026-12-31", "100.00", "18.00"),  # último dia
            _row(4, "2027-01-05", "100.00", "18.00"),  # depois do fim
        ]
    )
    result = apply_rule_pack(df, _pack(rule))
    assert sorted(result.approved["n_item"].to_list()) == [2, 3]
    excl = result.excluded.sort("n_item")
    assert excl["n_item"].to_list() == [1, 4]
    assert set(excl["regra_id"].to_list()) == {REGRA_FORA_DA_VIGENCIA}
    motivo = excl.filter(pl.col("n_item") == 4)["motivo_exclusao"].item()
    assert "R18" in motivo and "31/12/2026" in motivo and "05/01/2027" in motivo
    assert result.metrics["itens_fora_vigencia"] == 2
    assert result.metrics["itens_nao_enquadrados"] == 0
    assert result.metrics["coluna_data_vigencia"] == "data_emissao"


def test_row_outside_first_rule_falls_through_to_next_rule_in_force() -> None:
    antiga = _rule(rule_id="ANTIGA_17", aliquota_esperada=17.0, vigencia_fim="2022-12-31")
    nova = _rule(rule_id="NOVA_18", vigencia_inicio="2023-01-01")
    df = _df(
        [
            _row(1, "2022-06-01", "100.00", "17.00"),
            _row(2, "2024-06-01", "100.00", "18.00"),
        ]
    )
    result = apply_rule_pack(df, _pack(antiga, nova))
    regras = dict(result.approved.select("n_item", "regra_id").iter_rows())
    assert regras == {1: "ANTIGA_17", 2: "NOVA_18"}
    assert set(result.approved["situacao_fiscal"].to_list()) == {CONFORME}
    assert result.excluded.height == 0


def test_unknown_date_is_applied_but_reported_as_not_verified() -> None:
    df = _df([_row(1, None, "100.00", "18.00"), _row(2, "", "100.00", "18.00")])
    result = apply_rule_pack(df, _pack(_rule(vigencia_fim="2026-12-31")))
    assert result.approved.height == 2
    assert result.metrics["itens_vigencia_nao_verificada"] == 2


def test_without_date_column_vigencia_is_not_verified() -> None:
    df = _df([_row(1, "2030-01-01", "100.00", "18.00")]).drop("data_emissao")
    result = apply_rule_pack(df, _pack(_rule(vigencia_fim="2026-12-31")))
    assert result.approved.height == 1
    assert result.metrics["coluna_data_vigencia"] is None
    assert result.metrics["itens_vigencia_nao_verificada"] == 1


def test_unmatched_rows_keep_their_own_reason() -> None:
    df = _df([_row(1, "2025-01-01", "100.00", "18.00")]).with_columns(pl.lit("6102").alias("cfop"))
    result = apply_rule_pack(df, _pack(_rule()))
    assert result.excluded["regra_id"].to_list() == [REGRA_NAO_ENQUADRADA]
    assert result.metrics["itens_nao_enquadrados"] == 1


def test_sped_parent_document_date_is_recognized() -> None:
    assert document_date_column(["linha", "VL_BC_PIS", "c100_DT_DOC"]) == "c100_DT_DOC"
    assert document_date_column(["data_emissao", "c100_DT_DOC"]) == "data_emissao"
    assert document_date_column(["linha", "VL_BC_PIS"]) is None


# ---------------------------------------------------------------- modelo e pacotes


def test_rule_dates_must_be_iso_and_ordered() -> None:
    with pytest.raises(ValidationError, match="AAAA-MM-DD"):
        _rule(vigencia_inicio="01/01/2020")
    with pytest.raises(ValidationError, match="anterior"):
        _rule(vigencia_inicio="2020-01-01", vigencia_fim="2019-12-31")


def test_bundled_pack_without_fonte_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "sem_fonte.yaml").write_text(
        """
pack_id: sem_fonte
nome: "Sem fonte"
versao: "1.0.0"
tributo: "ICMS"
descricao: "Teste"
regras:
  - rule_id: "R1"
    titulo: "R1"
    descricao_simples: "R1"
    dispositivo_legal: "Lei X"
    vigencia_inicio: "2020-01-01"
    aliquota_esperada: 18
""",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="sem fonte"):
        load_rule_pack("sem_fonte", base_dir=tmp_path)
    with pytest.raises(ValueError, match="sem fonte"):
        _bundled_packs(tmp_path)


def test_every_shipped_rule_has_legal_basis_vigencia_and_fonte() -> None:
    packs = list_rule_packs()
    assert packs
    for pack in packs:
        for rule in pack.regras:
            assert rule.dispositivo_legal.strip(), (pack.pack_id, rule.rule_id)
            assert rule.vigencia_inicio, (pack.pack_id, rule.rule_id)
            assert (rule.fonte or "").strip(), (pack.pack_id, rule.rule_id)


@pytest.mark.parametrize(
    "pack_id",
    ["pis_cumulativo", "pis_nao_cumulativo", "cofins_cumulativo", "cofins_nao_cumulativo"],
)
def test_pis_cofins_end_with_cbs_transition(pack_id: str) -> None:
    pack = load_rule_pack(pack_id)
    assert {r.vigencia_fim for r in pack.regras} == {"2026-12-31"}


# ---------------------------------------------------------------- parser NF-e


def test_nfe_icms_missing_tags_are_null_not_zero() -> None:
    imposto = SafeET.fromstring(
        "<imposto><ICMS><ICMS40><orig>0</orig><CST>40</CST></ICMS40></ICMS></imposto>"
    )
    cst, v_bc, p_icms, v_icms = _extract_icms_fields(imposto)
    assert cst == "40"
    assert (v_bc, p_icms, v_icms) == (None, None, None)

    imposto = SafeET.fromstring(
        "<imposto><ICMS><ICMS00><CST>00</CST><vBC>100.00</vBC><pICMS>18.00</pICMS>"
        "<vICMS>18.00</vICMS></ICMS00></ICMS></imposto>"
    )
    assert _extract_icms_fields(imposto)[1:] == (Decimal("100.00"), 18.0, Decimal("18.00"))


# ---------------------------------------------------------------- Dossiê


def test_dossier_shows_missing_values_as_dash_and_counts_untested() -> None:
    from app.reporting.dossier import SITUACAO_LABEL, _fmt_brl, _fmt_pct, _nao_conferidos_md

    assert _fmt_brl(None) == "—"
    assert _fmt_pct(None) == "—"
    assert _fmt_brl(Decimal("0")) == "R$ 0,00"
    assert SITUACAO_LABEL[DADOS_INSUFICIENTES] == "Dados insuficientes"
    linhas = _nao_conferidos_md({"itens_dados_insuficientes": 2, "itens_fora_vigencia": 1})
    assert len(linhas) == 2
    assert _nao_conferidos_md({}) == []
