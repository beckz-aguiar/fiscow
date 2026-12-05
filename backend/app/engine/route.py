"""Rota de tratamento de uma tabela (Spec 0005, H2).

A rota é reconstruída de forma determinística a partir do grafo executado: as origens (arquivos e
hashes), cada caixa percorrida até a tabela, o que ela fez (em linguagem simples), as regras e
versões dos pacotes, e as contagens de entrada, saída e exclusão. Contém apenas metadados — nunca
o conteúdo dos documentos (Constituição, Art. II).
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app import __version__
from app.domain.models import FilterCondition, GraphDefinition, NodeExecutionSummary

OPERATOR_TEXT = {
    "eq": "igual a",
    "neq": "diferente de",
    "in": "está entre",
    "not_in": "não está entre",
    "gt": "maior que",
    "gte": "maior ou igual a",
    "lt": "menor que",
    "lte": "menor ou igual a",
    "is_null": "vazio",
    "not_null": "preenchido",
    "contains": "contém",
}

NODE_PURPOSE = {
    "ingest_nfe_xml": "Leu as notas fiscais (XML) e fez o check-up de integridade.",
    "ingest_sped": (
        "Leu o arquivo SPED e entregou a tabela de um registro, com as validações do Guia."
    ),
    "ingest_database": "Leu uma tabela de um banco de dados SQLite, somente leitura.",
    "ingest_parquet": "Leu arquivos Parquet (um arquivo ou uma pasta), somente leitura.",
    "ingest_csv": "Leu arquivos CSV (um arquivo ou uma pasta) como texto, somente leitura.",
    "formula": "Criou ou recalculou colunas com fórmulas.",
    "select_columns": "Escolheu, ordenou, renomeou ou converteu colunas.",
    "sort_rows": "Ordenou as linhas.",
    "rank_rows": "Calculou a posição de cada linha num ranking.",
    "data_cleaning": "Limpou os dados com os tratamentos escolhidos.",
    "audit_filter": (
        "Separou os registros que atendem às condições; o resto foi para a Trilha de Exclusões."
    ),
    "legal_rule_apply": "Conferiu o imposto de cada item com a alíquota prevista na regra legal.",
    "group_aggregate": "Resumiu os registros somando os valores por categoria.",
    "sql_transform": (
        "Transformou os dados com uma consulta SQL somente-leitura (ambiente isolado)."
    ),
    "export_csv": "Preparou uma planilha CSV.",
    "dossier_export": "Montou o Dossiê com a memória de cálculo.",
    "lake_publish": "Gravou a tabela tratada no Data Lake (Parquet), com CPF mascarado.",
}


class RotaOrigem(BaseModel):
    tipo: str
    referencia: str
    sha256: str = ""
    detalhes: str = ""


class RotaPasso(BaseModel):
    ordem: int
    node_id: str
    tipo: str
    titulo: str
    o_que_fez: str
    configuracao: list[str] = Field(default_factory=list)
    regras: list[str] = Field(default_factory=list)
    entradas: int
    saidas: int
    excluidos: int
    duracao_ms: float


class RotaTratamento(BaseModel):
    tabela: str = ""
    fluxo_id: str
    fluxo_nome: str
    run_id: str
    gerada_em: str
    versao_fiscow: str = Field(default_factory=lambda: __version__)
    origens: list[RotaOrigem]
    passos: list[RotaPasso]
    linhas: int = 0
    colunas: list[str] = Field(default_factory=list)


def _describe_config(node_type: str, config: dict[str, Any], metrics: dict[str, Any]) -> list[str]:
    if node_type == "ingest_nfe_xml":
        return [f"Origem: {config.get('source_dir', 'fixtures/nfe')}"]
    if node_type == "formula":
        return [f"{f.get('coluna')} = {f.get('expressao')}" for f in config.get("formulas", [])]
    if node_type == "sort_rows":
        return [
            f"{c.get('coluna')} ({'decrescente' if c.get('direcao') == 'desc' else 'crescente'})"
            for c in config.get("ordenacao", [])
        ]
    if node_type == "rank_rows":
        grupos = ", ".join(config.get("grupos") or []) or "geral"
        empate = config.get("empate", "competicao")
        return [f"Ranking de {config.get('coluna')} por {grupos} (empates: {empate})"]
    if node_type == "data_cleaning":
        return [str(op.get("tipo")) for op in config.get("operacoes", [])]
    if node_type == "ingest_database":
        return [
            f"Banco: {metrics.get('banco', config.get('db_path', ''))}",
            f"Tabela: {config.get('table', '')}",
        ]
    if node_type == "ingest_parquet":
        return [
            f"Arquivo ou pasta: {metrics.get('caminho', config.get('source_path', ''))}",
            f"Arquivos lidos: {metrics.get('arquivos_lidos', 0)}",
        ]
    if node_type == "ingest_csv":
        return [
            f"Arquivo ou pasta: {metrics.get('caminho', config.get('source_path', ''))}",
            f"Arquivos lidos: {metrics.get('arquivos_lidos', 0)}",
            f"Separador: {metrics.get('separador', '')} · codificação: "
            f"{metrics.get('codificacao', '')}",
        ]
    if node_type == "ingest_sped":
        return [
            f"Arquivo: {metrics.get('arquivo', config.get('source_path', 'exemplo'))}",
            f"Registro levado ao fluxo: {config.get('registro', 'C170')}",
        ]
    if node_type == "audit_filter":
        lines = []
        for raw in config.get("conditions", []) or []:
            cond = FilterCondition.model_validate(raw)
            valor = ", ".join(map(str, cond.valor)) if isinstance(cond.valor, list) else cond.valor
            texto = f"Mantém quando {cond.campo} {OPERATOR_TEXT.get(cond.operador, cond.operador)}"
            if cond.operador not in {"is_null", "not_null"}:
                texto += f" {valor}"
            lines.append(texto)
        return lines or ["Sem condições (tudo segue)."]
    if node_type == "legal_rule_apply":
        return [
            f"Pacote de conferência: {metrics.get('pack_nome', config.get('rule_pack'))} "
            f"(versão {metrics.get('pack_versao', '?')}"
            + (
                ", editado pelo usuário)"
                if metrics.get("pack_origem") in {"editado", "novo"}
                else ")"
            )
        ]
    if node_type == "group_aggregate":
        cols = config.get("group_by", [])
        return [f"Agrupado por: {', '.join(map(str, cols)) if isinstance(cols, list) else cols}"]
    if node_type == "sql_transform":
        return [f"Consulta: {str(config.get('sql', ''))[:400]}"]
    if node_type == "lake_publish":
        return [f"Tabela: {metrics.get('tabela', config.get('table_name', ''))}"]
    return []


def ancestors_in_order(
    target: str, parents_map: dict[str, list[str]], execution_order: list[str]
) -> list[str]:
    """Caixas que levam até `target` (inclusive), na ordem de execução."""
    seen: set[str] = set()
    stack = [target]
    while stack:
        node = stack.pop()
        if node in seen:
            continue
        seen.add(node)
        stack.extend(parents_map.get(node, []))
    return [nid for nid in execution_order if nid in seen]


def parents_from_graph(graph: GraphDefinition) -> dict[str, list[str]]:
    parents: dict[str, list[str]] = {n.id: [] for n in graph.nodes}
    for edge in sorted(graph.edges, key=lambda e: (e.target, e.source)):
        parents.setdefault(edge.target, []).append(edge.source)
    return parents


def build_route(
    *,
    graph: GraphDefinition,
    run_id: str,
    executed_at: str,
    execution_order: list[str],
    summaries: dict[str, NodeExecutionSummary],
    target_node: str | None = None,
) -> RotaTratamento:
    """Monta a rota até `target_node` (ou de todo o fluxo, se None)."""
    nodes = {n.id: n for n in graph.nodes}
    order = (
        ancestors_in_order(target_node, parents_from_graph(graph), execution_order)
        if target_node
        else list(execution_order)
    )
    origens: list[RotaOrigem] = []
    passos: list[RotaPasso] = []
    for node_id in order:
        node = nodes.get(node_id)
        summary = summaries.get(node_id)
        if node is None or summary is None or node.type == "note":
            continue
        metrics = summary.metrics
        if node.type == "ingest_nfe_xml":
            origens.append(
                RotaOrigem(
                    tipo="Notas fiscais (XML NF-e)",
                    referencia=str(node.config.get("source_dir", "fixtures/nfe")),
                    sha256=str(metrics.get("lote_sha256", "")),
                    detalhes=f"{metrics.get('arquivos_lidos', 0)} arquivo(s), "
                    f"{metrics.get('notas_unicas', 0)} nota(s)",
                )
            )
        elif node.type == "ingest_database":
            origens.append(
                RotaOrigem(
                    tipo="Banco de dados SQLite",
                    referencia=str(metrics.get("banco", "")),
                    sha256=str(metrics.get("sha256", "")),
                    detalhes=(
                        f"Tabela {metrics.get('tabela', '')} · {metrics.get('linhas', 0)} linha(s)"
                    ),
                )
            )
        elif node.type == "ingest_parquet":
            origens.append(
                RotaOrigem(
                    tipo="Arquivos Parquet",
                    referencia=str(metrics.get("caminho", node.config.get("source_path", ""))),
                    sha256=str(metrics.get("lote_sha256", "")),
                    detalhes=(
                        f"{metrics.get('arquivos_lidos', 0)} arquivo(s) · "
                        f"{metrics.get('linhas', 0)} linha(s)"
                    ),
                )
            )
        elif node.type == "ingest_csv":
            origens.append(
                RotaOrigem(
                    tipo="Arquivos CSV",
                    referencia=str(metrics.get("caminho", node.config.get("source_path", ""))),
                    sha256=str(metrics.get("lote_sha256", "")),
                    detalhes=(
                        f"{metrics.get('arquivos_lidos', 0)} arquivo(s) · "
                        f"{metrics.get('linhas', 0)} linha(s)"
                    ),
                )
            )
        elif node.type == "ingest_sped":
            origens.append(
                RotaOrigem(
                    tipo=str(metrics.get("sped_nome", "Arquivo SPED")),
                    referencia=str(metrics.get("arquivo", node.config.get("source_path", ""))),
                    sha256=str(metrics.get("sha256", "")),
                    detalhes=(
                        f"Período {metrics.get('periodo', '')} · "
                        f"registro {metrics.get('registro', '')}"
                    ),
                )
            )
        regras = (
            [f"{r.titulo} — {r.dispositivo_legal}" for r in summary.applied_rules]
            if node.type == "legal_rule_apply"
            else []
        )
        passos.append(
            RotaPasso(
                ordem=len(passos) + 1,
                node_id=node_id,
                tipo=node.type,
                titulo=node.label,
                o_que_fez=NODE_PURPOSE.get(node.type, node.descricao_simples),
                configuracao=_describe_config(node.type, node.config, metrics),
                regras=regras,
                entradas=summary.input_count,
                saidas=summary.approved_count,
                excluidos=summary.excluded_count,
                duracao_ms=summary.duration_ms,
            )
        )
    return RotaTratamento(
        fluxo_id=graph.graph_id,
        fluxo_nome=graph.name,
        run_id=run_id,
        gerada_em=executed_at,
        origens=origens,
        passos=passos,
    )
