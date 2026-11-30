"""Manifesto de execução (Constituição Art. I §3; Spec 0016, B-252).

Reúne, numa estrutura só: hash SHA-256 de cada arquivo de entrada, versão do Fiscow,
``pack_id@versao`` (e o hash do conteúdo) de cada pacote de regras aplicado, o grafo serializado com
o seu hash, a ordem de execução, as contagens de cada etapa e o horário. Fica gravado no DuckDB da
própria execução, então some junto com ela na retenção ou em "Apagar dados desta análise".

Privacidade: guarda só o **nome** dos arquivos, nunca o caminho completo (que pode conter o nome
do usuário do Windows). Não guarda conteúdo de documentos.
"""

from __future__ import annotations

import hashlib
import json
import platform
from importlib.metadata import PackageNotFoundError, version
from typing import Any

from app import __version__
from app.domain.models import (
    GraphDefinition,
    ManifestInput,
    ManifestRulePack,
    ManifestStep,
    NodeExecutionSummary,
    RunManifest,
)


def canonical_sha256(payload: Any) -> str:
    """SHA-256 de um JSON canônico (chaves ordenadas, sem espaços): mesmo conteúdo, mesmo hash."""
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _pkg(name: str) -> str:
    try:
        return version(name)
    except PackageNotFoundError:
        return "?"


def build_manifest(
    *,
    graph: GraphDefinition,
    run_id: str,
    executed_at: str,
    execution_order: list[str],
    summaries: dict[str, NodeExecutionSummary],
    entradas: list[ManifestInput],
) -> RunManifest:
    grafo = graph.model_dump(mode="json")
    pacotes = [
        ManifestRulePack(
            node_id=s.node_id,
            pack_id=str(s.metrics.get("pack_id", "")),
            versao=str(s.metrics.get("pack_versao", "")),
            origem=str(s.metrics.get("pack_origem", "")),
            sha256=str(s.metrics.get("pack_sha256", "")),
        )
        for nid in execution_order
        if (s := summaries.get(nid)) is not None and s.node_type == "legal_rule_apply"
    ]
    etapas = [
        ManifestStep(
            node_id=s.node_id,
            tipo=s.node_type,
            entrada=s.input_count,
            resultantes=s.approved_count,
            excluidos=s.excluded_count,
        )
        for nid in execution_order
        if (s := summaries.get(nid)) is not None
    ]
    return RunManifest(
        run_id=run_id,
        executado_em=executed_at,
        fiscow_versao=__version__,
        schema_version=graph.schema_version,
        grafo_sha256=canonical_sha256(grafo),
        grafo=grafo,
        ordem_execucao=execution_order,
        entradas=entradas,
        pacotes_regras=pacotes,
        etapas=etapas,
        ambiente={
            "python": platform.python_version(),
            "sistema": f"{platform.system()} {platform.release()}",
            "polars": _pkg("polars"),
            "duckdb": _pkg("duckdb"),
            "pydantic": _pkg("pydantic"),
        },
    )
