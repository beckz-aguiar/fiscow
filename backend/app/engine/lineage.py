"""Linhagem de um registro ("De onde veio?") e motivos de exclusão — Spec 0003, H4/H5.

A linhagem é reconstruída de forma determinística a partir das tabelas já gravadas na
execução: para cada caixa, na ordem de execução, verifica se a linha (identificada pela
chave de origem) está entre os resultantes, entre os excluídos ou se foi resumida.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from app.engine.store import DuckDBAuditStore, _sanitize_table_name

LineageStatus = Literal["seguiu", "separado", "resumido", "nao_chegou", "sem_dados"]

#: Chaves de origem aceitas, na ordem de preferência.
KEY_SETS: tuple[tuple[str, ...], ...] = (("chave_nfe", "n_item"), ("arquivo", "linha"))
DETAIL_COLUMNS = (
    "situacao_fiscal",
    "regra_titulo",
    "dispositivo_legal",
    "tributo",
    "base_calculo",
    "aliquota_aplicada",
    "aliquota_esperada",
    "valor_destacado",
    "valor_esperado",
    "diferenca",
)


class LineageStep(BaseModel):
    node_id: str
    label: str
    node_type: str
    status: LineageStatus
    motivo: str = ""
    regra_id: str = ""
    detalhes: dict[str, Any] = Field(default_factory=dict)


class LineageResponse(BaseModel):
    run_id: str
    chave: dict[str, Any]
    origem: dict[str, Any] = Field(default_factory=dict)
    passos: list[LineageStep]


class ExclusionReason(BaseModel):
    motivo: str
    regra_id: str
    quantidade: int


def _columns(store: DuckDBAuditStore, table: str) -> list[str]:
    rows = store.conn.execute(
        "SELECT column_name FROM information_schema.columns WHERE table_name = ?", [table]
    ).fetchall()
    return [str(r[0]) for r in rows]


def _find(
    store: DuckDBAuditStore, table: str, key: dict[str, Any], extra: list[str]
) -> dict[str, Any] | None:
    cols = _columns(store, table)
    if not cols or not set(key).issubset(cols):
        return None
    where = " AND ".join(f'"{col}" = ?' for col in key)
    select = ", ".join(f'"{c}"' for c in extra if c in cols) or "1"
    cursor = store.conn.execute(
        f'SELECT {select} FROM "{table}" WHERE {where} LIMIT 1', list(key.values())
    )
    row = cursor.fetchone()
    if row is None:
        return {}
    names = [d[0] for d in cursor.description] if cursor.description else []
    return {n: (float(v) if hasattr(v, "as_tuple") else v) for n, v in zip(names, row, strict=False)
            if n != "1"}


def trace_record(store: DuckDBAuditStore, run_id: str, key: dict[str, Any]) -> LineageResponse:
    """Percorre as caixas na ordem de execução e diz o que aconteceu com a linha em cada uma."""
    if not any(set(ks) == set(key) for ks in KEY_SETS):
        raise ValueError("Informe chave_nfe + n_item (NF-e) ou arquivo + linha (SPED).")
    _rid, _at, graph, order, summaries = store.load_run_state()
    nodes = {n.id: n for n in graph.nodes}
    steps: list[LineageStep] = []
    origem: dict[str, Any] = {}
    reached = True

    for node_id in order:
        node = nodes.get(node_id)
        summary = summaries.get(node_id)
        if node is None or summary is None or node.type == "note":
            continue
        base = {"node_id": node_id, "label": node.label, "node_type": node.type}
        if not reached:
            steps.append(LineageStep(**base, status="nao_chegou"))
            continue

        approved_table = _sanitize_table_name(node_id, "approved")
        excluded_table = _sanitize_table_name(node_id, "excluded")
        hit = _find(store, approved_table, key, ["arquivo", *DETAIL_COLUMNS])
        if hit is None:
            # A tabela de saída não tem a chave: a caixa resume (agrupa) os dados
            steps.append(LineageStep(**base, status="resumido"))
            reached = False
            continue
        if hit:
            if not origem and "arquivo" in hit:
                origem = {"arquivo": hit.pop("arquivo")}
            hit.pop("arquivo", None)
            steps.append(LineageStep(**base, status="seguiu", detalhes=hit))
            continue
        excluded = _find(store, excluded_table, key, ["motivo_exclusao", "regra_id", "arquivo"])
        if excluded:
            if not origem and excluded.get("arquivo"):
                origem = {"arquivo": excluded["arquivo"]}
            steps.append(
                LineageStep(
                    **base,
                    status="separado",
                    motivo=str(excluded.get("motivo_exclusao") or ""),
                    regra_id=str(excluded.get("regra_id") or ""),
                )
            )
        else:
            steps.append(LineageStep(**base, status="sem_dados"))
        reached = False

    return LineageResponse(run_id=run_id, chave=key, origem=origem, passos=steps)


def exclusion_reasons(store: DuckDBAuditStore, node_id: str) -> list[ExclusionReason]:
    """Quantidade de registros excluídos por motivo (alimenta o funil de aprovação)."""
    table = _sanitize_table_name(node_id, "excluded")
    cols = _columns(store, table)
    if "motivo_exclusao" not in cols:
        return []
    regra = '"regra_id"' if "regra_id" in cols else "''"
    rows = store.conn.execute(
        f'SELECT COALESCE("motivo_exclusao", \'Sem motivo informado\') AS motivo, '
        f"COALESCE({regra}, '') AS regra, COUNT(*) AS n FROM \"{table}\" "
        "GROUP BY 1, 2 ORDER BY n DESC, motivo"
    ).fetchall()
    return [
        ExclusionReason(motivo=str(r[0]), regra_id=str(r[1]), quantidade=int(r[2])) for r in rows
    ]
