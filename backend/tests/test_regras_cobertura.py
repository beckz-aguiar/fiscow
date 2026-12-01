"""Cobertura de regras da 0.3.1 (Spec 0018): ICMS interno das 27 UFs, 4% dos importados, IPI,
ICMS-ST, FCP e ISS. Dados fictícios."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import polars as pl
import pytest

from app.engine.conferencia import (
    CONFORME,
    DADOS_INSUFICIENTES,
    DIVERGENTE_A_MAIOR,
    DIVERGENTE_A_MENOR,
    apply_rule_pack,
)
from app.rules.loader import load_rule_pack

UFS = [
    "AC",
    "AL",
    "AM",
    "AP",
    "BA",
    "CE",
    "DF",
    "ES",
    "GO",
    "MA",
    "MG",
    "MS",
    "MT",
    "PA",
    "PB",
    "PE",
    "PI",
    "PR",
    "RJ",
    "RN",
    "RO",
    "RR",
    "RS",
    "SC",
    "SE",
    "SP",
    "TO",
]


def _df(**cols: Any) -> pl.DataFrame:
    base: dict[str, Any] = {"chave_nfe": "N1", "n_item": 1, "data_emissao": "2026-06-10"}
    base.update(cols)
    return pl.DataFrame([base])


def _uma(pack: str, **cols: Any) -> dict[str, Any]:
    res = apply_rule_pack(_df(**cols), load_rule_pack(pack))
    assert res.approved.height == 1, res.excluded
    return res.approved.row(0, named=True)


def test_todo_estado_tem_aliquota_interna_vigente_com_fonte() -> None:
    pack = load_rule_pack("icms_interno_uf")
    vigentes = {
        r.condicoes[0].valor: r
        for r in pack.regras
        if r.vigencia_inicio <= "2026-06-10" and (r.vigencia_fim or "9999") >= "2026-06-10"
    }
    assert sorted(vigentes) == sorted(UFS)
    for r in pack.regras:
        assert r.dispositivo_legal and r.fonte and r.vigencia_inicio
        assert 17.0 <= (r.aliquota_esperada or 0) <= 23.0


@pytest.mark.parametrize(
    ("uf", "data", "aliq", "regra"),
    [
        ("RJ", "2026-06-10", 20.0, "ICMS_INTERNA_RJ_20"),
        ("AL", "2026-03-15", 19.0, "ICMS_INTERNA_AL_19_ATE_2026"),
        ("AL", "2026-04-01", 20.5, "ICMS_INTERNA_AL_20_5"),
        ("SP", "2026-06-10", 18.0, "ICMS_INTERNA_SP_18"),
    ],
)
def test_icms_interno_pela_uf_e_pela_data(uf: str, data: str, aliq: float, regra: str) -> None:
    row = _uma(
        "icms_interno_uf",
        data_emissao=data,
        cfop="5102",
        uf_emit=uf,
        uf_dest=uf,
        v_bc_icms=Decimal("1000.00"),
        p_icms=aliq,
        v_icms=Decimal(str(aliq * 10)).quantize(Decimal("0.01")),
    )
    assert row["regra_id"] == regra and row["situacao_fiscal"] == CONFORME


def test_importado_paga_4_por_cento_e_origem_6_nao() -> None:
    comum = {"cfop": "6102", "uf_emit": "SP", "uf_dest": "BA", "v_bc_icms": Decimal("1000.00")}
    imp = _uma("icms_interestadual", orig="1", p_icms=7.0, v_icms=Decimal("70.00"), **comum)
    assert imp["regra_id"] == "ICMS_INTER_IMPORTADOS_4"
    assert imp["situacao_fiscal"] == DIVERGENTE_A_MAIOR  # destacou 7% onde a lei manda 4%
    sem_similar = _uma("icms_interestadual", orig="6", p_icms=7.0, v_icms=Decimal("70.00"), **comum)
    assert sem_similar["regra_id"] == "ICMS_INTER_SUL_SUDESTE_PARA_NNECO_ES_7"
    assert sem_similar["situacao_fiscal"] == CONFORME


def test_ipi_confere_base_vezes_aliquota_informada() -> None:
    ok = _uma("ipi_consistencia_nfe", v_bc_ipi=Decimal("500.00"), p_ipi=6.5, v_ipi=Decimal("32.50"))
    assert ok["situacao_fiscal"] == CONFORME
    errado = _uma(
        "ipi_consistencia_nfe", v_bc_ipi=Decimal("500.00"), p_ipi=6.5, v_ipi=Decimal("30.00")
    )
    assert errado["situacao_fiscal"] == DIVERGENTE_A_MENOR


def test_icms_st_desconta_o_icms_proprio() -> None:
    # Base ST 1.380 × 18% = 248,40; menos ICMS próprio 120,00 = 128,40
    row = _uma(
        "icms_st_consistencia_nfe",
        v_bc_st=Decimal("1380.00"),
        p_icms_st=18.0,
        v_icms=Decimal("120.00"),
        v_icms_st=Decimal("128.40"),
    )
    assert row["valor_esperado"] == Decimal("128.40") and row["situacao_fiscal"] == CONFORME
    # Sem o ICMS próprio informado, o vazio não vira zero
    sem = _uma(
        "icms_st_consistencia_nfe",
        v_bc_st=Decimal("1380.00"),
        p_icms_st=18.0,
        v_icms=None,
        v_icms_st=Decimal("248.40"),
    )
    assert sem["situacao_fiscal"] == DADOS_INSUFICIENTES


def test_fcp_confere_base_vezes_percentual() -> None:
    row = _uma(
        "fcp_consistencia_nfe", v_bc_fcp=Decimal("1000.00"), p_fcp=2.0, v_fcp=Decimal("20.00")
    )
    assert row["situacao_fiscal"] == CONFORME


@pytest.mark.parametrize(
    ("aliq", "servico", "regra", "situacao"),
    [
        (1.0, "17.01", "ISS_ABAIXO_DO_MINIMO_2", DIVERGENTE_A_MENOR),
        (1.0, "07.02", "ISS_BASE_X_ALIQUOTA", CONFORME),  # exceção do art. 8º-A, § 1º
        (6.0, "17.01", "ISS_ACIMA_DO_MAXIMO_5", DIVERGENTE_A_MAIOR),
        (3.0, "17.01", "ISS_BASE_X_ALIQUOTA", CONFORME),
    ],
)
def test_iss_limites_da_lc_116(aliq: float, servico: str, regra: str, situacao: str) -> None:
    row = _uma(
        "iss_nfe",
        v_bc_issqn=Decimal("1000.00"),
        p_issqn=aliq,
        v_issqn=Decimal(str(aliq * 10)).quantize(Decimal("0.01")),
        c_list_serv=servico,
    )
    assert (row["regra_id"], row["situacao_fiscal"]) == (regra, situacao)


def test_leitor_da_nfe_traz_origem_fcp_e_iss_do_item() -> None:
    from defusedxml import ElementTree as DET

    from app.parsers.nfe_xml import _extract_item_values

    det = DET.fromstring(
        '<det xmlns="http://www.portalfiscal.inf.br/nfe" nItem="1">'
        "<prod><vProd>100.00</vProd></prod>"
        "<imposto><ICMS><ICMS00><orig>1</orig><CST>00</CST><vBC>100.00</vBC><pICMS>4.00</pICMS>"
        "<vICMS>4.00</vICMS><vBCFCP>100.00</vBCFCP><pFCP>2.00</pFCP><vFCP>2.00</vFCP></ICMS00></ICMS>"
        "<ISSQN><vBC>50.00</vBC><vAliq>3.00</vAliq><vISSQN>1.50</vISSQN><cMunFG>3550308</cMunFG>"
        "<cListServ>17.01</cListServ></ISSQN></imposto></det>"
    )
    v = _extract_item_values(det)
    assert v["orig"] == "1" and v["v_bc_fcp"] == Decimal("100.00") and v["p_fcp"] == 2.0
    assert (v["v_bc_issqn"], v["p_issqn"], v["v_issqn"]) == (Decimal("50.00"), 3.0, Decimal("1.50"))
    assert v["c_list_serv"] == "17.01" and v["c_mun_fg"] == "3550308"
    vazio = _extract_item_values(
        DET.fromstring('<det xmlns="http://www.portalfiscal.inf.br/nfe"/>')
    )
    assert vazio["orig"] is None and vazio["v_issqn"] is None  # ausente fica vazio, nunca zero
