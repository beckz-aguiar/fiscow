"""Etapas do fluxo como plugins (Spec 0016). Importar o pacote registra todas as etapas."""

from app.engine.nodes import fiscal, ingest, output, transform
from app.engine.nodes.base import NODE_SPECS, NodeSpec, RunContext, get_spec, register

__all__ = [
    "NODE_SPECS",
    "NodeSpec",
    "RunContext",
    "fiscal",
    "get_spec",
    "ingest",
    "output",
    "register",
    "transform",
]
