"""Entrada CSV (Spec 0024): separador e codificação detectados, tudo como texto."""

from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path

import pytest

from app.domain.models import GraphDefinition
from app.engine.dag import GraphValidationError
from app.engine.executor import execute_graph
from app.engine.route import build_route
from app.parsers.csv_source import descrever_csv, ler_csv
from tests.conftest import make_client

# Dados fictícios
VENDAS = (
    "CNPJ;CFOP;VL_ITEM;DESCR\n"
    "01234567000189;5102;1.234,56;Caneta azul\n"
    "01234567000189;6102;10,00;\n"
)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_ponto_e_virgula_utf8_tudo_texto_sem_perder_zeros(tmp_path: Path) -> None:
    arq = tmp_path / "vendas.csv"
    arq.write_text(VENDAS, encoding="utf-8")
    df, leitura = ler_csv(arq)
    assert df.columns == ["CNPJ", "CFOP", "VL_ITEM", "DESCR"]
    assert df["CNPJ"].to_list() == ["01234567000189", "01234567000189"]
    assert df["VL_ITEM"].to_list() == ["1.234,56", "10,00"]
    assert df["DESCR"].to_list() == ["Caneta azul", None]  # vazio fica nulo, nunca zero
    assert leitura.separador == "ponto e vírgula (;)" and leitura.codificacao == "UTF-8"
    assert leitura.arquivos == [("vendas.csv", _sha(arq))]


def test_bom_virgula_e_latin1(tmp_path: Path) -> None:
    com_bom = tmp_path / "bom.csv"
    com_bom.write_bytes(b"\xef\xbb\xbfNOME,UF\nJos\xc3\xa9,SP\n")
    df, leitura = ler_csv(com_bom)
    assert df.columns == ["NOME", "UF"] and df["NOME"].to_list() == ["José"]
    assert leitura.separador == "vírgula (,)"

    latin = tmp_path / "latin.csv"
    latin.write_bytes("DESCRIÇÃO;UF\nSabão;MG\n".encode("cp1252"))
    df, leitura = ler_csv(latin)
    assert df.columns == ["DESCRIÇÃO", "UF"] and df["DESCRIÇÃO"].to_list() == ["Sabão"]
    assert leitura.codificacao == "Windows-1252 (Latin-1)"
    with pytest.raises(ValueError, match="não está em UTF-8"):
        ler_csv(latin, codificacao="utf-8")


def test_separador_escolhido_e_cabecalhos_vazios_ou_repetidos(tmp_path: Path) -> None:
    arq = tmp_path / "t.csv"
    arq.write_text("A|A||B\n1|2|3|4\n", encoding="utf-8")
    df, _ = ler_csv(arq, separador="|")
    assert df.columns == ["A", "A_2", "coluna_3", "B"]
    tab = tmp_path / "tab.csv"
    tab.write_text("X\tY\n1\t2\n", encoding="utf-8")
    assert ler_csv(tab)[0].columns == ["X", "Y"]
    with pytest.raises(ValueError, match="não suportado"):
        ler_csv(arq, separador="#")


def test_pasta_vira_uma_tabela_em_ordem_e_colunas_unidas(tmp_path: Path) -> None:
    pasta = tmp_path / "csvs"
    (pasta / "sub").mkdir(parents=True)
    (pasta / "b.csv").write_text("CFOP;VALOR\n5102;1\n", encoding="utf-8")
    (pasta / "a.csv").write_text("CFOP;VALOR\n6102;2\n", encoding="utf-8")
    (pasta / "sub" / "c.csv").write_text("CFOP;UF\n1102;SP\n", encoding="utf-8")
    (pasta / "ignorar.txt").write_text("x", encoding="utf-8")
    df, leitura = ler_csv(pasta)
    assert df["CFOP"].to_list() == ["6102", "5102", "1102"]
    assert df["UF"].to_list() == [None, None, "SP"]
    assert [rel for rel, _ in leitura.arquivos] == ["a.csv", "b.csv", "sub/c.csv"]
    info = descrever_csv(pasta)
    assert info.tipo == "pasta" and info.arquivos == 3 and info.linhas == 3


def test_erros_explicados(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        ler_csv(tmp_path / "nada.csv")
    vazia = tmp_path / "vazia"
    vazia.mkdir()
    with pytest.raises(FileNotFoundError, match="não tem arquivos .csv"):
        ler_csv(vazia)
    vazio = tmp_path / "vazio.csv"
    vazio.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="está vazio"):
        ler_csv(vazio)
    xlsx = tmp_path / "p.xlsx"
    xlsx.write_bytes(b"PK")
    with pytest.raises(ValueError, match="não é um arquivo .csv"):
        ler_csv(xlsx)


def _grafo(caminho: Path | str) -> GraphDefinition:
    return GraphDefinition.model_validate(
        {
            "graph_id": "csv",
            "name": "CSV",
            "nodes": [
                {
                    "id": "vendas",
                    "type": "ingest_csv",
                    "label": "Vendas",
                    "descricao_simples": "",
                    "base_legal": {"dispositivo_legal": ""},
                    "config": {"source_path": str(caminho), "separador": "auto"},
                    "position": {"x": 0, "y": 0},
                },
                {
                    "id": "internas",
                    "type": "audit_filter",
                    "label": "Só dentro do estado",
                    "descricao_simples": "",
                    "base_legal": {"dispositivo_legal": ""},
                    "config": {
                        "conditions": [
                            {
                                "campo": "CFOP",
                                "operador": "eq",
                                "valor": "5102",
                                "motivo_exclusao": "Fora do estado",
                            }
                        ]
                    },
                    "position": {"x": 1, "y": 0},
                },
            ],
            "edges": [{"id": "e1", "source": "vendas", "target": "internas"}],
        }
    )


def test_caixa_csv_alimenta_o_fluxo_com_manifesto_e_rota(tmp_path: Path) -> None:
    arq = tmp_path / "vendas.csv"
    arq.write_text(VENDAS, encoding="utf-8")
    graph = _grafo(arq)
    run = execute_graph(graph, lake_dir=tempfile.mkdtemp())
    assert run.nodes["vendas"].approved_count == 2
    assert run.nodes["internas"].approved_count == 1
    entradas = [e for e in run.manifest.entradas if e.node_id == "vendas"]
    assert [(e.arquivo, e.sha256) for e in entradas] == [("vendas.csv", _sha(arq))]
    rota = build_route(
        graph=graph,
        run_id=run.run_id,
        executed_at="2026-12-05T00:00:00Z",
        execution_order=run.execution_order,
        summaries=run.nodes,
        target_node="internas",
    )
    origem = next(o for o in rota.origens if o.tipo == "Arquivos CSV")
    assert origem.sha256 == run.nodes["vendas"].metrics["lote_sha256"]
    with pytest.raises(GraphValidationError, match="escolha o arquivo ou a pasta"):
        execute_graph(_grafo(""), lake_dir=tempfile.mkdtemp())


def test_api_inspect_csv(tmp_path: Path) -> None:
    client = make_client()
    arq = tmp_path / "vendas.csv"
    arq.write_text(VENDAS, encoding="utf-8")
    res = client.post("/api/csv/inspect", json={"path": str(arq)})
    assert res.status_code == 200
    corpo = res.json()
    assert corpo["linhas"] == 2 and corpo["colunas"][0] == "CNPJ" and corpo["nome"] == "vendas"
    ausente = client.post("/api/csv/inspect", json={"path": str(tmp_path / "x.csv")})
    assert ausente.status_code == 404
    ruim = client.post("/api/csv/inspect", json={"path": str(arq), "separador": "#"})
    assert ruim.status_code == 400
