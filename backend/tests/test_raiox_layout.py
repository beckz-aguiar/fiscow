"""Layout do Sankey do Raio-X (Spec 0017, T-011): fecha, é determinístico e não se sobrepõe."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from pathlib import Path

import polars as pl
import pytest

from app.engine.raiox.fatias import montar_fatias
from app.engine.raiox.layout import ALTURA, MAX_GRUPOS, SankeyLayout, calcular_layout
from tests.test_nfe_composicao import PIS_COFINS_01, _prod, _xml
from tests.test_raiox_fatias import _conf, _icms00

D = Decimal


def _lote(tmp_path: Path, n: int, divergente: bool = False) -> pl.DataFrame:
    from app.parsers.nfe_xml import parse_nfe_directory

    lote = tmp_path / "lote"
    lote.mkdir(parents=True, exist_ok=True)
    for i in range(n):
        valor = f"{(i + 1) * 100}.00"
        icms = f"{(i + 1) * 18 - (1 if divergente else 0)}.00"
        item = _prod("5102", valor) + "<imposto>" + _icms00("5102", valor, "18.00", icms)
        item += "<IPI><IPITrib><CST>50</CST><vBC>10.00</vBC><pIPI>10.00</pIPI><vIPI>1.00</vIPI>"
        item += "</IPITrib></IPI></imposto>"
        item = item.replace("<cProd>P1</cProd>", f"<cProd>P{i:02d}</cProd>")
        chave = f"35260312345678000195550010000{i:05d}1000040{i:03d}".ljust(44, "0")[:44]
        tot = {"vProd": valor, "vIPI": "1.00", "vNF": str(D(valor) + 1)}
        (lote / f"n{i:02d}.xml").write_text(_xml([item], tot, chave=chave), encoding="utf-8")
    return parse_nfe_directory(lote).approved_df.with_columns(pl.lit("SP").alias("uf_dest"))


def _fatias(tmp_path: Path, n: int = 3, divergente: bool = False) -> pl.DataFrame:
    itens = _lote(tmp_path, n, divergente)
    return montar_fatias(itens, [_conf(itens, "icms", "exemplo_revisao_icms", "icms")])[0]


def _por_coluna(lay: SankeyLayout) -> dict[int, Decimal]:
    tot: dict[int, Decimal] = defaultdict(Decimal)
    for no in lay.nos:
        tot[no.coluna] += no.valor
    return tot


def test_columns_close_and_links_match_nodes(tmp_path: Path) -> None:
    lay = calcular_layout(_fatias(tmp_path), "produto")
    col = _por_coluna(lay)
    assert col[0] == col[1] == lay.resumo.total == D("603.00")  # 100+200+300 + 3 de IPI
    # Coluna 2 = mercadoria + IPI (tudo segue); coluna 3 = só os tributos (ICMS e IPI)
    assert col[2] == D("603.00")
    assert col[3] == D("108.00") + D("3.00")
    saida: dict[str, Decimal] = defaultdict(Decimal)
    for f in lay.faixas:
        saida[f.origem] += f.valor
    for no in lay.nos:
        if no.coluna in (0, 1) and no.id in saida:
            assert saida[no.id] == no.valor, no.id


def test_geometry_has_no_overlap_and_fits(tmp_path: Path) -> None:
    lay = calcular_layout(_fatias(tmp_path, 5), "produto")
    por_coluna = defaultdict(list)
    for no in lay.nos:
        assert no.y >= 0 and no.y + no.altura <= ALTURA + 0.01
        por_coluna[no.coluna].append(no)
    for nos in por_coluna.values():
        nos.sort(key=lambda n: n.y)
        for a, b in zip(nos, nos[1:], strict=False):
            assert a.y + a.altura <= b.y + 0.01


def test_deterministic_and_stable_ids_between_scenarios(tmp_path: Path) -> None:
    fatias = _fatias(tmp_path, 4, divergente=True)
    a = calcular_layout(fatias, "operacao", "declarado")
    b = calcular_layout(fatias, "operacao", "declarado")
    assert a.model_dump_json() == b.model_dump_json()
    esp = calcular_layout(fatias, "operacao", "esperado")
    assert [n.id for n in a.nos] == [n.id for n in esp.nos]
    assert [f.id for f in a.faixas] == [f.id for f in esp.faixas]
    # ICMS destacado R$ 1 a menos por nota: a regularizar = 4; preço fixo
    assert a.resumo.a_regularizar == D("4.00")
    assert _por_coluna(a)[1] == _por_coluna(esp)[1]
    icms_a = next(n for n in a.nos if n.id == "t:icms")
    icms_e = next(n for n in esp.nos if n.id == "t:icms")
    assert icms_e.valor - icms_a.valor == D("4.00")
    assert icms_a.regras and icms_a.regras[0].rule_id == "ICMS_SP_INTERNA_18"


def test_many_groups_fold_into_outros(tmp_path: Path) -> None:
    lay = calcular_layout(_fatias(tmp_path, MAX_GRUPOS + 3), "produto")
    grupos = [n for n in lay.nos if n.coluna == 0]
    assert len(grupos) == MAX_GRUPOS
    outros = [n for n in grupos if n.tipo == "outros"]
    assert len(outros) == 1 and outros[0].rotulo == "Outros (4)"
    assert _por_coluna(lay)[0] == lay.resumo.total


@pytest.mark.parametrize("agrupamento", ["operacao", "produto", "ncm", "nota", "cliente", "uf_dest", "item"])  # noqa: E501
def test_every_grouping_closes(tmp_path: Path, agrupamento: str) -> None:
    lay = calcular_layout(_fatias(tmp_path), agrupamento)  # type: ignore[arg-type]
    assert _por_coluna(lay)[0] == lay.resumo.total
    assert all(n.filtro for n in lay.nos if n.coluna == 0)


def test_pis_cofins_band_and_informatives(tmp_path: Path) -> None:
    from app.parsers.nfe_xml import parse_nfe_directory

    lote = tmp_path / "pc"
    lote.mkdir()
    item = _prod("5102", "1000.00") + "<imposto>" + PIS_COFINS_01 + "</imposto>"
    (lote / "a.xml").write_text(_xml([item], {"vProd": "1000.00", "vNF": "1000.00"}), "utf-8")
    itens = parse_nfe_directory(lote).approved_df
    fatias, _ = montar_fatias(itens, [_conf(itens, "pis", "pis_nfe_nao_cumulativo", "pis")])
    lay = calcular_layout(fatias)
    sit = {n.id: n.valor for n in lay.nos if n.coluna == 3}
    assert sit == {"s:conforme": D("16.50"), "s:sem_regra": D("76.00")}


def test_compare_keeps_note_totals_and_widens_only_situation_links(tmp_path: Path) -> None:
    fatias = _fatias(tmp_path, 4, divergente=True)
    decl = calcular_layout(fatias, "operacao", "declarado")
    comp = calcular_layout(fatias, "operacao", "comparar")
    assert _por_coluna(comp)[0] == _por_coluna(decl)[0] == comp.resumo.total  # total não muda
    assert _por_coluna(comp)[1] == _por_coluna(decl)[1]
    for f in comp.faixas:
        if f.destino.startswith("s:"):
            assert f.valor == max(f.valor_declarado, f.valor_esperado)
        else:
            assert f.valor == f.valor_declarado
