"""Formato do fluxo, plugins, portas, Unir tabelas e manifesto (Spec 0016). Dados fictícios."""

from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path
from typing import Any, get_args

import pytest
from pydantic import ValidationError

from app import __version__
from app.domain.migrations import GRAPH_SCHEMA_VERSION, FlowVersionError, migrate_graph_dict
from app.domain.models import GraphDefinition, NodeType
from app.engine.dag import GraphValidationError
from app.engine.executor import build_default_example_graph, execute_graph
from app.engine.nodes import NODE_SPECS
from app.engine.nodes.base import NodeSpec, validate_inputs
from app.engine.store import DuckDBAuditStore
from tests.conftest import make_client

FIXTURES_NFE = Path(__file__).resolve().parent / "fixtures" / "nfe"


def _db(tmp_path: Path) -> Path:
    path = tmp_path / "erp_ficticio.db"
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE vendas (numero INTEGER, cfop TEXT, valor REAL)")
        conn.executemany(
            "INSERT INTO vendas VALUES (?, ?, ?)", [(1, "5102", 100.0), (2, "6102", 50.0)]
        )
        conn.execute("CREATE TABLE devolucoes (numero INTEGER, cfop TEXT, motivo TEXT)")
        conn.execute("INSERT INTO devolucoes VALUES (9, '1202', 'avaria')")
    return path


def _src(node_id: str, db: Path, table: str) -> dict[str, Any]:
    return {
        "id": node_id,
        "type": "ingest_database",
        "label": f"Tabela {table}",
        "config": {"engine": "sqlite", "db_path": str(db), "table": table},
    }


def _v1_graph(db: Path) -> dict[str, Any]:
    """Fluxo como era salvo até a 0.2.4: sem versão, duas entradas ligadas direto ao Filtro."""
    return {
        "graph_id": "antigo",
        "name": "Fluxo antigo",
        "nodes": [
            _src("a", db, "vendas"),
            _src("b", db, "vendas"),
            {
                "id": "filtro",
                "type": "audit_filter",
                "label": "Só vendas",
                "config": {"conditions": []},
                "position": {"x": 500, "y": 100},
            },
        ],
        "edges": [
            {"id": "e1", "source": "a", "target": "filtro"},
            {"id": "e2", "source": "b", "target": "filtro"},
        ],
    }


# ---------------------------------------------------------------- B-251 versão e migração


def test_v1_multi_input_gets_explicit_union_with_notice(tmp_path: Path) -> None:
    raw = _v1_graph(_db(tmp_path))
    migrated, avisos = migrate_graph_dict(raw)
    assert migrated["schema_version"] == GRAPH_SCHEMA_VERSION
    assert "schema_version" not in raw  # a entrada não é alterada
    uniao = next(n for n in migrated["nodes"] if n["type"] == "union")
    assert uniao["id"] == "uniao_filtro"
    assert uniao["position"] == {"x": 280.0, "y": 100.0}
    pares = {(e["source"], e["target"]) for e in migrated["edges"]}
    assert pares == {("a", "uniao_filtro"), ("b", "uniao_filtro"), ("uniao_filtro", "filtro")}
    assert len(avisos) == 1 and "Só vendas" in avisos[0] and "Unir tabelas" in avisos[0]
    assert migrate_graph_dict(raw) == (migrated, avisos)  # determinística


def test_migrated_flow_gives_same_rows_as_the_old_implicit_stack(tmp_path: Path) -> None:
    graph = GraphDefinition.model_validate(_v1_graph(_db(tmp_path)))
    result = execute_graph(graph, runs_dir=tmp_path)
    assert result.nodes["uniao_filtro"].approved_count == 4
    assert result.nodes["filtro"].input_count == 4


def test_dossier_and_current_version_are_left_alone() -> None:
    graph = build_default_example_graph().model_dump(mode="json")
    migrated, avisos = migrate_graph_dict(graph)
    assert avisos == [] and migrated == graph
    v1 = {**graph, "edges": [*graph["edges"]]}
    v1.pop("schema_version")
    v1["edges"].append({"id": "x", "source": "ingestao_nfe", "target": "dossie_auditoria"})
    _, avisos = migrate_graph_dict(v1)
    assert avisos == []  # o Dossiê aceita várias entradas


def test_newer_or_invalid_versions_are_refused() -> None:
    with pytest.raises(FlowVersionError, match="versão mais nova"):
        migrate_graph_dict({"schema_version": GRAPH_SCHEMA_VERSION + 1, "nodes": [], "edges": []})
    with pytest.raises(ValidationError):
        GraphDefinition.model_validate(
            {"graph_id": "g", "name": "g", "nodes": [], "edges": [], "schema_version": "dois"}
        )


def test_saved_flow_carries_the_current_version() -> None:
    dumped = build_default_example_graph().model_dump(mode="json")
    assert dumped["schema_version"] == GRAPH_SCHEMA_VERSION


# ---------------------------------------------------------------- B-253/B-254 plugins e portas


def test_every_node_type_has_a_registered_plugin() -> None:
    assert set(get_args(NodeType)) == set(NODE_SPECS)


def test_single_input_tool_with_two_links_explains_union(tmp_path: Path) -> None:
    raw = _v1_graph(_db(tmp_path))
    raw["schema_version"] = GRAPH_SCHEMA_VERSION  # já no formato novo: não migra
    graph = GraphDefinition.model_validate(raw)
    with pytest.raises(GraphValidationError, match="Unir tabelas"):
        execute_graph(graph, runs_dir=tmp_path)


def test_data_sources_do_not_accept_incoming_links(tmp_path: Path) -> None:
    db = _db(tmp_path)
    graph = GraphDefinition.model_validate(
        {
            "graph_id": "g",
            "name": "g",
            "schema_version": GRAPH_SCHEMA_VERSION,
            "nodes": [_src("a", db, "vendas"), _src("b", db, "vendas")],
            "edges": [{"id": "e", "source": "a", "target": "b"}],
        }
    )
    with pytest.raises(GraphValidationError, match="entrada de dados"):
        validate_inputs(graph)


def test_named_ports_require_one_link_each(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    db = _db(tmp_path)
    original = NODE_SPECS["union"]
    monkeypatch.setitem(
        NODE_SPECS,
        "union",
        NodeSpec(tipo="union", executar=original.executar, portas=("esquerda", "direita")),
    )

    def graph(handles: list[str | None]) -> GraphDefinition:
        return GraphDefinition.model_validate(
            {
                "graph_id": "g",
                "name": "g",
                "schema_version": GRAPH_SCHEMA_VERSION,
                "nodes": [
                    _src("a", db, "vendas"),
                    _src("b", db, "vendas"),
                    {"id": "j", "type": "union", "label": "Juntar"},
                ],
                "edges": [
                    {"id": f"e{i}", "source": s, "target": "j", "target_handle": h}
                    for i, (s, h) in enumerate(zip(["a", "b"], handles, strict=True))
                ],
            }
        )

    validate_inputs(graph(["esquerda", "direita"]))
    with pytest.raises(GraphValidationError, match="Falta: direita"):
        validate_inputs(graph(["esquerda", "esquerda"]))
    with pytest.raises(GraphValidationError, match="sem entrada definida"):
        validate_inputs(graph(["esquerda", None]))


# ---------------------------------------------------------------- Unir tabelas


def test_union_stacks_by_column_name_and_can_tag_origin(tmp_path: Path) -> None:
    db = _db(tmp_path)
    graph = GraphDefinition.model_validate(
        {
            "graph_id": "g",
            "name": "g",
            "schema_version": GRAPH_SCHEMA_VERSION,
            "nodes": [
                _src("a", db, "vendas"),
                _src("b", db, "devolucoes"),
                {
                    "id": "u",
                    "type": "union",
                    "label": "Unir",
                    "config": {"coluna_origem": True},
                },
            ],
            "edges": [
                {"id": "e1", "source": "a", "target": "u"},
                {"id": "e2", "source": "b", "target": "u"},
            ],
        }
    )
    result = execute_graph(graph, runs_dir=tmp_path)
    m = result.nodes["u"].metrics
    assert m["entradas"] == 2 and m["linhas_por_entrada"] == [2, 1]
    with DuckDBAuditStore(tmp_path / f"{result.run_id}.duckdb") as store:
        df = store.read_node_table("u")
    assert df.columns == ["numero", "cfop", "valor", "origem_etapa", "motivo"]
    assert df["origem_etapa"].to_list() == ["Tabela vendas", "Tabela vendas", "Tabela devolucoes"]
    assert df["valor"].to_list()[2] is None  # coluna que só existe numa entrada fica vazia


# ---------------------------------------------------------------- B-252 manifesto


def test_manifest_records_inputs_packs_graph_and_version(tmp_path: Path) -> None:
    graph = build_default_example_graph()
    run1 = execute_graph(graph, runs_dir=tmp_path)
    run2 = execute_graph(graph, runs_dir=tmp_path)
    man = run1.manifest
    assert man is not None and run2.manifest is not None
    assert man.fiscow_versao == __version__
    assert man.schema_version == GRAPH_SCHEMA_VERSION
    assert man.grafo_sha256 == run2.manifest.grafo_sha256  # mesmo fluxo, mesmo hash
    assert man.ordem_execucao == run1.execution_order

    xmls = sorted(FIXTURES_NFE.glob("*.xml"), key=lambda p: p.name.lower())
    assert [e.arquivo for e in man.entradas] == [p.name for p in xmls]
    assert all("/" not in e.arquivo and "\\" not in e.arquivo for e in man.entradas)
    assert man.entradas[0].sha256 == hashlib.sha256(xmls[0].read_bytes()).hexdigest()

    (pack,) = man.pacotes_regras
    assert (pack.pack_id, pack.versao) == ("exemplo_revisao_icms", "0.2.0")
    assert len(pack.sha256) == 64
    assert {s.node_id for s in man.etapas} == set(run1.execution_order)


def test_manifest_hashes_database_and_is_served_by_the_api(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import app.api.routes as routes

    db = _db(tmp_path)
    graph = GraphDefinition.model_validate(
        {
            "graph_id": "g",
            "name": "g",
            "nodes": [_src("a", db, "vendas")],
            "edges": [],
        }
    )
    run = execute_graph(graph, runs_dir=tmp_path)
    assert run.manifest is not None
    assert run.manifest.entradas[0].arquivo == "erp_ficticio.db"
    assert run.manifest.entradas[0].sha256 == hashlib.sha256(db.read_bytes()).hexdigest()

    monkeypatch.setattr(routes, "RUNS_DIR", tmp_path)
    client = make_client()
    res = client.get(f"/api/runs/{run.run_id}/manifest")
    assert res.status_code == 200
    assert res.json()["grafo_sha256"] == run.manifest.grafo_sha256


def test_migrate_endpoint_returns_graph_and_notices(tmp_path: Path) -> None:
    client = make_client()
    res = client.post("/api/flows/migrate", json=_v1_graph(_db(tmp_path)))
    assert res.status_code == 200
    body = res.json()
    assert body["versao_original"] == 1
    assert body["graph"]["schema_version"] == GRAPH_SCHEMA_VERSION
    assert len(body["avisos"]) == 1
    res = client.post("/api/flows/migrate", json={"schema_version": 99, "nodes": [], "edges": []})
    assert res.status_code == 400 and "mais nova" in res.json()["detail"]


# ---------------------------------------------------------------- B-255 ponta a ponta


def test_old_file_end_to_end_through_the_api(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Abre um .fiscow.json antigo, executa, consulta manifesto e CSV e apaga a análise."""
    import app.api.routes as routes
    from app.engine import executor

    monkeypatch.setattr(routes, "RUNS_DIR", tmp_path)
    monkeypatch.setattr(executor, "ensure_runs_dir", lambda _=None: tmp_path)
    db = tmp_path / "formulas.db"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE t (descricao TEXT, valor REAL)")
        conn.execute("INSERT INTO t VALUES ('=HYPERLINK(\"http://x\")', 1.5)")
    raw = {
        "graph_id": "antigo",
        "name": "Fluxo antigo",
        "nodes": [
            _src("a", db, "t"),
            _src("b", db, "t"),
            {"id": "csv", "type": "export_csv", "label": "Planilha", "config": {}},
        ],
        "edges": [
            {"id": "e1", "source": "a", "target": "csv"},
            {"id": "e2", "source": "b", "target": "csv"},
        ],
    }
    client = make_client()
    aberto = client.post("/api/flows/migrate", json=raw).json()
    assert len(aberto["avisos"]) == 1

    run = client.post("/api/flows/run", json={"graph": aberto["graph"]})
    assert run.status_code == 200, run.text
    run_id = run.json()["run_id"]
    assert run.json()["nodes"]["csv"]["approved_count"] == 2
    assert run.json()["manifest"]["schema_version"] == GRAPH_SCHEMA_VERSION

    manifest = client.get(f"/api/runs/{run_id}/manifest").json()
    assert [e["arquivo"] for e in manifest["entradas"]] == ["formulas.db", "formulas.db"]

    csv = client.get(f"/api/runs/{run_id}/nodes/csv/export-csv").text
    assert "'=HYPERLINK" in csv

    assert client.delete(f"/api/runs/{run_id}").status_code == 200
    assert client.get(f"/api/runs/{run_id}/manifest").status_code == 404


def test_benchmark_script_runs_on_a_tiny_synthetic_base(tmp_path: Path) -> None:
    import importlib.util

    script = Path(__file__).resolve().parents[2] / "scripts" / "benchmark_sintetico.py"
    spec = importlib.util.spec_from_file_location("benchmark_sintetico", script)
    assert spec is not None and spec.loader is not None
    bench = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bench)
    db = tmp_path / "sintetico.db"
    bench.gerar_banco(db, 500)
    run = execute_graph(bench.cadeia(db), runs_dir=tmp_path)
    assert run.nodes["entrada"].approved_count == 500
    assert run.nodes["resumo"].approved_count == 40
