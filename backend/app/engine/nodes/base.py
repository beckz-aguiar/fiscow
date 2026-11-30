"""Registro de etapas (plugins) do executor — Spec 0016, B-253 e B-254.

Cada tipo de etapa se registra uma vez com ``@register``, declarando:

* como executa (``executar(node, parent_ids, ctx)``);
* quantas entradas aceita: ``"nenhuma"`` (entradas de dados), ``"uma"`` ou ``"varias"``;
* portas de entrada nomeadas (``portas``), para ferramentas como o Join, em que cada ligação
  precisa dizer em qual entrada chega (``EdgeDefinition.target_handle``).

O executor não conhece os tipos: ele consulta o registro (Constituição Art. IV §2). Uma etapa nova
é um módulo em ``engine/nodes/`` com o seu ``@register``, sem mexer no executor.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

import polars as pl

from app.domain.models import (
    BrandTheme,
    DossierResult,
    GraphDefinition,
    ManifestInput,
    NodeDefinition,
    NodeExecutionSummary,
)
from app.engine.dag import GraphValidationError
from app.engine.store import DuckDBAuditStore

Entradas = Literal["nenhuma", "uma", "varias"]


@dataclass
class RunContext:
    """O que uma etapa pode consultar sobre a execução em andamento."""

    graph: GraphDefinition
    run_id: str
    executed_at: str
    execution_order: list[str]
    store: DuckDBAuditStore
    summaries: dict[str, NodeExecutionSummary] = field(default_factory=dict)
    brand_theme: BrandTheme | None = None
    lake_dir: str | None = None
    dossier: DossierResult | None = None
    #: Arquivos lidos pelas etapas de entrada (nome + SHA-256), para o manifesto
    entradas: list[ManifestInput] = field(default_factory=list)


Executor = Callable[[NodeDefinition, list[str], RunContext], NodeExecutionSummary]


@dataclass(frozen=True)
class NodeSpec:
    tipo: str
    executar: Executor
    entradas: Entradas = "uma"
    portas: tuple[str, ...] = ()


NODE_SPECS: dict[str, NodeSpec] = {}


def register(
    tipo: str, *, entradas: Entradas = "uma", portas: tuple[str, ...] = ()
) -> Callable[[Executor], Executor]:
    def deco(fn: Executor) -> Executor:
        if tipo in NODE_SPECS:
            raise RuntimeError(f"Tipo de etapa registrado duas vezes: '{tipo}'.")
        NODE_SPECS[tipo] = NodeSpec(tipo=tipo, executar=fn, entradas=entradas, portas=portas)
        return fn

    return deco


def get_spec(tipo: str) -> NodeSpec:
    spec = NODE_SPECS.get(tipo)
    if spec is None:
        raise GraphValidationError(f"Tipo de nó desconhecido: '{tipo}'.")
    return spec


def validate_inputs(graph: GraphDefinition) -> None:
    """Confere, antes de executar, se cada etapa recebe as entradas que declara."""
    by_id = {n.id: n for n in graph.nodes}
    incoming: dict[str, list[str | None]] = {n.id: [] for n in graph.nodes}
    for edge in graph.edges:
        if edge.target in incoming:
            incoming[edge.target].append(edge.target_handle)
    for node_id, handles in incoming.items():
        node = by_id[node_id]
        spec = get_spec(node.type)
        if spec.entradas == "nenhuma" and handles:
            raise GraphValidationError(
                f"A etapa '{node.label}' é uma entrada de dados e não recebe ligações de outras "
                "etapas. Remova a ligação que chega a ela."
            )
        if spec.portas:
            faltam = [p for p in spec.portas if handles.count(p) == 0]
            repetidas = sorted({p for p in spec.portas if handles.count(p) > 1})
            soltas = [h for h in handles if h not in spec.portas]
            if faltam or repetidas or soltas:
                raise GraphValidationError(
                    f"A etapa '{node.label}' precisa de uma ligação em cada entrada "
                    f"({', '.join(spec.portas)})."
                    + (f" Falta: {', '.join(faltam)}." if faltam else "")
                    + (f" Repetida: {', '.join(repetidas)}." if repetidas else "")
                    + (" Há ligação sem entrada definida." if soltas else "")
                )
        elif spec.entradas == "uma" and len(handles) > 1:
            raise GraphValidationError(
                f"A etapa '{node.label}' recebe {len(handles)} ligações, mas trabalha com uma "
                "tabela só. Para juntar tabelas, ligue-as antes a uma ferramenta "
                "'Unir tabelas'."
            )


def read_parent_dataframe(
    node: NodeDefinition, parent_ids: list[str], store: DuckDBAuditStore
) -> pl.DataFrame:
    """Tabela de entrada de uma etapa de entrada única."""
    if not parent_ids:
        raise GraphValidationError(
            f"A ferramenta '{node.label}' precisa de uma etapa anterior ligada a ela."
        )
    if len(parent_ids) > 1:
        raise GraphValidationError(
            f"A ferramenta '{node.label}' recebe mais de uma ligação. Use 'Unir tabelas' antes."
        )
    return store.read_node_table(parent_ids[0], kind="approved")


def read_parent_frames(
    node: NodeDefinition, parent_ids: list[str], store: DuckDBAuditStore
) -> list[pl.DataFrame]:
    """Tabelas de entrada de uma etapa de várias entradas, na ordem das ligações."""
    if not parent_ids:
        raise GraphValidationError(
            f"A ferramenta '{node.label}' precisa de pelo menos uma etapa anterior ligada a ela."
        )
    return [store.read_node_table(pid, kind="approved") for pid in parent_ids]
