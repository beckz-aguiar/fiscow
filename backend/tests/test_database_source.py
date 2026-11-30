"""Entrada de dados por banco SQLite (Spec 0008, H8). Dados fictícios criados no teste."""

from __future__ import annotations

import hashlib
import sqlite3
import tempfile
from pathlib import Path

import pytest

from app.domain.models import GraphDefinition
from app.engine.executor import build_default_example_graph, execute_graph
from app.parsers.sqlite_source import inspect_sqlite, read_sqlite_table
from tests.conftest import make_client


def _make_db(tmp_path: Path) -> Path:
    path = tmp_path / "erp_ficticio.db"
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE notas (numero INTEGER, cfop TEXT, valor REAL)")
        conn.executemany(
            "INSERT INTO notas VALUES (?, ?, ?)",
            [(3, "5102", 300.0), (1, "6102", 100.5), (2, "5949", 20.0)],
        )
        conn.execute("CREATE VIEW vendas AS SELECT numero, valor FROM notas WHERE cfop <> '5949'")
    return path


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_inspect_lists_tables_views_columns_and_rows(tmp_path: Path) -> None:
    db = _make_db(tmp_path)
    info = inspect_sqlite(db)
    by_name = {t.nome: t for t in info.tabelas}
    assert by_name["notas"].tipo == "table" and by_name["notas"].linhas == 3
    assert [c.nome for c in by_name["notas"].colunas] == ["numero", "cfop", "valor"]
    assert by_name["vendas"].tipo == "view" and by_name["vendas"].linhas == 2


def test_read_is_read_only_and_deterministic(tmp_path: Path) -> None:
    db = _make_db(tmp_path)
    antes = _sha(db)
    df, metrics = read_sqlite_table(db, "notas")
    df2, _ = read_sqlite_table(db, "notas")
    assert df.equals(df2)
    assert df["numero"].to_list() == [3, 1, 2]  # ordem de inserção (rowid)
    assert metrics["linhas"] == 3 and metrics["sha256"] == antes
    view, _ = read_sqlite_table(db, "vendas")
    assert view["numero"].to_list() == [1, 3]  # view: ordenada por todas as colunas
    assert _sha(db) == antes  # o banco do usuário não foi alterado


def test_refuses_files_that_are_not_sqlite_and_unknown_tables(tmp_path: Path) -> None:
    fake = tmp_path / "nao_e_banco.db"
    fake.write_text("isto não é um banco", encoding="utf-8")
    with pytest.raises(ValueError, match="não é um banco SQLite"):
        inspect_sqlite(fake)
    db = _make_db(tmp_path)
    for nome in ("inexistente", 'notas"; DROP TABLE notas; --'):
        with pytest.raises(ValueError, match="não existe"):
            read_sqlite_table(db, nome)
    assert read_sqlite_table(db, "notas")[0].height == 3


def test_database_box_feeds_a_flow(tmp_path: Path) -> None:
    db = _make_db(tmp_path)
    base = build_default_example_graph().model_dump()
    graph = GraphDefinition.model_validate(
        {
            **base,
            "nodes": [
                {
                    "id": "banco",
                    "type": "ingest_database",
                    "label": "ERP",
                    "descricao_simples": "",
                    "base_legal": {"dispositivo_legal": ""},
                    "config": {"engine": "sqlite", "db_path": str(db), "table": "notas"},
                    "position": {"x": 0, "y": 0},
                },
                {
                    "id": "vendas",
                    "type": "audit_filter",
                    "label": "Só vendas",
                    "descricao_simples": "",
                    "base_legal": {"dispositivo_legal": ""},
                    "config": {
                        "conditions": [
                            {
                                "campo": "cfop",
                                "operador": "in",
                                "valor": ["5102", "6102"],
                                "motivo_exclusao": "Não é venda",
                            }
                        ]
                    },
                    "position": {"x": 1, "y": 0},
                },
            ],
            "edges": [{"id": "e1", "source": "banco", "target": "vendas"}],
        }
    )
    run = execute_graph(graph, lake_dir=tempfile.mkdtemp())
    assert run.nodes["banco"].approved_count == 3
    assert run.nodes["banco"].metrics["tabela"] == "notas"
    assert run.nodes["vendas"].approved_count == 2 and run.nodes["vendas"].excluded_count == 1


def test_inspect_api(tmp_path: Path) -> None:
    client = make_client()
    db = _make_db(tmp_path)
    res = client.post("/api/database/sqlite/inspect", json={"path": str(db)})
    assert res.status_code == 200 and res.json()["arquivo"] == "erp_ficticio.db"
    ausente = client.post("/api/database/sqlite/inspect", json={"path": str(tmp_path / "x.db")})
    assert ausente.status_code == 404
    fake = tmp_path / "fake.db"
    fake.write_bytes(b"nada")
    assert client.post("/api/database/sqlite/inspect", json={"path": str(fake)}).status_code == 400
