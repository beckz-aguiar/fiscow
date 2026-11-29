"""Validação de DAG e ordenação topológica determinística (Algoritmo de Kahn)."""

from __future__ import annotations

from collections import defaultdict

from app.domain.models import GraphDefinition, NodeDefinition


class GraphValidationError(ValueError):
    """Erro estrutural na definição do grafo fiscal."""


class CycleDetectedError(GraphValidationError):
    """Erro lançado quando o grafo contém ciclo (não é um DAG válido)."""


def topological_sort_graph(
    graph: GraphDefinition,
) -> tuple[list[NodeDefinition], dict[str, list[str]]]:
    """Valida a integridade do DAG e retorna (nós ordenados, mapa de pais por nó)."""
    if not graph.nodes:
        raise GraphValidationError("O grafo não possui nenhum nó para execução.")

    nodes_by_id: dict[str, NodeDefinition] = {}
    for node in graph.nodes:
        if node.id in nodes_by_id:
            raise GraphValidationError(f"Identificador de nó duplicado: '{node.id}'.")
        nodes_by_id[node.id] = node

    in_degree: dict[str, int] = {node_id: 0 for node_id in nodes_by_id}
    children: dict[str, list[str]] = defaultdict(list)
    parents: dict[str, list[str]] = {node_id: [] for node_id in nodes_by_id}

    seen_edges: set[tuple[str, str]] = set()
    for edge in graph.edges:
        if edge.source not in nodes_by_id:
            raise GraphValidationError(
                f"Aresta '{edge.id}' aponta para nó de origem inexistente: '{edge.source}'."
            )
        if edge.target not in nodes_by_id:
            raise GraphValidationError(
                f"Aresta '{edge.id}' aponta para nó de destino inexistente: '{edge.target}'."
            )
        if edge.source == edge.target:
            raise CycleDetectedError(f"Auto-ciclo detectado no nó '{edge.source}'.")

        pair = (edge.source, edge.target)
        if pair in seen_edges:
            continue
        seen_edges.add(pair)

        children[edge.source].append(edge.target)
        parents[edge.target].append(edge.source)
        in_degree[edge.target] += 1

    # Ordenação determinística (desempate alfabético por node.id)
    ready = sorted([nid for nid, deg in in_degree.items() if deg == 0])
    ordered_ids: list[str] = []

    while ready:
        current = ready.pop(0)
        ordered_ids.append(current)
        for nxt in sorted(children[current]):
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                ready.append(nxt)
                ready.sort()

    if len(ordered_ids) != len(nodes_by_id):
        cyclic_nodes = sorted(set(nodes_by_id) - set(ordered_ids))
        raise CycleDetectedError(
            f"Ciclo detectado no grafo envolvendo os nós: {', '.join(cyclic_nodes)}."
        )

    for node_id in parents:
        parents[node_id].sort()

    return ([nodes_by_id[nid] for nid in ordered_ids], parents)
