"""Colunas que chegam a uma ferramenta (Spec 0009, H3).

Os painéis precisam das colunas reais (nome e tipo) para montar listas, operadores e validações.
Duas fontes, da mais barata para a mais completa:

1. a última execução do fluxo (``schema_from_run``): lê só o esquema da tabela gravada;
2. uma prévia (``preview_input_schema``): executa **somente** as etapas anteriores à ferramenta, numa
   pasta temporária apagada no fim — nada é publicado no Data Lake nem gera Dossiê.
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Literal, cast

import polars as pl
from pydantic import BaseModel

from app.domain.models import GraphDefinition
from app.engine.tools import tipo_de

SAIDAS_SEM_TABELA = {"lake_publish", "dossier_export", "export_csv", "note"}


TipoColuna = Literal["texto", "inteiro", "decimal", "moeda", "data", "logico"]


class ColunaInfo(BaseModel):
    nome: str
    tipo: TipoColuna


class EsquemaEntrada(BaseModel):
    colunas: list[ColunaInfo]
    origem: Literal["ultima_execucao", "previa"]


def describe(schema: dict[str, pl.DataType]) -> list[ColunaInfo]:
    return [ColunaInfo(nome=n, tipo=cast(TipoColuna, tipo_de(t))) for n, t in schema.items()]


def merge_parent_schemas(schemas: list[dict[str, pl.DataType]]) -> dict[str, pl.DataType]:
    """Várias entradas (Unir tabelas, Dossiê) se juntam pelo nome: vale a união das colunas."""
    merged: dict[str, pl.DataType] = {}
    for s in schemas:
        for n, t in s.items():
            merged.setdefault(n, t)
    return merged


def schema_from_run(db_path: Path, parent_ids: list[str]) -> dict[str, pl.DataType]:
    from app.engine.store import DuckDBAuditStore, _sanitize_table_name

    schemas = []
    with DuckDBAuditStore(db_path) as store:
        for pid in parent_ids:
            table = _sanitize_table_name(pid, "approved")
            schemas.append(dict(store.conn.sql(f'SELECT * FROM "{table}" LIMIT 0').pl().schema))
    return merge_parent_schemas(schemas)


def ancestors(graph: GraphDefinition, node_id: str) -> set[str]:
    parents: dict[str, list[str]] = {}
    for e in graph.edges:
        parents.setdefault(e.target, []).append(e.source)
    found: set[str] = set()
    stack = list(parents.get(node_id, []))
    while stack:
        nid = stack.pop()
        if nid not in found:
            found.add(nid)
            stack.extend(parents.get(nid, []))
    return found


def preview_input_schema(graph: GraphDefinition, node_id: str) -> dict[str, pl.DataType]:
    """Executa só as etapas anteriores à ferramenta e devolve as colunas que chegam a ela."""
    from app.engine.executor import execute_graph

    parent_ids = [e.source for e in graph.edges if e.target == node_id]
    if not parent_ids:
        raise ValueError("Ligue uma etapa anterior a esta ferramenta para ver as colunas.")
    keep = ancestors(graph, node_id)
    sub = graph.model_copy(
        update={
            "nodes": [n for n in graph.nodes if n.id in keep and n.type not in SAIDAS_SEM_TABELA],
            "edges": [e for e in graph.edges if e.source in keep and e.target in keep],
        }
    )
    tmp = Path(tempfile.mkdtemp(prefix="fiscow_previa_"))
    try:
        run = execute_graph(sub, runs_dir=tmp)
        return schema_from_run(tmp / f"{run.run_id}.duckdb", parent_ids)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
