"""Ferramentas genéricas do Estúdio (Spec 0009). Somente dados sintéticos."""

from __future__ import annotations

import sqlite3
import tempfile
from decimal import Decimal
from pathlib import Path
from typing import Any

import polars as pl
import pytest

from app.domain.models import GraphDefinition
from app.engine.executor import build_default_example_graph, execute_graph
from app.engine.store import DuckDBAuditStore
from app.engine.tools.formula import (
    FormulaError,
    apply_formulas,
    compile_formula,
    validate_formulas,
)
from app.engine.tools.preparo import (
    apply_cleaning,
    apply_rank,
    apply_select,
    apply_sort,
    validate_aggregations,
    validate_cleaning,
    validate_rank,
    validate_select,
    validate_sort,
)
from app.engine.tools.registry import validate_filter
from tests.conftest import make_client

DF = pl.DataFrame(
    {
        "empresa": ["B", "A", "A", "C", "A"],
        "fornecedor": ["F1", "F1", "F2", "F2", "F1"],
        "valor": [900.0, 700.0, 700.0, 500.0, 100.0],
        "qtd": [3, 2, 2, 5, 1],
        "uf": [" sp", "RJ ", "sp", None, "SP"],
    }
)
SCHEMA = dict(DF.schema)


# ----------------------------------------------------------------------- Fórmula
def test_formula_minimum_examples() -> None:
    cfg = {
        "formulas": [
            {"coluna": "fixo", "tipo": "texto", "expressao": '"Revisão 2026"'},
            {"coluna": "total", "tipo": "decimal", "expressao": "[valor] * [qtd]"},
            {
                "coluna": "faixa",
                "tipo": "automatico",
                "expressao": 'SE([valor] >= 700; "alto"; "baixo")',
            },
            {
                "coluna": "rotulo",
                "tipo": "automatico",
                "expressao": 'CONCATENAR([empresa]; " / "; [fornecedor])',
            },
            {
                "coluna": "rotulo2",
                "tipo": "automatico",
                "expressao": '[rotulo] & " (" & TEXTO([qtd]) & ")"',
            },
        ]
    }
    assert validate_formulas(cfg, SCHEMA) == []
    out = apply_formulas(DF, cfg)
    assert out["fixo"].to_list() == ["Revisão 2026"] * 5
    assert out["total"].to_list() == [2700.0, 1400.0, 1400.0, 2500.0, 100.0]
    assert out["faixa"].to_list() == ["alto", "alto", "alto", "baixo", "baixo"]
    assert out["rotulo"][0] == "B / F1" and out["rotulo2"][0] == "B / F1 (3)"


def test_formula_pt_br_numbers_division_and_functions() -> None:
    out = apply_formulas(
        DF,
        {
            "formulas": [
                {"coluna": "metade", "expressao": "[valor] / 2", "tipo": "automatico"},
                {"coluna": "zero", "expressao": "[valor] / 0", "tipo": "automatico"},
                {
                    "coluna": "taxa",
                    "expressao": "ARRED([valor] * 1,65 / 100; 2)",
                    "tipo": "automatico",
                },
                {"coluna": "uf_ok", "expressao": "MAIUSCULA(ARRUMAR([uf]))", "tipo": "automatico"},
            ]
        },
    )
    assert out["metade"][0] == 450.0
    assert out["zero"].null_count() == 5  # divisão por zero vira vazio, não infinito
    assert out["taxa"][0] == 14.85
    assert out["uf_ok"].to_list() == ["SP", "RJ", "SP", None, "SP"]


@pytest.mark.parametrize(
    ("expressao", "trecho"),
    [
        ("[inexistente] + 1", "não existe"),
        ("valor + 1", "entre colchetes"),
        ("SE([valor] > 1; 2", "terminou antes"),
        ("FUNCAO_X(1)", "Função desconhecida"),
        ('[valor] + "texto"', "tipos não combinam"),
        ("SE([valor])", "espera de 2 a 3"),
        ("", "Escreva uma fórmula"),
    ],
)
def test_formula_errors_are_clear(expressao: str, trecho: str) -> None:
    with pytest.raises(FormulaError, match=trecho):
        compile_formula(expressao, SCHEMA)


def test_formula_type_conversion_is_checked() -> None:
    erros = validate_formulas(
        {"formulas": [{"coluna": "x", "expressao": "[uf]", "tipo": "inteiro"}]}, SCHEMA
    )
    assert erros == []  # a conversão só é conferida com os dados
    with pytest.raises(ValueError, match="não podem ser convertidos para número inteiro"):
        apply_formulas(DF, {"formulas": [{"coluna": "x", "expressao": "[uf]", "tipo": "inteiro"}]})


# ----------------------------------------------------------------------- Selecionar
def test_select_keeps_orders_renames_and_converts() -> None:
    cfg = {
        "colunas": [
            {"nome": "valor", "manter": True, "renomear": "Valor (R$)", "tipo": "moeda"},
            {"nome": "empresa", "manter": True},
            {"nome": "uf", "manter": False},
        ],
        "manter_novas": False,
    }
    assert validate_select(cfg, SCHEMA) == []
    out = apply_select(DF, cfg)
    assert out.columns == ["Valor (R$)", "empresa"]
    assert out.schema["Valor (R$)"] == pl.Decimal(18, 2) and out["Valor (R$)"][0] == Decimal(
        "900.00"
    )
    assert apply_select(DF, {**cfg, "manter_novas": True}).columns == [
        "Valor (R$)",
        "empresa",
        "fornecedor",
        "qtd",
    ]


def test_select_validation() -> None:
    erros = validate_select(
        {
            "colunas": [
                {"nome": "valor", "renomear": "x"},
                {"nome": "qtd", "renomear": "x"},
                {"nome": "nao"},
            ]
        },
        SCHEMA,
    )
    assert any("mesmo nome" in e for e in erros) and any("não existe" in e for e in erros)


# ----------------------------------------------------------------------- Ordenar
def test_sort_with_priorities() -> None:
    cfg = {
        "ordenacao": [
            {"coluna": "empresa", "direcao": "asc"},
            {"coluna": "valor", "direcao": "desc"},
        ]
    }
    assert validate_sort(cfg, SCHEMA) == []
    out = apply_sort(DF, cfg)
    assert list(zip(out["empresa"], out["valor"], strict=True)) == [
        ("A", 700.0),
        ("A", 700.0),
        ("A", 100.0),
        ("B", 900.0),
        ("C", 500.0),
    ]
    assert validate_sort({"ordenacao": []}, SCHEMA) == [
        "Escolha pelo menos uma coluna para ordenar."
    ]


# ----------------------------------------------------------------------- Ranking
@pytest.mark.parametrize(
    ("empate", "esperado"),
    [("competicao", [1, 2, 2, 4, 5]), ("densa", [1, 2, 2, 3, 4]), ("sequencial", [1, 2, 3, 4, 5])],
)
def test_rank_tie_modes(empate: str, esperado: list[int]) -> None:
    cfg = {"coluna": "valor", "direcao": "desc", "nome_coluna": "posicao", "empate": empate}
    assert validate_rank(cfg, SCHEMA) == []
    assert apply_rank(DF, cfg)["posicao"].to_list() == esperado


def test_rank_by_group_keeps_row_order() -> None:
    cfg = {"coluna": "valor", "direcao": "desc", "nome_coluna": "pos", "grupos": ["fornecedor"]}
    out = apply_rank(DF, cfg)
    assert out["empresa"].to_list() == DF["empresa"].to_list()  # não reordena as linhas
    assert out["pos"].to_list() == [1, 2, 1, 2, 3]
    assert "Já existe" in validate_rank({**cfg, "nome_coluna": "valor"}, SCHEMA)[0]


# ----------------------------------------------------------------------- Limpeza
def test_cleaning_operations_in_order_and_duplicates_go_to_excluded() -> None:
    df = pl.DataFrame(
        {"nome": ["  ana  maria ", "JOSE", "", None, "jose"], "uf": ["sp", "rj", "", None, "rj"]}
    )
    cfg = {
        "operacoes": [
            {"tipo": "aparar_espacos", "colunas": ["nome"]},
            {"tipo": "caixa", "colunas": ["nome", "uf"], "modo": "maiusculas"},
            {"tipo": "vazio_para_nulo", "colunas": ["nome", "uf"]},
            {"tipo": "remover_linhas_vazias"},
            {"tipo": "remover_duplicadas", "colunas": ["nome"]},
            {"tipo": "substituir", "colunas": ["uf"], "de": "RJ", "para": "Rio", "modo": "exato"},
        ]
    }
    assert validate_cleaning(cfg, dict(df.schema)) == []
    out, excl = apply_cleaning(df, cfg)
    assert out.to_dicts() == [{"nome": "ANA MARIA", "uf": "SP"}, {"nome": "JOSE", "uf": "Rio"}]
    assert excl.height == 3
    assert sorted(excl["motivo_exclusao"].unique()) == [
        "Linha duplicada em nome; a primeira foi mantida",
        "Linha totalmente vazia",
    ]


def test_cleaning_requires_explicit_configuration() -> None:
    assert "nada é feito automaticamente" in validate_cleaning({"operacoes": []}, SCHEMA)[0]
    erros = validate_cleaning(
        {"operacoes": [{"tipo": "caixa", "colunas": ["valor"], "modo": "maiusculas"}]}, SCHEMA
    )
    assert any("só vale para colunas de texto" in e for e in erros)


# ----------------------------------------------------------------------- Filtro e Agregação
def test_filter_validation_by_column_type() -> None:
    assert validate_filter(
        {"conditions": [{"campo": "valor", "operador": "contains", "valor": "9"}]}, SCHEMA
    )
    assert (
        validate_filter(
            {"conditions": [{"campo": "valor", "operador": "gt", "valor": 1}], "logica": "ou"},
            SCHEMA,
        )
        == []
    )


def test_aggregation_validation() -> None:
    erros = validate_aggregations(
        {
            "group_by": ["empresa"],
            "agregacoes": [{"coluna": "uf", "operacao": "soma", "nome": "s"}],
        },
        SCHEMA,
    )
    assert any("só vale para colunas numéricas" in e for e in erros)


# ----------------------------------------------------------------------- no fluxo
def _db(tmp: Path) -> Path:
    path = tmp / "sintetico.db"
    if path.exists():
        return path
    with sqlite3.connect(path) as conn:
        conn.execute(
            "CREATE TABLE vendas (empresa TEXT, fornecedor TEXT, valor REAL, qtd INTEGER, uf TEXT)"
        )
        conn.executemany("INSERT INTO vendas VALUES (?, ?, ?, ?, ?)", DF.rows())
    return path


def _node(nid: str, ntype: str, config: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": nid,
        "type": ntype,
        "label": nid,
        "descricao_simples": "",
        "base_legal": {"dispositivo_legal": ""},
        "config": config,
        "position": {"x": 0, "y": 0},
    }


def _chain(db: Path) -> GraphDefinition:
    base = build_default_example_graph().model_dump()
    nodes = [
        _node(
            "entrada",
            "ingest_database",
            {"engine": "sqlite", "db_path": str(db), "table": "vendas"},
        ),
        _node(
            "limpeza",
            "data_cleaning",
            {
                "operacoes": [
                    {"tipo": "aparar_espacos", "colunas": ["uf"]},
                    {"tipo": "caixa", "colunas": ["uf"], "modo": "maiusculas"},
                ]
            },
        ),
        _node(
            "formula",
            "formula",
            {"formulas": [{"coluna": "total", "tipo": "decimal", "expressao": "[valor] * [qtd]"}]},
        ),
        _node(
            "filtro",
            "audit_filter",
            {
                "logica": "ou",
                "conditions": [
                    {"campo": "uf", "operador": "eq", "valor": "SP"},
                    {"campo": "total", "operador": "gte", "valor": 2500},
                ],
            },
        ),
        _node("ordenar", "sort_rows", {"ordenacao": [{"coluna": "total", "direcao": "desc"}]}),
        _node(
            "ranking",
            "rank_rows",
            {
                "coluna": "total",
                "direcao": "desc",
                "nome_coluna": "posicao",
                "empate": "competicao",
            },
        ),
        _node(
            "colunas",
            "select_columns",
            {
                "colunas": [{"nome": "posicao"}, {"nome": "empresa"}, {"nome": "total"}],
                "manter_novas": False,
            },
        ),
        _node(
            "resumo",
            "group_aggregate",
            {
                "group_by": ["empresa"],
                "agregacoes": [
                    {"coluna": "total", "operacao": "soma", "nome": "soma_total"},
                    {"coluna": "", "operacao": "contagem", "nome": "linhas"},
                ],
            },
        ),
    ]
    order = [n["id"] for n in nodes]
    edges = [
        {"id": f"e{i}", "source": a, "target": b}
        for i, (a, b) in enumerate(zip(order, order[1:], strict=False))
    ]
    return GraphDefinition.model_validate({**base, "nodes": nodes, "edges": edges})


def _table(run_id: str, runs: Path, node_id: str, kind: str = "approved") -> pl.DataFrame:
    with DuckDBAuditStore(runs / f"{run_id}.duckdb") as store:
        return store.read_node_table(node_id, kind=kind)  # type: ignore[arg-type]


def test_tools_chain_in_sequence(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    runs.mkdir()
    run = execute_graph(_chain(_db(tmp_path)), runs_dir=runs, lake_dir=tempfile.mkdtemp())
    assert run.execution_order == [
        "entrada",
        "limpeza",
        "formula",
        "filtro",
        "ordenar",
        "ranking",
        "colunas",
        "resumo",
    ]
    filtrado = _table(run.run_id, runs, "filtro")
    assert sorted(filtrado["total"].to_list()) == [
        100.0,
        1400.0,
        2500.0,
        2700.0,
    ]  # SP ou total >= 2500
    assert run.nodes["filtro"].excluded_count == 1
    assert _table(run.run_id, runs, "colunas").columns == ["posicao", "empresa", "total"]
    resumo = _table(run.run_id, runs, "resumo")
    assert resumo.to_dicts() == [
        {"empresa": "A", "soma_total": 1500.0, "linhas": 2},
        {"empresa": "B", "soma_total": 2700.0, "linhas": 1},
        {"empresa": "C", "soma_total": 2500.0, "linhas": 1},
    ]
    # a etapa anterior não é alterada por uma ferramenta seguinte
    assert "total" not in _table(run.run_id, runs, "limpeza").columns
    # mesma entrada + mesma configuração = mesmo resultado
    again = execute_graph(_chain(_db(tmp_path)), runs_dir=runs, lake_dir=tempfile.mkdtemp())
    assert _table(again.run_id, runs, "resumo").equals(resumo)


def test_invalid_tool_stops_the_run_with_a_clear_message(tmp_path: Path) -> None:
    graph = _chain(_db(tmp_path))
    for n in graph.nodes:
        if n.id == "ranking":
            n.config["coluna"] = "nao_existe"
    res = make_client().post("/api/flows/run", json={"graph": graph.model_dump()})
    assert res.status_code == 400
    assert "Ferramenta 'ranking'" in res.json()["detail"] and "não existe" in res.json()["detail"]


def test_tool_api_schema_validate_and_functions(tmp_path: Path) -> None:
    client = make_client()
    graph = _chain(_db(tmp_path)).model_dump()
    schema = client.post(
        "/api/tools/input-schema", json={"graph": graph, "node_id": "ranking"}
    ).json()
    nomes = {c["nome"]: c["tipo"] for c in schema["colunas"]}
    assert (
        nomes["total"] == "decimal" and nomes["empresa"] == "texto" and schema["origem"] == "previa"
    )
    erros = client.post(
        "/api/tools/validate",
        json={
            "node_type": "rank_rows",
            "config": {"coluna": "x", "nome_coluna": ""},
            "colunas": schema["colunas"],
        },
    ).json()["erros"]
    assert len(erros) == 2
    funcoes = client.get("/api/tools/formula/funcoes").json()
    assert any(f["nome"] == "SE" for f in funcoes)


def test_existing_aggregate_and_filter_keep_their_behavior() -> None:
    run = execute_graph(build_default_example_graph(), lake_dir=tempfile.mkdtemp())
    assert run.nodes["filtro_vendas_autorizadas"].approved_count == 4
    graph = build_default_example_graph()
    agrup = {
        **graph.nodes[0].model_dump(),
        "id": "agrupar",
        "type": "group_aggregate",
        "config": {"group_by": ["cfop"]},
    }
    g2 = GraphDefinition.model_validate(
        {
            **graph.model_dump(),
            "nodes": [graph.nodes[0].model_dump(), agrup],
            "edges": [{"id": "e1", "source": graph.nodes[0].id, "target": "agrupar"}],
        }
    )
    out = execute_graph(g2, lake_dir=tempfile.mkdtemp())
    assert (
        out.nodes["agrupar"].approved_count > 0
    )  # modo clássico (sem "agregacoes") continua igual


def test_filter_converts_typed_text_to_the_column_type() -> None:
    from datetime import date

    from app.engine.tools.registry import coerce_filter_value

    assert coerce_filter_value("1.500,50", pl.Float64()) == 1500.5
    assert coerce_filter_value("2500", pl.Int64()) == 2500.0
    assert coerce_filter_value(["1,5", "2"], pl.Float64()) == [1.5, 2.0]
    assert coerce_filter_value("31/12/2024", pl.Date()) == date(2024, 12, 31)
    assert coerce_filter_value("SP", pl.Utf8()) == "SP"
    erros = validate_filter(
        {"conditions": [{"campo": "valor", "operador": "gt", "valor": "abc"}]}, SCHEMA
    )
    assert erros and "não é um número" in erros[0]


def test_filter_with_text_value_on_numeric_column_runs(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    runs.mkdir()
    graph = _chain(_db(tmp_path))
    for n in graph.nodes:
        if n.id == "filtro":
            n.config["conditions"] = [{"campo": "total", "operador": "gte", "valor": "2.500,00"}]
            n.config["logica"] = "e"
    run = execute_graph(graph, runs_dir=runs, lake_dir=tempfile.mkdtemp())
    assert sorted(_table(run.run_id, runs, "filtro")["total"].to_list()) == [2500.0, 2700.0]
