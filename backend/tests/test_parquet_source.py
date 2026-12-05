"""Entrada Parquet e várias entradas de uma vez (Spec 0024). Dados fictícios criados no teste."""

from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path

import polars as pl
import pytest

from app.domain.models import GraphDefinition
from app.engine.executor import build_default_example_graph, execute_graph
from app.engine.route import build_route
from app.parsers import parquet_source
from app.parsers.parquet_source import (
    descrever_conjunto,
    ler_parquet,
    listar_arquivos,
    listar_pasta,
    nome_da_entrada,
)
from tests.conftest import make_client


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _pasta_sped(tmp_path: Path) -> Path:
    """Blocos SPED em Parquets separados: C100, C170 e a subpasta 0150 com duas partes."""
    raiz = tmp_path / "sped_parquet"
    raiz.mkdir()
    pl.DataFrame({"NUM_DOC": ["1001", "1002"], "VL_DOC": [100.0, 250.5]}).write_parquet(
        raiz / "C100.parquet"
    )
    pl.DataFrame(
        {"NUM_ITEM": [1, 2, 1], "CFOP": ["5102", "5102", "6102"], "VL_ITEM": [10.0, 20.0, 30.0]}
    ).write_parquet(raiz / "C170.parquet")
    (raiz / "0150").mkdir()
    pl.DataFrame({"COD_PART": ["P2"], "NOME": ["CLIENTE B"]}).write_parquet(
        raiz / "0150" / "part-1.parquet"
    )
    pl.DataFrame({"COD_PART": ["P1"], "NOME": ["CLIENTE A"]}).write_parquet(
        raiz / "0150" / "part-0.parquet"
    )
    (raiz / "leia-me.txt").write_text("não é Parquet", encoding="utf-8")
    return raiz


def test_le_um_arquivo_com_colunas_e_tipos(tmp_path: Path) -> None:
    raiz = _pasta_sped(tmp_path)
    antes = _sha(raiz / "C170.parquet")
    df, leitura = ler_parquet(raiz / "C170.parquet")
    assert df.height == 3 and df.columns == ["NUM_ITEM", "CFOP", "VL_ITEM"]
    assert df["VL_ITEM"].to_list() == [10.0, 20.0, 30.0]
    assert leitura.arquivos == [("C170.parquet", antes)]
    assert _sha(raiz / "C170.parquet") == antes  # somente leitura


def test_pasta_vira_uma_tabela_em_ordem_de_caminho(tmp_path: Path) -> None:
    raiz = _pasta_sped(tmp_path)
    df, leitura = ler_parquet(raiz / "0150")
    assert df["COD_PART"].to_list() == ["P1", "P2"]  # part-0 antes de part-1
    assert [rel for rel, _ in leitura.arquivos] == ["part-0.parquet", "part-1.parquet"]
    df2, leitura2 = ler_parquet(raiz / "0150")
    assert df.equals(df2) and leitura.lote_sha256 == leitura2.lote_sha256


def test_particoes_viram_colunas_e_colunas_diferentes_ficam_nulas(tmp_path: Path) -> None:
    raiz = tmp_path / "C170"
    (raiz / "ano=2024").mkdir(parents=True)
    (raiz / "ano=2025").mkdir(parents=True)
    pl.DataFrame({"VL": [1, 2], "CFOP": ["5102", "6102"]}).write_parquet(
        raiz / "ano=2024" / "p.parquet"
    )
    pl.DataFrame({"VL": [3.5], "CST": ["00"]}).write_parquet(raiz / "ano=2025" / "p.parquet")
    df, _ = ler_parquet(raiz)
    assert df["ano"].to_list() == ["2024", "2024", "2025"]
    assert df["VL"].to_list() == [1.0, 2.0, 3.5]  # inteiro + decimal → decimal
    assert df["CST"].to_list() == [None, None, "00"]  # ausente fica nulo, nunca zero
    assert df["CFOP"].to_list() == ["5102", "6102", None]


def test_recusa_arquivo_que_nao_e_parquet_e_pasta_vazia(tmp_path: Path) -> None:
    falso = tmp_path / "falso.parquet"
    falso.write_text("isto é texto, não Parquet", encoding="utf-8")
    with pytest.raises(ValueError, match="não é um arquivo Parquet"):
        ler_parquet(falso)
    (tmp_path / "vazia").mkdir()
    with pytest.raises(FileNotFoundError, match="não tem arquivos .parquet"):
        ler_parquet(tmp_path / "vazia")
    with pytest.raises(FileNotFoundError):
        ler_parquet(tmp_path / "nao_existe")


def test_limite_de_linhas(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    raiz = _pasta_sped(tmp_path)
    monkeypatch.setattr(parquet_source, "MAX_ROWS", 2)
    with pytest.raises(ValueError, match="limite por caixa"):
        ler_parquet(raiz / "C170.parquet")


def test_listar_pasta_uma_entrada_por_arquivo_e_por_subpasta(tmp_path: Path) -> None:
    raiz = _pasta_sped(tmp_path)
    (raiz / "C190.parquet").write_bytes(b"PAR1 corrompido")
    listagem = listar_pasta(raiz)
    nomes = [e.nome for e in listagem.entradas]
    assert nomes == ["0150", "C100", "C170", "C190"]  # o .txt não entra
    por_nome = {e.nome: e for e in listagem.entradas}
    assert por_nome["0150"].tipo == "pasta" and por_nome["0150"].arquivos == 2
    assert por_nome["0150"].linhas == 2
    assert por_nome["C170"].linhas == 3 and [c.nome for c in por_nome["C170"].colunas] == [
        "NUM_ITEM",
        "CFOP",
        "VL_ITEM",
    ]
    assert por_nome["C170"].colunas[2].tipo == "decimal"
    assert por_nome["C190"].erro and por_nome["C190"].linhas == 0
    assert not listagem.limitado and listagem.total_encontradas == 4


def test_listar_limita_entradas(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    raiz = _pasta_sped(tmp_path)
    monkeypatch.setattr(parquet_source, "MAX_ENTRADAS", 2)
    listagem = listar_pasta(raiz)
    assert len(listagem.entradas) == 2 and listagem.limitado
    assert listagem.total_encontradas == 3


def test_listar_arquivos_escolhidos_e_nomes(tmp_path: Path) -> None:
    raiz = _pasta_sped(tmp_path)
    listagem = listar_arquivos([raiz / "C170.parquet", raiz / "C100.parquet"])
    assert [e.nome for e in listagem.entradas] == ["C100", "C170"]
    assert nome_da_entrada(Path("registro=C170")) == "C170"
    assert nome_da_entrada(Path("x/0200.PARQUET")) == "0200"
    assert descrever_conjunto(raiz / "C100.parquet").tipo == "arquivo"


def _grafo_parquet(caminho: Path | str) -> GraphDefinition:
    base = build_default_example_graph().model_dump()
    return GraphDefinition.model_validate(
        {
            **base,
            "nodes": [
                {
                    "id": "itens",
                    "type": "ingest_parquet",
                    "label": "C170",
                    "descricao_simples": "",
                    "base_legal": {"dispositivo_legal": ""},
                    "config": {"source_path": str(caminho)},
                    "position": {"x": 0, "y": 0},
                },
                {
                    "id": "vendas",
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
            "edges": [{"id": "e1", "source": "itens", "target": "vendas"}],
        }
    )


def test_caixa_parquet_alimenta_o_fluxo_com_manifesto_e_rota(tmp_path: Path) -> None:
    raiz = _pasta_sped(tmp_path)
    graph = _grafo_parquet(raiz / "C170.parquet")
    run = execute_graph(graph, lake_dir=tempfile.mkdtemp())
    assert run.nodes["itens"].approved_count == 3
    assert run.nodes["itens"].metrics["arquivos_lidos"] == 1
    assert run.nodes["vendas"].approved_count == 2 and run.nodes["vendas"].excluded_count == 1
    entradas = [e for e in run.manifest.entradas if e.node_id == "itens"]
    assert [(e.arquivo, e.sha256) for e in entradas] == [
        ("C170.parquet", _sha(raiz / "C170.parquet"))
    ]
    rota = build_route(
        graph=graph,
        run_id=run.run_id,
        executed_at="2026-12-05T00:00:00Z",
        execution_order=run.execution_order,
        summaries=run.nodes,
        target_node="vendas",
    )
    origem = next(o for o in rota.origens if o.tipo == "Arquivos Parquet")
    assert origem.sha256 == run.nodes["itens"].metrics["lote_sha256"]


def test_caixa_parquet_sem_caminho_ou_invalida_explica(tmp_path: Path) -> None:
    from app.engine.dag import GraphValidationError

    with pytest.raises(GraphValidationError, match="escolha o arquivo ou a pasta"):
        execute_graph(_grafo_parquet(""), lake_dir=tempfile.mkdtemp())
    falso = tmp_path / "falso.parquet"
    falso.write_text("texto", encoding="utf-8")
    with pytest.raises(GraphValidationError, match="não é um arquivo Parquet"):
        execute_graph(_grafo_parquet(falso), lake_dir=tempfile.mkdtemp())


def test_api_inspect_e_listar(tmp_path: Path) -> None:
    client = make_client()
    raiz = _pasta_sped(tmp_path)
    res = client.post("/api/parquet/inspect", json={"path": str(raiz / "0150")})
    assert res.status_code == 200 and res.json()["arquivos"] == 2
    ausente = client.post("/api/parquet/inspect", json={"path": str(tmp_path / "x")})
    assert ausente.status_code == 404
    falso = tmp_path / "falso.parquet"
    falso.write_text("texto", encoding="utf-8")
    assert client.post("/api/parquet/inspect", json={"path": str(falso)}).status_code == 400
    lista = client.post("/api/parquet/listar", json={"pasta": str(raiz)})
    assert lista.status_code == 200
    assert [e["nome"] for e in lista.json()["entradas"]] == ["0150", "C100", "C170"]
    arquivos = client.post(
        "/api/parquet/listar", json={"arquivos": [str(raiz / "C100.parquet")]}
    )
    assert [e["nome"] for e in arquivos.json()["entradas"]] == ["C100"]
    assert client.post("/api/parquet/listar", json={}).status_code == 400
