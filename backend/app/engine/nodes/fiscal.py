"""Etapa de conferência fiscal (Conferir impostos)."""

from __future__ import annotations

import time

from app.domain.models import (
    NodeDefinition,
    NodeExecutionSummary,
)
from app.engine.conferencia import apply_rule_pack
from app.engine.manifest import canonical_sha256
from app.engine.nodes.base import RunContext, read_parent_dataframe, register
from app.engine.store import DuckDBAuditStore
from app.rules.loader import load_rule_pack


def _execute_legal_rule_apply(
    node: NodeDefinition,
    parent_ids: list[str],
    store: DuckDBAuditStore,
) -> NodeExecutionSummary:
    """Caixa "Conferir impostos": aplica um pacote editável de conferências (Specs 0004 e 0015).

    A lógica fica em ``app.engine.conferencia`` (dado ausente não vira zero; vigência aplicada).
    """
    start = time.perf_counter()
    input_df = read_parent_dataframe(node, parent_ids, store)
    pack = load_rule_pack(str(node.config.get("rule_pack", "exemplo_revisao_icms")))
    result = apply_rule_pack(input_df, pack)
    # Hash do conteúdo do pacote: distingue edições do usuário com a mesma versão (manifesto)
    conteudo = pack.model_dump(mode="json", exclude={"origem", "editado_em"})
    result.metrics["pack_sha256"] = canonical_sha256(conteudo)
    store.save_node_tables(node.id, result.approved, result.excluded)
    # Cópia do pacote aplicado: o link da faixa abre a regra como estava neste cálculo
    store.save_rule_pack_snapshot(
        node.id,
        pack.pack_id,
        pack.versao,
        str(result.metrics["pack_sha256"]),
        pack.model_dump_json(),
    )
    return NodeExecutionSummary(
        node_id=node.id,
        node_type=node.type,
        label=node.label,
        descricao_simples=node.descricao_simples,
        base_legal=node.base_legal,
        input_count=input_df.height,
        approved_count=result.approved.height,
        excluded_count=result.excluded.height,
        duration_ms=round((time.perf_counter() - start) * 1000, 2),
        metrics=result.metrics,
        applied_rules=result.applied_rules or pack.regras,
    )


@register("legal_rule_apply")
def _run_legal_rule_apply(
    node: NodeDefinition, parent_ids: list[str], ctx: RunContext
) -> NodeExecutionSummary:
    return _execute_legal_rule_apply(node, parent_ids, ctx.store)
