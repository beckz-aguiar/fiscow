"""Migrações do formato do fluxo salvo (`.fiscow.json`) — Spec 0016, B-251.

Cada versão do formato tem um número (`schema_version`). Fluxos antigos são convertidos, passo a
passo, para a versão atual antes da validação. As funções trabalham sobre o dicionário bruto do
JSON e são puras e determinísticas: o mesmo arquivo sempre vira o mesmo fluxo, com os mesmos avisos.

Versões:

* **1** (até a 0.2.4, sem o campo): uma etapa com várias entradas empilhava as tabelas sem avisar.
* **2** (0.2.5): várias entradas só na ferramenta **Unir tabelas** (`union`) e no Dossiê. A migração
  insere uma "Unir tabelas" antes de cada etapa que recebia mais de uma entrada. O resultado é o
  mesmo de antes (as tabelas continuam empilhadas pelo nome das colunas), só que agora visível.
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from typing import Any

GRAPH_SCHEMA_VERSION = 2

#: Tipos de etapa que aceitam várias entradas no formato 2
MULTI_INPUT_TYPES = frozenset({"union", "dossier_export"})

Migration = Callable[[dict[str, Any], list[str]], dict[str, Any]]


class FlowVersionError(ValueError):
    """Fluxo salvo numa versão do formato que este Fiscow não conhece."""


def _unique_id(base: str, used: set[str]) -> str:
    candidate, n = base, 2
    while candidate in used:
        candidate = f"{base}_{n}"
        n += 1
    used.add(candidate)
    return candidate


def _v1_to_v2(graph: dict[str, Any], avisos: list[str]) -> dict[str, Any]:
    nodes: list[dict[str, Any]] = list(graph.get("nodes") or [])
    edges: list[dict[str, Any]] = list(graph.get("edges") or [])
    by_id = {str(n.get("id")): n for n in nodes if isinstance(n, dict)}
    used_nodes = set(by_id)
    used_edges = {str(e.get("id")) for e in edges if isinstance(e, dict)}

    incoming: dict[str, list[dict[str, Any]]] = {}
    for edge in edges:
        if isinstance(edge, dict):
            incoming.setdefault(str(edge.get("target")), []).append(edge)

    new_nodes: list[dict[str, Any]] = []
    new_edges: list[dict[str, Any]] = []
    for node_id, node in by_id.items():
        entradas = incoming.get(node_id, [])
        if len(entradas) < 2 or node.get("type") in MULTI_INPUT_TYPES:
            continue
        uniao_id = _unique_id(f"uniao_{node_id}", used_nodes)
        pos = node.get("position") or {}
        new_nodes.append(
            {
                "id": uniao_id,
                "type": "union",
                "label": "Unir tabelas",
                "descricao_simples": (
                    "Inserida ao abrir um fluxo antigo: junta as entradas que antes chegavam "
                    "direto à etapa seguinte."
                ),
                "config": {"coluna_origem": False},
                "position": {
                    "x": float(pos.get("x", 0.0)) - 220.0,
                    "y": float(pos.get("y", 0.0)),
                },
            }
        )
        for edge in entradas:
            edge["target"] = uniao_id
            edge.pop("target_handle", None)
        new_edges.append(
            {
                "id": _unique_id(f"e_{uniao_id}_{node_id}", used_edges),
                "source": uniao_id,
                "target": node_id,
            }
        )
        label = node.get("label") or node_id
        avisos.append(
            f"A etapa '{label}' recebia {len(entradas)} entradas, que eram empilhadas sem aviso. "
            "Foi incluída uma ferramenta 'Unir tabelas' antes dela, com o mesmo resultado."
        )

    graph["nodes"] = nodes + new_nodes
    graph["edges"] = edges + new_edges
    return graph


MIGRATIONS: dict[int, Migration] = {1: _v1_to_v2}


def migrate_graph_dict(raw: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Converte o JSON de um fluxo para a versão atual. Devolve (fluxo, avisos)."""
    graph = copy.deepcopy(raw)
    version = graph.get("schema_version", 1)
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise FlowVersionError(f"Versão do formato do fluxo inválida: {version!r}.")
    if version > GRAPH_SCHEMA_VERSION:
        raise FlowVersionError(
            f"Este fluxo foi salvo por uma versão mais nova do Fiscow (formato {version}; "
            f"esta versão lê até o {GRAPH_SCHEMA_VERSION}). Atualize o Fiscow para abri-lo."
        )
    avisos: list[str] = []
    while version < GRAPH_SCHEMA_VERSION:
        graph = MIGRATIONS[version](graph, avisos)
        version += 1
    graph["schema_version"] = GRAPH_SCHEMA_VERSION
    return graph, avisos
