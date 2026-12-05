"""Seções didáticas do Dossiê (Spec 0005, H3): rota de tratamento, tabelas tratadas e glossário.

Mantidas fora de `dossier.py` para o Dossiê continuar modular. O glossário vem do mesmo arquivo
usado pela interface (`frontend/src/content/glossario.json`), garantindo os mesmos termos.
"""

from __future__ import annotations

import html
import json
from functools import lru_cache
from typing import Any

from app.config import GLOSSARY_FILE
from app.domain.models import GraphDefinition, NodeExecutionSummary
from app.engine.route import RotaTratamento, build_route

#: Verbetes sempre úteis + verbetes por tipo de caixa presente no fluxo
_BASE_TERMS = ("trilha", "regra", "tabela_tratada")
_TERMS_BY_NODE = {
    "ingest_nfe_xml": ("nfe", "chave", "cfop", "cst", "data_quality"),
    "ingest_sped": ("sped", "registro", "bloco", "nivel"),
    "ingest_parquet": ("parquet",),
    "ingest_csv": ("csv",),
    "legal_rule_apply": (
        "base_calculo",
        "aliquota",
        "icms_esperado",
        "diferenca",
        "situacao_fiscal",
    ),
    "group_aggregate": ("agrupamento",),
}


@lru_cache(maxsize=1)
def _glossary() -> dict[str, dict[str, Any]]:
    try:
        data = json.loads(GLOSSARY_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(t["id"]): t for t in data.get("termos", [])}


def _terms_for(summaries: dict[str, NodeExecutionSummary]) -> list[dict[str, Any]]:
    wanted: list[str] = list(_BASE_TERMS)
    tributos = " ".join(str(s.metrics.get("tributo", "")) for s in summaries.values())
    for summary in summaries.values():
        wanted.extend(_TERMS_BY_NODE.get(summary.node_type, ()))
    if "ICMS" in tributos:
        wanted.append("icms")
    if "PIS" in tributos or "COFINS" in tributos:
        wanted.append("pis_cofins")
    glossary = _glossary()
    unique = list(dict.fromkeys(wanted))
    return [glossary[t] for t in unique if t in glossary]


#: Seções desta parte do Dossiê (todas, quando ninguém escolheu)
_TODAS = frozenset({"rota", "tabelas_tratadas", "glossario"})


def _route(
    graph: GraphDefinition,
    run_id: str,
    generated_at: str,
    execution_order: list[str],
    summaries: dict[str, NodeExecutionSummary],
) -> RotaTratamento:
    return build_route(
        graph=graph,
        run_id=run_id,
        executed_at=generated_at,
        execution_order=execution_order,
        summaries=summaries,
    )


def didactic_markdown(
    graph: GraphDefinition,
    run_id: str,
    generated_at: str,
    execution_order: list[str],
    summaries: dict[str, NodeExecutionSummary],
    incluir: frozenset[str] | None = None,
) -> list[str]:
    incluir = incluir if incluir is not None else _TODAS
    rota = _route(graph, run_id, generated_at, execution_order, summaries)
    lines: list[str] = ["## Rota de tratamento", ""] if "rota" in incluir else []
    for origem in rota.origens if "rota" in incluir else []:
        lines.append(
            f"- **Origem — {origem.tipo}:** {origem.referencia} ({origem.detalhes})"
            + (f" · SHA-256 `{origem.sha256[:16]}…`" if origem.sha256 else "")
        )
    for passo in rota.passos if "rota" in incluir else []:
        lines.append(
            f"{passo.ordem}. **{passo.titulo}** — {passo.o_que_fez} "
            f"({passo.entradas} → {passo.saidas}"
            + (f", {passo.excluidos} separados" if passo.excluidos else "")
            + ")"
        )
        lines.extend(f"   - {c}" for c in passo.configuracao)
    tabelas = [s for s in summaries.values() if s.node_type == "lake_publish"]
    if tabelas and "tabelas_tratadas" in incluir:
        lines.extend(["", "## Tabelas tratadas no Data Lake", ""])
        for t in tabelas:
            lines.append(
                f"- `{t.metrics.get('tabela')}`: "
                f"{t.metrics.get('linhas', t.approved_count)} linhas, "
                f"com rota de tratamento de {t.metrics.get('rota_passos', 0)} passos"
            )
    termos = _terms_for(summaries)
    if termos and "glossario" in incluir:
        lines.extend(["", "## Glossário", ""])
        lines.extend(f"- **{t['termo']}:** {t['simples']}" for t in termos)
    lines.append("")
    return lines


def didactic_html(
    graph: GraphDefinition,
    run_id: str,
    generated_at: str,
    execution_order: list[str],
    summaries: dict[str, NodeExecutionSummary],
    incluir: frozenset[str] | None = None,
) -> str:
    incluir = incluir if incluir is not None else _TODAS
    rota = _route(graph, run_id, generated_at, execution_order, summaries)
    esc = html.escape
    origens = "".join(
        "<li class='route-origin'>"
        f"<strong>Origem — {esc(o.tipo)}</strong>"
        f"<span class='sub'>{esc(o.referencia)} · {esc(o.detalhes)}"
        + (f" · SHA-256 <code>{esc(o.sha256[:16])}…</code>" if o.sha256 else "")
        + "</span></li>"
        for o in rota.origens
    )
    passos = "".join(
        "<li>"
        f"<strong>{p.ordem}. {esc(p.titulo)}</strong>"
        f"<span class='sub'>{esc(p.o_que_fez)} ({p.entradas} → {p.saidas}"
        + (f", {p.excluidos} separados" if p.excluidos else "")
        + ")</span>"
        + "".join(f"<span class='sub'>{esc(c)}</span>" for c in p.configuracao)
        + "</li>"
        for p in rota.passos
    )
    tabelas = [s for s in summaries.values() if s.node_type == "lake_publish"]
    tabelas_html = (
        "<section class='section'><h2>Tabelas tratadas no Data Lake</h2><ul class='route'>"
        + "".join(
            f"<li><strong><code>{esc(str(t.metrics.get('tabela', '')))}</code></strong>"
            f"<span class='sub'>{t.metrics.get('linhas', t.approved_count)} linhas · "
            "rota de tratamento "
            f"com {t.metrics.get('rota_passos', 0)} passos gravada ao lado da tabela</span></li>"
            for t in tabelas
        )
        + "</ul></section>"
        if tabelas and "tabelas_tratadas" in incluir
        else ""
    )
    termos = _terms_for(summaries)
    glossario_html = (
        "<section class='section'><h2>Glossário</h2><dl class='glossary'>"
        + "".join(f"<dt>{esc(t['termo'])}</dt><dd>{esc(t['simples'])}</dd>" for t in termos)
        + "</dl></section>"
        if termos and "glossario" in incluir
        else ""
    )
    rota_html = (
        "<section class='section'><h2>Rota de Tratamento</h2>"
        "<p class='sub'>De onde vieram os dados e o que foi feito com eles, passo a passo. "
        "Qualquer pessoa pode refazer a análise e chegar ao mesmo resultado.</p>"
        f"<ol class='route'>{origens}{passos}</ol></section>"
        if "rota" in incluir
        else ""
    )
    return f"{rota_html}{tabelas_html}{glossario_html}"


DIDACTIC_CSS = """
    .route { list-style: none; padding: 0; margin: 12px 0 0; display: grid; gap: 8px; }
    .route li { border: 1px solid var(--brand-border); border-radius: 10px; padding: 10px 12px;
                background: var(--brand-surface); display: flex; flex-direction: column; gap: 2px; }
    .route li.route-origin { border-style: dashed; }
    .glossary { display: grid; grid-template-columns: minmax(140px, 220px) 1fr; gap: 6px 16px; }
    .glossary dt { font-weight: 700; color: var(--brand-secondary); }
    .glossary dd { margin: 0; }
"""
