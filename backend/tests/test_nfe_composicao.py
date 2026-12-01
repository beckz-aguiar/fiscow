"""Composição completa do valor da NF-e e regra W16-10 (Spec 0017, H10). XMLs fictícios."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from app.parsers.nfe_xml import parse_nfe_directory, parse_single_nfe_xml

NS = "http://www.portalfiscal.inf.br/nfe"


def _xml(
    itens: list[str],
    tot: dict[str, str],
    *,
    crt: str = "3",
    chave: str = "35260312345678000195550010000020011000020010",
    v_serv: str | None = None,
) -> str:
    tot_xml = "".join(f"<{k}>{v}</{k}>" for k, v in tot.items())
    issqn = f"<ISSQNtot><vServ>{v_serv}</vServ></ISSQNtot>" if v_serv else ""
    dets = "".join(f'<det nItem="{i}">{x}</det>' for i, x in enumerate(itens, start=1))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<nfeProc xmlns="{NS}" versao="4.00"><NFe><infNFe Id="NFe{chave}" versao="4.00">
<ide><serie>1</serie><nNF>2001</nNF><dhEmi>2026-03-10T10:00:00-03:00</dhEmi><tpNF>1</tpNF>
<finNFe>1</finNFe></ide>
<emit><CNPJ>12345678000195</CNPJ><xNome>EMPRESA FICTICIA</xNome><enderEmit><UF>SP</UF></enderEmit>
<CRT>{crt}</CRT></emit>
<dest><CNPJ>98765432000110</CNPJ><xNome>CLIENTE FICTICIO</xNome><enderDest><UF>MG</UF></enderDest>
</dest>{dets}<total><ICMSTot>{tot_xml}</ICMSTot>{issqn}</total></infNFe></NFe>
<protNFe versao="4.00"><infProt><chNFe>{chave}</chNFe><cStat>100</cStat></infProt></protNFe>
</nfeProc>"""


def _prod(cfop: str, v_prod: str, extra: str = "", veic: str = "") -> str:
    return (
        f"<prod><cProd>P1</cProd><xProd>Produto ficticio</xProd><NCM>84439933</NCM>"
        f"<CFOP>{cfop}</CFOP><vProd>{v_prod}</vProd>{extra}{veic}</prod>"
    )


PIS_COFINS_01 = (
    "<PIS><PISAliq><CST>01</CST><vBC>1000.00</vBC><pPIS>1.65</pPIS><vPIS>16.50</vPIS></PISAliq></PIS>"
    "<COFINS><COFINSAliq><CST>01</CST><vBC>1000.00</vBC><pCOFINS>7.60</pCOFINS>"
    "<vCOFINS>76.00</vCOFINS></COFINSAliq></COFINS>"
)

ITEM_COMPLETO = (
    _prod("6102", "1000.00", "<vFrete>50.00</vFrete><vSeg>10.00</vSeg><vDesc>20.00</vDesc>"
          "<vOutro>5.00</vOutro>")
    + "<imposto><ICMS><ICMS10><orig>0</orig><CST>10</CST><vBC>1000.00</vBC><pICMS>12.00</pICMS>"
    "<vICMS>120.00</vICMS><vBCST>1300.00</vBCST><pICMSST>18.00</pICMSST><vICMSST>114.00</vICMSST>"
    "<vFCPST>13.00</vFCPST></ICMS10></ICMS>"
    "<IPI><cEnq>999</cEnq><IPITrib><CST>50</CST><vBC>1000.00</vBC><pIPI>10.00</pIPI>"
    "<vIPI>100.00</vIPI></IPITrib></IPI>"
    + PIS_COFINS_01
    + "<ICMSUFDest><vICMSUFDest>40.00</vICMSUFDest><vICMSUFRemet>0.00</vICMSUFRemet>"
    "<vFCPUFDest>10.00</vFCPUFDest></ICMSUFDest>"
    "<IBSCBS><CST>000</CST><cClassTrib>000001</cClassTrib><gIBSCBS><vBC>1000.00</vBC>"
    "<gIBSUF><pIBSUF>0.10</pIBSUF><vIBSUF>1.00</vIBSUF></gIBSUF>"
    "<gIBSMun><pIBSMun>0.00</pIBSMun><vIBSMun>0.00</vIBSMun></gIBSMun>"
    "<gCBS><pCBS>0.90</pCBS><vCBS>9.00</vCBS></gCBS></gIBSCBS></IBSCBS>"
    "</imposto>"
)
TOT_COMPLETO = {
    "vProd": "1000.00", "vDesc": "20.00", "vST": "114.00", "vFCPST": "13.00",
    "vFrete": "50.00", "vSeg": "10.00", "vOutro": "5.00", "vIPI": "100.00",
}  # fmt: skip
# 1000 − 20 + 114 + 13 + 50 + 10 + 5 + 100 = 1272
VNF_COMPLETO = "1272.00"


def _write(tmp_path: Path, name: str, content: str) -> Path:
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def test_full_composition_is_extracted(tmp_path: Path) -> None:
    xml = _xml([ITEM_COMPLETO], {**TOT_COMPLETO, "vNF": VNF_COMPLETO})
    (row,) = parse_single_nfe_xml(_write(tmp_path, "n.xml", xml))
    esperado = {
        "crt": "3", "tp_nf": "1", "fin_nfe": "1",
        "v_desc": "20.00", "v_frete": "50.00", "v_seg": "10.00", "v_outro": "5.00",
        "v_icms": "120.00", "v_bc_st": "1300.00", "v_icms_st": "114.00", "v_fcp_st": "13.00",
        "v_bc_ipi": "1000.00", "v_ipi": "100.00",
        "v_bc_pis": "1000.00", "v_pis": "16.50", "v_bc_cofins": "1000.00", "v_cofins": "76.00",
        "v_icms_uf_dest": "40.00", "v_fcp_uf_dest": "10.00",
        "v_bc_ibs_cbs": "1000.00", "v_ibs_uf": "1.00", "v_cbs": "9.00",
    }  # fmt: skip
    for campo, valor in esperado.items():
        got = row[campo]
        assert (str(got) if isinstance(got, str) else got) == (
            valor if campo in {"crt", "tp_nf", "fin_nfe"} else Decimal(valor)
        ), campo
    assert row["cst_ipi"] == "50" and row["cst_pis"] == "01" and row["cst_cofins"] == "01"
    assert row["p_icms_st"] == 18.0 and row["p_pis"] == 1.65 and row["p_cbs"] == 0.9
    assert row["v_nf_w16_calculado"] == Decimal(VNF_COMPLETO)


def test_absent_groups_stay_empty_not_zero(tmp_path: Path) -> None:
    item = _prod("5102", "100.00") + (
        "<imposto><ICMS><ICMS40><orig>0</orig><CST>40</CST></ICMS40></ICMS>"
        "<PIS><PISNT><CST>04</CST></PISNT></PIS><COFINS><COFINSNT><CST>04</CST></COFINSNT></COFINS>"
        "</imposto>"
    )
    (row,) = parse_single_nfe_xml(
        _write(tmp_path, "n.xml", _xml([item], {"vProd": "100.00", "vNF": "100.00"}))
    )
    assert row["cst_pis"] == "04" and row["v_pis"] is None and row["v_bc_pis"] is None
    for campo in ("v_desc", "v_frete", "v_ipi", "v_icms_st", "v_ii", "v_cbs", "v_icms"):
        assert row[campo] is None, campo


def test_w16_deducts_desonerated_icms_only_when_indicated(tmp_path: Path) -> None:
    def item(ind: str) -> str:
        return _prod("5102", "1000.00") + (
            "<imposto><ICMS><ICMS40><orig>0</orig><CST>40</CST><vICMSDeson>180.00</vICMSDeson>"
            f"<motDesICMS>9</motDesICMS><indDeduzDeson>{ind}</indDeduzDeson></ICMS40></ICMS>"
            "</imposto>"
        )

    tot = {"vProd": "1000.00", "vICMSDeson": "180.00", "vNF": "820.00"}
    (deduz,) = parse_single_nfe_xml(_write(tmp_path, "a.xml", _xml([item("1")], tot)))
    assert deduz["v_nf_w16_calculado"] == Decimal("820.00")
    (nao,) = parse_single_nfe_xml(_write(tmp_path, "b.xml", _xml([item("0")], tot)))
    assert nao["v_nf_w16_calculado"] == Decimal("1000.00")


def test_w16_exceptions_import_vehicle_and_service(tmp_path: Path) -> None:
    imp = _prod("3102", "500.00") + "<imposto/>"
    (row,) = parse_single_nfe_xml(
        _write(tmp_path, "imp.xml", _xml([imp], {"vProd": "500.00", "vNF": "700.00"}))
    )
    assert row["v_nf_w16_calculado"] is None  # Exceção 2: importação

    veic = _prod("6102", "1000.00", veic="<veicProd><tpOp>2</tpOp></veicProd>") + "<imposto/>"
    tot = {"vProd": "1000.00", "vST": "50.00", "vNF": "1000.00"}
    (row,) = parse_single_nfe_xml(_write(tmp_path, "v.xml", _xml([veic], tot)))
    assert row["v_nf_w16_calculado"] == Decimal("1000.00")  # Exceção 1: não soma vST

    serv = _prod("5933", "0.00") + "<imposto/>"
    (row,) = parse_single_nfe_xml(
        _write(tmp_path, "s.xml", _xml([serv], {"vProd": "0.00", "vNF": "300.00"}, v_serv="300.00"))
    )
    assert row["v_nf_w16_calculado"] == Decimal("300.00")


def test_w16_adds_pis_cofins_st_only_when_flagged(tmp_path: Path) -> None:
    item = _prod("5102", "100.00") + (
        "<imposto><PISST><vBC>100.00</vBC><pPIS>1.65</pPIS><vPIS>1.65</vPIS>"
        "<indSomaPISST>1</indSomaPISST></PISST>"
        "<COFINSST><vBC>100.00</vBC><pCOFINS>7.60</pCOFINS><vCOFINS>7.60</vCOFINS>"
        "<indSomaCOFINSST>0</indSomaCOFINSST></COFINSST></imposto>"
    )
    (row,) = parse_single_nfe_xml(
        _write(tmp_path, "st.xml", _xml([item], {"vProd": "100.00", "vNF": "101.65"}))
    )
    assert row["v_pis_st"] == Decimal("1.65") and row["v_cofins_st"] == Decimal("7.60")
    assert row["v_nf_w16_calculado"] == Decimal("101.65")


@pytest.mark.parametrize("crt", ["1", "3", "4"])
def test_crt_is_read(tmp_path: Path, crt: str) -> None:
    item = _prod("5102", "10.00") + "<imposto/>"
    (row,) = parse_single_nfe_xml(
        _write(tmp_path, "c.xml", _xml([item], {"vProd": "10.00", "vNF": "10.00"}, crt=crt))
    )
    assert row["crt"] == crt


def test_total_that_does_not_close_is_a_warning(tmp_path: Path) -> None:
    lote = tmp_path / "lote"
    lote.mkdir()
    _write(lote, "ok.xml", _xml([ITEM_COMPLETO], {**TOT_COMPLETO, "vNF": VNF_COMPLETO}))
    _write(
        lote,
        "errada.xml",
        _xml(
            [ITEM_COMPLETO],
            {**TOT_COMPLETO, "vNF": "1172.00"},  # esqueceu o IPI
            chave="35260312345678000195550010000020021000020020",
        ),
    )
    out = parse_nfe_directory(lote)
    avisos = [i for i in out.data_quality.issues if i.codigo == "TOTAL_NF_NAO_FECHA"]
    assert len(avisos) == 1
    assert avisos[0].severidade == "warning"
    assert avisos[0].arquivo == "errada.xml"
    assert avisos[0].detalhes["diferenca"] == -100.0
    assert "W16-10" in avisos[0].detalhes["regra"]


# ---------------------------------------------------------------- T-006 PIS/COFINS na nota


@pytest.mark.parametrize(
    ("pack_id", "aliq", "esperado_ok"),
    [
        ("pis_nfe_nao_cumulativo", "1.65", "16.50"),
        ("pis_nfe_cumulativo", "0.65", "6.50"),
        ("cofins_nfe_nao_cumulativo", "7.60", "76.00"),
        ("cofins_nfe_cumulativo", "3.00", "30.00"),
    ],
)
def test_nfe_pis_cofins_packs(tmp_path: Path, pack_id: str, aliq: str, esperado_ok: str) -> None:
    from app.engine.conferencia import CONFORME, DIVERGENTE_A_MENOR, apply_rule_pack
    from app.rules.loader import load_rule_pack

    pack = load_rule_pack(pack_id)
    assert pack.regras[0].fonte and pack.regras[0].vigencia_fim == "2026-12-31"
    grupo = pack.tributo
    tv = "vPIS" if grupo == "PIS" else "vCOFINS"
    tp = "pPIS" if grupo == "PIS" else "pCOFINS"

    def item(cst: str, valor: str) -> str:
        return _prod("5102", "1000.00") + (
            f"<imposto><{grupo}><{grupo}Aliq><CST>{cst}</CST><vBC>1000.00</vBC>"
            f"<{tp}>{aliq}</{tp}><{tv}>{valor}</{tv}></{grupo}Aliq></{grupo}></imposto>"
        )

    lote = tmp_path / "lote"
    lote.mkdir()
    tot = {"vProd": "1000.00", "vNF": "1000.00"}
    _write(lote, "a.xml", _xml([item("01", esperado_ok)], tot))
    _write(
        lote,
        "b.xml",
        _xml([item("01", "1.00")], tot, chave="35260312345678000195550010000020021000020020"),
    )
    _write(  # CST 06 (alíquota zero): não se enquadra na regra de alíquota básica
        lote,
        "c.xml",
        _xml([item("06", "0.00")], tot, chave="35260312345678000195550010000020031000020030"),
    )
    df = parse_nfe_directory(lote).approved_df
    result = apply_rule_pack(df, pack)
    situacao = dict(result.approved.select("arquivo", "situacao_fiscal").iter_rows())
    assert situacao == {"a.xml": CONFORME, "b.xml": DIVERGENTE_A_MENOR}
    assert result.excluded["arquivo"].to_list() == ["c.xml"]


# ---------------------------------------------------------------- grupos de ICMS e CST 49


def test_icms20_reduction_icms60_and_pis_cst49(tmp_path: Path) -> None:
    icms20 = _prod("5102", "1000.00") + (
        "<imposto><ICMS><ICMS20><orig>0</orig><CST>20</CST><pRedBC>33.33</pRedBC>"
        "<vBC>666.70</vBC><pICMS>18.00</pICMS><vICMS>120.01</vICMS></ICMS20></ICMS>"
        "<PIS><PISOutr><CST>49</CST><vBC>0.00</vBC><pPIS>0.00</pPIS><vPIS>0.00</vPIS></PISOutr></PIS>"
        "</imposto>"
    )
    icms60 = _prod("5405", "500.00") + (
        "<imposto><ICMS><ICMS60><orig>0</orig><CST>60</CST><vBCSTRet>500.00</vBCSTRet>"
        "</ICMS60></ICMS></imposto>"
    )
    tot = {"vProd": "1500.00", "vNF": "1500.00"}
    a, b = parse_single_nfe_xml(_write(tmp_path, "g.xml", _xml([icms20, icms60], tot)))
    assert a["cst_icms"] == "20" and a["p_red_bc_icms"] == 33.33
    assert a["v_bc_icms"] == Decimal("666.70") and a["v_icms"] == Decimal("120.01")
    assert a["cst_pis"] == "49" and a["v_pis"] == Decimal("0.00")  # informado como zero ≠ ausente
    assert b["cst_icms"] == "60" and b["v_icms"] is None and b["v_icms_st"] is None
    assert a["v_nf_w16_calculado"] == Decimal("1500.00")
