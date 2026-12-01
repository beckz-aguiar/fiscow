"""Fatias de valor do Raio-X (Spec 0017, T-009). XMLs fictícios; valores conferidos à mão."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import polars as pl

from app.engine.conferencia import apply_rule_pack
from app.engine.raiox.fatias import Conferencia, montar_fatias
from app.parsers.nfe_xml import parse_nfe_directory
from app.rules.loader import load_rule_pack
from tests.test_nfe_composicao import PIS_COFINS_01, _prod, _xml

D = Decimal


def _lote(tmp_path: Path, notas: list[tuple[str, list[str], dict[str, str]]]) -> pl.DataFrame:
    lote = tmp_path / "lote"
    lote.mkdir(parents=True, exist_ok=True)
    for i, (nome, itens, tot) in enumerate(notas, start=1):
        chave = f"3526031234567800019555001000003{i:03d}1000030{i:03d}"[:44].ljust(44, "0")
        (lote / nome).write_text(_xml(itens, tot, chave=chave), encoding="utf-8")
    return parse_nfe_directory(lote).approved_df


def _conf(itens: pl.DataFrame, node_id: str, pack_id: str, comp: str) -> Conferencia:
    r = apply_rule_pack(itens, load_rule_pack(pack_id))
    return Conferencia(node_id, pack_id, comp, r.approved, r.excluded)


def _icms00(cfop: str, v: str, aliq: str, icms: str) -> str:
    return (
        f"<ICMS><ICMS00><orig>0</orig><CST>00</CST><vBC>{v}</vBC><pICMS>{aliq}</pICMS>"
        f"<vICMS>{icms}</vICMS></ICMS00></ICMS>"
    )


def _soma(df: pl.DataFrame, col: str = "valor_declarado", **filtros: str) -> Decimal:
    for k, v in filtros.items():
        df = df.filter(pl.col(k) == v)
    total = df[col].sum()
    return D(str(total)) if total is not None else D("0")


def test_simple_note_splits_price_into_taxes_inside_and_rest(tmp_path: Path) -> None:
    # SP → SP, CFOP 5102, ICMS 18% (regra do exemplo de SP), PIS 1,65%, COFINS 7,6%
    item = _prod("5102", "1000.00") + "<imposto>" + _icms00("5102", "1000.00", "18.00", "180.00")
    item += PIS_COFINS_01 + "</imposto>"
    itens = _lote(tmp_path, [("a.xml", [item], {"vProd": "1000.00", "vNF": "1000.00"})])
    itens = itens.with_columns(pl.lit("SP").alias("uf_dest"))  # venda interna
    confs = [
        _conf(itens, "icms", "exemplo_revisao_icms", "icms"),
        _conf(itens, "pis", "pis_nfe_nao_cumulativo", "pis"),
        _conf(itens, "cofins", "cofins_nfe_nao_cumulativo", "cofins"),
    ]
    fatias, resumo = montar_fatias(itens, confs)
    assert _soma(fatias, coluna2="t:icms") == D("180.00")
    assert _soma(fatias, coluna2="t:pis") == D("16.50")
    assert _soma(fatias, coluna2="t:cofins") == D("76.00")
    assert _soma(fatias, coluna2="t:sem_tributos") == D("727.50")
    assert _soma(fatias, coluna1="mercadoria") == D("1000.00")  # o Sankey fecha
    assert set(fatias.filter(pl.col("coluna2") == "t:icms")["situacao"]) == {"conforme"}
    icms = fatias.filter(pl.col("coluna2") == "t:icms").row(0, named=True)
    assert icms["regra_pack_id"] == "exemplo_revisao_icms"
    assert icms["regra_id"] == "ICMS_SP_INTERNA_18"
    assert resumo["itens"] == 1 and resumo["notas_fora"] == 0


def test_taxes_outside_and_additions_close_the_note_total(tmp_path: Path) -> None:
    item = _prod(
        "6102", "1000.00", "<vFrete>50.00</vFrete><vDesc>20.00</vDesc><vOutro>5.00</vOutro>"
    ) + (
        "<imposto><ICMS><ICMS10><orig>0</orig><CST>10</CST><vBC>1000.00</vBC><pICMS>12.00</pICMS>"
        "<vICMS>120.00</vICMS><vBCST>1300.00</vBCST><pICMSST>18.00</pICMSST>"
        "<vICMSST>114.00</vICMSST></ICMS10></ICMS>"
        "<IPI><IPITrib><CST>50</CST><vBC>1000.00</vBC><pIPI>10.00</pIPI><vIPI>100.00</vIPI>"
        "</IPITrib></IPI></imposto>"
    )
    tot = {"vProd": "1000.00", "vDesc": "20.00", "vST": "114.00", "vFrete": "50.00",
           "vOutro": "5.00", "vIPI": "100.00", "vNF": "1249.00"}  # fmt: skip
    itens = _lote(tmp_path, [("b.xml", [item], tot)])
    fatias, _ = montar_fatias(itens, [_conf(itens, "inter", "icms_interestadual", "icms")])
    nomes = ("mercadoria", "ipi", "icms_st", "frete", "outras")
    col1 = {k: _soma(fatias, coluna1=k) for k in nomes}
    assert col1 == {
        "mercadoria": D("980.00"),  # 1000 − 20 de desconto
        "ipi": D("100.00"),
        "icms_st": D("114.00"),
        "frete": D("50.00"),
        "outras": D("5.00"),
    }
    assert sum(col1.values()) == D("1249.00")  # = vNF: nada "não explicado"
    assert fatias.filter(pl.col("coluna1") == "nao_explicado").height == 0
    # IPI e ST não têm regra de conferência: aparecem como "sem regra"
    assert set(fatias.filter(pl.col("coluna2") == "t:ipi")["situacao"]) == {"sem_regra"}
    # ICMS interestadual 12% (Sul/Sudeste → SP? aqui SP → MG, regra geral) conferido
    assert set(fatias.filter(pl.col("coluna2") == "t:icms")["situacao"]) == {"conforme"}


def test_note_that_does_not_close_gets_unexplained_slice(tmp_path: Path) -> None:
    item = _prod("5102", "100.00") + "<imposto/>"
    itens = _lote(tmp_path, [("c.xml", [item], {"vProd": "100.00", "vNF": "130.00"})])
    fatias, _ = montar_fatias(itens, [])
    nao = fatias.filter(pl.col("coluna1") == "nao_explicado")
    assert nao.height == 1 and nao["n_item"].to_list() == [0]
    assert _soma(nao) == D("30.00")


def test_missing_data_no_rule_out_of_period_and_cancelled(tmp_path: Path) -> None:
    sem_dados = _prod("5102", "100.00") + (
        "<imposto><ICMS><ICMS00><orig>0</orig><CST>00</CST><pICMS>18.00</pICMS></ICMS00></ICMS>"
        "</imposto>"
    )
    itens = _lote(tmp_path, [("d.xml", [sem_dados], {"vProd": "100.00", "vNF": "100.00"})])
    itens = itens.with_columns(pl.lit("SP").alias("uf_dest"))
    fatias, resumo = montar_fatias(itens, [_conf(itens, "icms", "exemplo_revisao_icms", "icms")])
    assert fatias.filter(pl.col("coluna2") == "t:icms").height == 0  # vazio não vira faixa
    assert resumo["tributos_sem_valor"] == 1
    assert _soma(fatias, coluna2="t:sem_tributos") == D("100.00")

    # Regra fora da vigência (PIS em 2027) e componente sem etapa ("aguardando o regime")
    item = _prod("5102", "1000.00") + "<imposto>" + PIS_COFINS_01 + "</imposto>"
    itens = _lote(tmp_path / "x", [("e.xml", [item], {"vProd": "1000.00", "vNF": "1000.00"})])
    itens = itens.with_columns(pl.lit("2027-02-01").alias("data_emissao"))
    fatias, _ = montar_fatias(
        itens,
        [_conf(itens, "pis", "pis_nfe_nao_cumulativo", "pis")],
        sem_conferencia={"cofins": "aguardando_regime"},
    )
    assert set(fatias.filter(pl.col("coluna2") == "t:pis")["situacao"]) == {"fora_vigencia"}
    assert set(fatias.filter(pl.col("coluna2") == "t:cofins")["situacao"]) == {"aguardando_regime"}

    cancelada = itens.with_columns(pl.lit("CANCELADA").alias("status_nfe"))
    fatias, resumo = montar_fatias(cancelada, [])
    assert fatias.height == 0 and resumo["notas_fora"] == 1


def test_expected_scenario_keeps_the_price_fixed(tmp_path: Path) -> None:
    # ICMS destacado a menos (16% em vez de 18%): esperado 180, sobra sem tributos diminui
    item = _prod("5102", "1000.00") + "<imposto>" + _icms00("5102", "1000.00", "16.00", "160.00")
    item += "</imposto>"
    itens = _lote(tmp_path, [("f.xml", [item], {"vProd": "1000.00", "vNF": "1000.00"})])
    itens = itens.with_columns(pl.lit("SP").alias("uf_dest"))
    fatias, _ = montar_fatias(itens, [_conf(itens, "icms", "exemplo_revisao_icms", "icms")])
    icms = fatias.filter(pl.col("coluna2") == "t:icms").row(0, named=True)
    assert icms["situacao"] == "a_menos"
    assert (icms["valor_declarado"], icms["valor_esperado"]) == (D("160.00"), D("180.00"))
    resto = fatias.filter(pl.col("coluna2") == "t:sem_tributos").row(0, named=True)
    assert (resto["valor_declarado"], resto["valor_esperado"]) == (D("840.00"), D("820.00"))
    merc = fatias.filter(pl.col("coluna1") == "mercadoria")
    assert _soma(merc) == _soma(merc, "valor_esperado") == D("1000.00")  # preço fixo


def test_deterministic(tmp_path: Path) -> None:
    item = _prod("5102", "1000.00") + "<imposto>" + PIS_COFINS_01 + "</imposto>"
    itens = _lote(tmp_path, [("g.xml", [item], {"vProd": "1000.00", "vNF": "1000.00"})])
    confs = [_conf(itens, "pis", "pis_nfe_nao_cumulativo", "pis")]
    assert montar_fatias(itens, confs)[0].equals(montar_fatias(itens, confs)[0])
