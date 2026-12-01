"""Raio-X pela API (Spec 0017): analisar → responder → executar → Sankey → itens → regra."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from tests.conftest import make_client
from tests.test_nfe_composicao import PIS_COFINS_01, _prod, _xml
from tests.test_raiox_fatias import _icms00


@pytest.fixture
def ambiente(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    import app.api.routes as routes
    import app.engine.raiox.fluxo as fluxo
    from app.engine import executor

    runs = tmp_path / "runs"
    runs.mkdir()
    monkeypatch.setattr(routes, "RUNS_DIR", runs)
    monkeypatch.setattr(executor, "ensure_runs_dir", lambda _=None: runs)
    monkeypatch.setattr(fluxo, "USER_DATA_ROOT", tmp_path / "dados")
    lote = tmp_path / "lote"
    lote.mkdir()
    venda = _prod("5102", "1000.00") + "<imposto>" + _icms00("5102", "1000.00", "16.00", "160.00")
    venda += PIS_COFINS_01 + "</imposto>"
    xml = _xml([venda], {"vProd": "1000.00", "vNF": "1000.00"}).replace(
        "<UF>MG</UF>", "<UF>SP</UF>"
    )
    (lote / "venda.xml").write_text(xml, encoding="utf-8")
    return lote


def test_full_raiox_journey(ambiente: Path) -> None:
    client = make_client()

    analise = client.post("/api/raiox/analisar", json={"source_dir": str(ambiente)}).json()
    assert analise["notas"] == 1
    assert analise["empresa_sugerida"] == "12345678000195"
    assert analise["regime_sugerido"] == "nao_cumulativo"  # PIS de 1,65% nas notas
    assert analise["perguntas"] == ["empresa", "regime"]  # emitente e cliente em 1 nota cada

    res = client.post(
        "/api/raiox",
        json={"source_dir": str(ambiente), "cnpj": "12345678000195", "regime": "nao_cumulativo"},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    run_id = body["run"]["run_id"]
    assert body["graph"]["raiox"] == {"cnpj": "12345678000195", "regime": "nao_cumulativo"}
    assert {n["id"] for n in body["graph"]["nodes"]} >= {"entrada", "pis", "cofins"}

    # Respostas guardadas: a segunda análise não pergunta o regime
    analise2 = client.post("/api/raiox/analisar", json={"source_dir": str(ambiente)}).json()
    assert "regime" not in analise2["perguntas"]
    assert analise2["respostas_salvas"]["regime"] == "nao_cumulativo"

    sankey = client.get(f"/api/runs/{run_id}/dinheiro", params={"agrupamento": "produto"}).json()
    nos = {n["id"]: n for n in sankey["nos"]}
    assert Decimal(nos["t:icms"]["valor"]) == Decimal("160.00")
    assert Decimal(sankey["resumo"]["a_regularizar"]) == Decimal("20.00")  # 18% − 16%
    regra = nos["t:icms"]["regras"][0]
    assert regra["rule_id"] == "ICMS_SP_INTERNA_18"

    esperado = client.get(
        f"/api/runs/{run_id}/dinheiro", params={"cenario": "esperado", "agrupamento": "produto"}
    ).json()
    assert {n["id"] for n in esperado["nos"]} == {n["id"] for n in sankey["nos"]}

    itens = client.get(f"/api/runs/{run_id}/dinheiro/itens", params={"no": "s:a_menos"}).json()
    assert itens["total"] == 1 and itens["itens"][0]["situacoes"] == ["a_menos"]

    filtrado = client.get(
        f"/api/runs/{run_id}/dinheiro", params={"filtros": "c_prod:P1", "agrupamento": "item"}
    ).json()
    assert Decimal(filtrado["resumo"]["total"]) == Decimal("1000.00")

    r = client.get(f"/api/runs/{run_id}/regras/{regra['pack_id']}/{regra['rule_id']}").json()
    assert r["regra"]["aliquota_esperada"] == 18.0 and r["mudou_depois"] is False

    assert client.get(f"/api/runs/{run_id}/regras/x/y").status_code == 404
    ruim = client.get(f"/api/runs/{run_id}/dinheiro", params={"filtros": "bad:1"})
    assert ruim.status_code == 400


def test_dont_know_regime_leaves_pis_cofins_waiting(ambiente: Path) -> None:
    client = make_client()
    res = client.post(
        "/api/raiox",
        json={"source_dir": str(ambiente), "cnpj": "12345678000195", "regime": "nao_sei"},
    ).json()
    sankey = client.get(f"/api/runs/{res['run']['run_id']}/dinheiro").json()
    assert "s:aguardando_regime" in {n["id"] for n in sankey["nos"]}


def test_respostas_endpoint_validates_cnpj(ambiente: Path) -> None:
    client = make_client()
    assert client.get("/api/empresas/123/respostas").status_code == 400
    ok = client.put(
        "/api/empresas/12ABC34501DE35/respostas",
        json={"cnpj": "12.ABC.345/01DE-35", "regime": "cumulativo"},
    )
    assert ok.status_code == 200 and ok.json()["cnpj"] == "12ABC34501DE35"
    assert client.get("/api/empresas/12ABC34501DE35/respostas").json()["regime"] == "cumulativo"


def test_dinheiro_from_sped_c170_with_guia_field(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ambiente: Path
) -> None:
    from app.domain.models import GraphDefinition
    from app.engine import sped_explorer
    from app.engine.executor import execute_graph

    monkeypatch.setattr(sped_explorer, "sped_db_dir", lambda: tmp_path / "sped")
    (tmp_path / "sped").mkdir()
    fixtures = Path(__file__).resolve().parent / "fixtures"
    fixture = fixtures / "sped" / "efd_contribuicoes_exemplo.txt"
    graph = GraphDefinition.model_validate(
        {
            "graph_id": "g",
            "name": "SPED",
            "nodes": [
                {"id": "sped", "type": "ingest_sped", "label": "SPED",
                 "config": {"source_path": str(fixture), "registro": "C170"}},
                {"id": "pis", "type": "legal_rule_apply", "label": "PIS",
                 "config": {"rule_pack": "pis_nao_cumulativo"}},
            ],
            "edges": [{"id": "e", "source": "sped", "target": "pis"}],
        }
    )  # fmt: skip
    run = execute_graph(graph)
    client = make_client()
    sankey = client.get(f"/api/runs/{run.run_id}/dinheiro").json()
    nos = {n["id"]: n for n in sankey["nos"]}
    assert nos["t:pis"]["campo_guia"] == {
        "sped": "efd_contribuicoes",
        "registro": "C170",
        "campo": "VL_PIS",
    }
    assert nos["c:mercadoria"]["campo_guia"]["campo"] == "VL_ITEM"
    assert Decimal(nos["t:pis"]["valor"]) == Decimal("89.00")  # 33 + 49,50 + 6,50
    assert "s:a_menos" in nos and "s:conforme" in nos  # item com 0,65% no Lucro Real
    assert Decimal(sankey["resumo"]["a_regularizar"]) == Decimal("10.00")

    comparar = client.get(f"/api/runs/{run.run_id}/dinheiro", params={"cenario": "comparar"}).json()
    faixa = next(f for f in comparar["faixas"] if f["destino"] == "s:a_menos")
    assert Decimal(faixa["valor"]) == max(
        Decimal(faixa["valor_declarado"]), Decimal(faixa["valor_esperado"])
    )
    assert Decimal(faixa["valor_esperado"]) - Decimal(faixa["valor_declarado"]) == Decimal("10.00")


def test_dossier_has_money_path_section(ambiente: Path) -> None:
    client = make_client()
    res = client.post(
        "/api/raiox",
        json={"source_dir": str(ambiente), "cnpj": "12345678000195", "regime": "nao_cumulativo"},
    ).json()
    run_id = res["run"]["run_id"]
    dossie = client.post(f"/api/runs/{run_id}/dossier", json={}).json()
    html = dossie["html"]
    assert "Caminho do dinheiro (Raio-X)" in html and "<svg" in html
    assert "Imposto a menos — exemplo" in html
    assert "Carta de Correção" in html  # orientação com a fonte
    assert "Caminho do Dinheiro (Raio-X)" in dossie["markdown"]
    so_graficos = client.post(
        f"/api/runs/{run_id}/dossier", json={"secoes": ["graficos"]}
    ).json()
    assert "Caminho do dinheiro" not in so_graficos["html"]
    orient = client.get("/api/raiox/orientacoes").json()
    assert {o["situacao"] for o in orient} >= {"a_menos", "a_mais"}
