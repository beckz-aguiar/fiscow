"""Indicadores visuais do Dossiê (Spec 0007, H5): gráficos em HTML/CSS puros, sem JavaScript.

Feitos para ler no navegador e imprimir em PDF do mesmo jeito. Regras de desenho (guia de
visualização de dados do projeto):

* a forma segue a pergunta: "quanto seguiu em cada etapa?" é uma lista de medidores; "quantos itens
  conferem?" é uma barra segmentada; "onde está a diferença?" são barras divergentes a partir do zero;
* barras finas (≤ 24 px), ponta arredondada de 4 px e base reta; trilhas e grades discretas;
* a cor marca a identidade, mas o texto nunca usa a cor do dado; todo valor também aparece escrito
  (e as tabelas do Dossiê trazem os números completos);
* cores validadas contra a superfície do tema (claro e escuro) pelo validador de paleta.
"""

from __future__ import annotations

import html
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from app.domain.models import NodeExecutionSummary


@dataclass(frozen=True)
class ChartColors:
    seq: str  # série única (verde da marca, passo validado)
    track: str  # trilha do medidor: passo mais claro da mesma cor
    up: str  # diferença positiva: imposto a mais na nota
    down: str  # diferença negativa: imposto a menos na nota
    good: str  # itens conformes
    warn: str  # itens com divergência
    warn_ink: str  # texto sobre a cor de alerta


def chart_colors(is_dark: bool, approved: str, warning: str) -> ChartColors:
    if is_dark:
        return ChartColors("#6CAA24", "#2C3A22", "#519CED", "#DC3C3D", approved, warning, "#0B0B0B")
    return ChartColors("#4F7A1C", "#E3EDD5", "#257DE0", "#DC3C3D", approved, warning, "#FFFFFF")


def _dec(value: Any) -> Decimal:
    try:
        return Decimal(str(value)) if value is not None else Decimal("0")
    except (InvalidOperation, ValueError):
        return Decimal("0")


def _brl(value: Decimal) -> str:
    q = value.quantize(Decimal("0.01"))
    sign = "-" if q < 0 else ""
    inteiro, cent = f"{abs(q):.2f}".split(".")
    milhar = f"{int(inteiro):,}".replace(",", ".")
    return f"{sign}R$ {milhar},{cent}"


def _pct(part: float, whole: float) -> float:
    return 0.0 if whole <= 0 else max(0.0, min(100.0, 100.0 * part / whole))


# --------------------------------------------------------------------------- 1. caminho
def flow_meters(
    order: list[str], summaries: dict[str, NodeExecutionSummary], c: ChartColors
) -> str:
    """Uma linha por etapa: nome, medidor (quanto seguiu do que entrou) e o número escrito."""
    rows = []
    for node_id in order:
        s = summaries[node_id]
        if s.node_type in {"note", "dossier_export"} or s.input_count <= 0:
            continue
        share = _pct(s.approved_count, s.input_count)
        sep = f" · {s.excluded_count} separados" if s.excluded_count else ""
        texto = f"{s.approved_count} de {s.input_count} seguiram{sep}"
        rows.append(
            "<div class='meter-row' role='listitem'>"
            f"<span class='meter-name'>{html.escape(s.label)}</span>"
            f"<span class='meter-track' style='background:{c.track}' title='{html.escape(texto)}'>"
            f"<span class='meter-fill' style='width:{share:.1f}%;background:{c.seq}'></span></span>"
            f"<span class='meter-fig'>{html.escape(texto)}</span>"
            "</div>"
        )
    if not rows:
        return ""
    return (
        "<section class='section'><h2>Caminho dos dados</h2>"
        "<p class='sub'>Quanto do que entrou em cada etapa seguiu adiante. O que foi separado está na "
        "Trilha de Exclusões, com o motivo.</p>"
        f"<div class='meter-list' role='list'>{''.join(rows)}</div></section>"
    )


# --------------------------------------------------------------------------- 2. conferências
def _segmented(conformes: int, divergentes: int, c: ChartColors) -> str:
    total = conformes + divergentes
    if total <= 0:
        return ""
    parts = []
    for label, n, fill, ink in (
        ("Conformes", conformes, c.good, "#FFFFFF"),
        ("Com divergência", divergentes, c.warn, c.warn_ink),
    ):
        if n <= 0:
            continue
        share = _pct(n, total)
        inside = f"{share:.0f}%" if share >= 12 else ""
        parts.append(
            f"<span class='seg' style='flex:{n} 1 0;background:{fill};color:{ink}' "
            f"title='{label}: {n} de {total} ({share:.0f}%)'>{inside}</span>"
        )
    legend = (
        f"<span class='key'><i style='background:{c.good}'></i>Conformes ({conformes})</span>"
        f"<span class='key'><i style='background:{c.warn}'></i>Com divergência ({divergentes})</span>"
    )
    return (
        f"<div class='segbar' role='img' aria-label='{conformes} itens conformes e {divergentes} "
        f"com divergência'>{''.join(parts)}</div><div class='legend'>{legend}</div>"
    )


def _compare_bars(destacado: Decimal, esperado: Decimal, tributo: str, c: ChartColors) -> str:
    maior = max(abs(destacado), abs(esperado), Decimal("0.01"))
    rows = []
    for label, valor in (
        (f"{tributo} na nota", destacado),
        (f"{tributo} esperado pela lei", esperado),
    ):
        largura = float(abs(valor) / maior) * 78  # sobra espaço para o valor
        rows.append(
            "<div class='bar-row'>"
            f"<span class='bar-name'>{html.escape(label)}</span>"
            f"<span class='bar-area'><span class='bar' style='width:{largura:.1f}%;background:{c.seq}'>"
            f"</span><span class='bar-val'>{_brl(valor)}</span></span></div>"
        )
    return f"<div class='bars'>{''.join(rows)}</div>"


def conference_cards(
    order: list[str], summaries: dict[str, NodeExecutionSummary], c: ChartColors
) -> str:
    cards = []
    for node_id in order:
        s = summaries[node_id]
        if s.node_type != "legal_rule_apply":
            continue
        m = s.metrics
        tributo = str(m.get("tributo") or "Imposto")
        conformes = int(m.get("itens_conformes", 0) or 0)
        divergentes = int(m.get("itens_divergentes", 0) or 0)
        insuficientes = int(m.get("itens_dados_insuficientes", 0) or 0)
        fora_vigencia = int(m.get("itens_fora_vigencia", 0) or 0)
        nao_testados = []
        if insuficientes:
            nao_testados.append(f"{insuficientes} sem dados suficientes para conferir")
        if fora_vigencia:
            nao_testados.append(f"{fora_vigencia} fora da vigência das regras")
        cobertura = (
            f"<p class='chart-note'>Não conferidos: {html.escape('; '.join(nao_testados))}. "
            "Eles não entram nos totais abaixo.</p>"
            if nao_testados
            else ""
        )
        destacado = _dec(m.get("total_destacado"))
        esperado = _dec(m.get("total_esperado"))
        diferenca = _dec(m.get("total_diferenca"))
        if diferenca > 0:
            frase = f"A nota destacou {_brl(diferenca)} a mais do que a lei indica."
        elif diferenca < 0:
            frase = f"A nota destacou {_brl(-diferenca)} a menos do que a lei indica."
        else:
            frase = "O imposto destacado bate com o esperado pela lei."
        cards.append(
            "<article class='chart-card'>"
            f"<h3>{html.escape(s.label)}</h3>"
            f"<p class='sub'>{conformes + divergentes} itens conferidos · {html.escape(tributo)}</p>"
            f"{_segmented(conformes, divergentes, c)}"
            f"{cobertura}"
            f"{_compare_bars(destacado, esperado, tributo, c)}"
            f"<p class='chart-note'>{html.escape(frase)}</p>"
            "</article>"
        )
    if not cards:
        return ""
    return (
        "<section class='section'><h2>Resultado das conferências</h2>"
        f"<div class='chart-grid'>{''.join(cards)}</div></section>"
    )


# --------------------------------------------------------------------------- 3. por regra
def difference_by_rule(rows: list[dict[str, Any]], c: ChartColors, limit: int = 8) -> str:
    """Barras divergentes a partir do zero: diferença somada por regra aplicada."""
    soma: dict[str, Decimal] = defaultdict(Decimal)
    for row in rows:
        titulo = str(row.get("regra_titulo") or "").strip()
        if titulo:
            soma[titulo] += _dec(row.get("diferenca"))
    itens = sorted(((t, v) for t, v in soma.items() if v != 0), key=lambda tv: (-abs(tv[1]), tv[0]))
    if not itens:
        return ""
    outros = itens[limit:]
    itens = itens[:limit]
    if outros:
        itens.append((f"Outras {len(outros)} regras", sum((v for _, v in outros), Decimal("0"))))
    maior = max(abs(v) for _, v in itens) or Decimal("1")
    linhas = []
    for titulo, valor in itens:
        largura = float(abs(valor) / maior) * 36  # cada lado do zero deixa espaço para o rótulo
        lado = "pos" if valor > 0 else "neg"
        cor = c.up if valor > 0 else c.down
        linhas.append(
            "<div class='div-row'>"
            f"<span class='div-name' title='{html.escape(titulo)}'>{html.escape(titulo)}</span>"
            "<span class='div-area'><span class='div-axis'></span>"
            f"<span class='div-bar {lado}' style='width:{largura:.1f}%;background:{cor}' "
            f"title='{html.escape(titulo)}: {_brl(valor)}'></span>"
            f"<span class='div-val {lado}' style='{('left' if valor > 0 else 'right')}:"
            f"calc(50% + {largura:.1f}% + 6px)'>{_brl(valor)}</span></span></div>"
        )
    legenda = (
        f"<span class='key'><i style='background:{c.down}'></i>Imposto a menos na nota "
        "(possível débito)</span>"
        f"<span class='key'><i style='background:{c.up}'></i>Imposto a mais na nota "
        "(possível crédito)</span>"
    )
    return (
        "<section class='section'><h2>Onde está a diferença</h2>"
        "<p class='sub'>Diferença somada por regra aplicada: à direita do zero, a nota destacou "
        "imposto a mais; à esquerda, a menos.</p>"
        f"<div class='legend'>{legenda}</div><div class='div-chart'>{''.join(linhas)}</div></section>"
    )


CHARTS_CSS = """
    .meter-list { display: grid; gap: 8px; margin-top: 12px; }
    .meter-row { display: grid; grid-template-columns: minmax(140px, 240px) 1fr minmax(150px, auto);
                 align-items: center; gap: 12px; }
    .meter-name { font-weight: 600; font-size: 13px; }
    .meter-track { position: relative; height: 12px; border-radius: 999px; overflow: hidden; }
    .meter-fill { position: absolute; inset: 0 auto 0 0; border-radius: 999px; }
    .meter-fig, .bar-val, .div-val { font-size: 12px; color: var(--brand-text-muted); white-space: nowrap;
                 font-variant-numeric: tabular-nums; }
    .chart-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                  gap: 14px; margin-top: 12px; }
    .chart-card { border: 1px solid var(--brand-border); border-radius: 12px; padding: 14px 16px;
                  background: var(--brand-surface); break-inside: avoid; }
    .chart-card h3 { margin: 0; font-size: 14px; }
    .segbar { display: flex; gap: 2px; height: 28px; margin: 12px 0 6px; }
    .seg { display: flex; align-items: center; padding-left: 8px; border-radius: 4px;
           font-size: 12px; font-weight: 700; white-space: nowrap; overflow: visible; }
    .legend { display: flex; flex-wrap: wrap; gap: 6px 14px; font-size: 12px; margin: 4px 0 8px; }
    .key { display: inline-flex; align-items: center; gap: 6px; }
    .key i { width: 10px; height: 10px; border-radius: 3px; display: inline-block; }
    .bars { display: grid; gap: 6px; margin-top: 10px; }
    .bar-row { display: grid; grid-template-columns: 150px 1fr; align-items: center; gap: 10px;
               font-size: 12px; }
    .bar-area { display: flex; align-items: center; gap: 8px; }
    .bar { height: 14px; border-radius: 0 4px 4px 0; min-width: 2px; }
    .chart-note { margin: 10px 0 0; font-size: 13px; }
    .div-chart { display: grid; gap: 8px; margin-top: 6px; }
    .div-row { display: grid; grid-template-columns: minmax(160px, 300px) 1fr; align-items: center;
               gap: 12px; font-size: 12px; }
    .div-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .div-area { position: relative; height: 22px; }
    .div-axis { position: absolute; left: 50%; top: -4px; bottom: -4px; width: 1px;
                background: var(--brand-border); }
    .div-bar { position: absolute; top: 4px; height: 14px; }
    .div-bar.pos { left: 50%; border-radius: 0 4px 4px 0; }
    .div-bar.neg { right: 50%; border-radius: 4px 0 0 4px; }
    .div-val { position: absolute; top: 3px; white-space: nowrap; }
    @media (max-width: 640px) {
      .meter-row, .bar-row, .div-row { grid-template-columns: 1fr; }
    }
    @media print {
      * { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
      .section, .chart-card { break-inside: avoid; }
    }
"""
