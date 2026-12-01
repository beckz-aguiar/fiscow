"""Seção "Caminho do dinheiro" do Dossiê (Spec 0017, H9; T-025).

Usa o mesmo layout determinístico da tela (``engine/raiox/layout.py``) e o desenha em SVG estático,
para ler no navegador e imprimir em PDF. Traz também, para cada tipo de diferença, um exemplo de
"como está × como deveria ser" com a regra e a orientação (mesmo texto da tela).

Guia de visualização: cor só para a situação (com ícone e rótulo); faixas neutras translúcidas;
texto na cor de texto; a tabela de exemplos repete os valores (o gráfico não é o único caminho).
"""

from __future__ import annotations

import html
from decimal import Decimal
from typing import Any

import polars as pl

from app.domain.orientacoes import orientacao
from app.engine.raiox.layout import ROTULO_SITUACAO, SankeyLayout, calcular_layout
from app.engine.raiox.servico import SemNotasError, fatias_do_store
from app.engine.store import DuckDBAuditStore

_ICONE = {"conforme": "✓", "a_mais": "▲", "a_menos": "▼", "dados_insuficientes": "?"}


def _brl(v: Any) -> str:
    n = Decimal(str(v or 0))
    s = f"{n:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}"


def cores(dark: bool, approved: str, warning: str, excluded: str) -> dict[str, str]:
    neutro = "#9A9A9A" if dark else "#7A7A7A"
    return {
        "neutro": neutro,
        "texto": "#F2F2F2" if dark else "#1F1F1F",
        "fundo": "#151515" if dark else "#FFFFFF",
        "conforme": approved,
        "a_mais": warning,
        "a_menos": excluded,
    }


def sankey_svg(layout: SankeyLayout, cores: dict[str, str], fonte: float = 1.0) -> str:
    """SVG estático do Sankey (mesmas coordenadas da tela).

    ``fonte`` amplia os rótulos: no papel A4 o desenho encolhe e o texto de 12 px ficaria ilegível.
    """
    margem = 14
    lateral = margem + 150 * (fonte - 1)  # rótulos maiores precisam de mais espaço nas bordas
    partes: list[str] = [
        f"<svg viewBox='{-lateral:.0f} {-margem} {layout.largura + 2 * lateral:.0f} "
        f"{layout.altura + 2 * margem:.0f}' "
        "role='img' style='width:100%;height:auto' "
        f"aria-label='Caminho do dinheiro: total de {html.escape(_brl(layout.resumo.total))}'>"
    ]
    for f in layout.faixas:
        cor = cores.get(f.situacao or "", cores["neutro"])
        opac = 0.35 if f.situacao in cores else 0.2
        xm = (f.x0 + f.x1) / 2
        partes.append(
            f"<path d='M{f.x0:.1f},{f.y0:.1f} C{xm:.1f},{f.y0:.1f} {xm:.1f},{f.y1:.1f} "
            f"{f.x1:.1f},{f.y1:.1f}' fill='none' stroke='{cor}' stroke-opacity='{opac}' "
            f"stroke-width='{max(f.espessura, 1):.1f}'/>"
        )
    for n in layout.nos:
        cor = cores.get(n.situacao or "", cores["neutro"])
        partes.append(
            f"<rect x='{n.x:.1f}' y='{n.y:.1f}' width='{n.largura:.0f}' "
            f"height='{max(n.altura, 1):.1f}' rx='2' fill='{cor}'/>"
        )
        if n.coluna != 3 and n.altura < 9:
            continue
        esquerda = n.coluna == 0
        tx = n.x - 8 if esquerda else n.x + n.largura + 8
        cy = n.y + n.altura / 2
        rotulo = f"{_ICONE.get(n.situacao or '', '')} {n.rotulo}".strip()
        texto = f"{rotulo} · {_brl(n.valor)}" if n.coluna == 3 or n.altura < 22 else rotulo
        anchor = "end" if esquerda else "start"
        estilo = (
            f"font-size:{12 * fonte:.1f}px;font-weight:600;fill:{cores['texto']};"
            f"paint-order:stroke;stroke:{cores['fundo']};stroke-width:3px"
        )
        partes.append(
            f"<text x='{tx:.1f}' y='{cy + 4:.1f}' text-anchor='{anchor}' style='{estilo}'>"
            f"{html.escape(texto)}</text>"
        )
        if n.coluna != 3 and n.altura >= 22:
            partes.append(
                f"<text x='{tx:.1f}' y='{cy + 4 + 14 * fonte:.1f}' text-anchor='{anchor}' "
                f"style='font-size:{11 * fonte:.1f}px;fill:{cores['neutro']}'>"
                f"{html.escape(_brl(n.valor))}</text>"
            )
    partes.append("</svg>")
    return "".join(partes)


def _exemplos(df: pl.DataFrame) -> list[dict[str, Any]]:
    """Um item por tipo de diferença (o primeiro, em ordem de nota e item: determinístico)."""
    exemplos = []
    for sit in ("a_menos", "a_mais"):
        sel = df.filter(pl.col("situacao") == sit).sort("chave_nfe", "n_item", "coluna2")
        if sel.height:
            exemplos.append({"situacao": sit, **sel.row(0, named=True)})
    return exemplos


def secao_raiox(
    store: DuckDBAuditStore, cores: dict[str, str], fonte: float = 1.0
) -> tuple[str, list[str]]:
    """(html, linhas de Markdown) da seção; vazio quando a análise não lê notas nem C170."""
    try:
        df, _ = fatias_do_store(store)
    except SemNotasError:
        return "", []
    if df.height == 0:
        return "", []
    layout = calcular_layout(df, "operacao", "declarado")
    r = layout.resumo
    resumo_txt = (
        f"Total das notas: {_brl(r.total)} · impostos na nota: {_brl(r.tributos_declarados)} · "
        f"a regularizar (imposto a menos): {_brl(r.a_regularizar)} · "
        f"a recuperar (imposto a mais): {_brl(r.a_recuperar)}"
    )
    html_ex: list[str] = []
    md: list[str] = [resumo_txt, ""]
    for ex in _exemplos(df):
        sit = ex["situacao"]
        ori = orientacao(sit)
        # Mesma convenção do Fiscow: diferença = na nota − pela regra (positiva = imposto a mais)
        dif = Decimal(str(ex["valor_declarado"])) - Decimal(str(ex["valor_esperado"]))
        tributo = str(ex["coluna2"])[2:].upper()
        nota = f"NF {ex['numero_nf']} · item {ex['n_item']}"
        fontes = "; ".join(f.titulo for f in ori.fontes) if ori else ""
        html_ex.append(
            "<article class='chart-card'>"
            f"<h3>{_ICONE.get(sit, '')} {html.escape(ROTULO_SITUACAO[sit])} — exemplo</h3>"
            f"<p class='sub'>{html.escape(nota)} · {html.escape(str(ex['x_prod'] or ''))}</p>"
            "<table><thead><tr><th>Tributo</th><th class='num'>Como está (na nota)</th>"
            "<th class='num'>Como deveria ser (regra)</th><th class='num'>Diferença</th>"
            "</tr></thead><tbody><tr>"
            f"<td>{html.escape(tributo)}</td><td class='num'>{_brl(ex['valor_declarado'])}</td>"
            f"<td class='num'>{_brl(ex['valor_esperado'])}</td><td class='num'>{_brl(dif)}</td>"
            "</tr></tbody></table>"
            f"<p class='chart-note'>Regra: {html.escape(str(ex['regra_titulo'] or ''))} — "
            f"{html.escape(str(ex['dispositivo_legal'] or ''))}</p>"
            + (
                f"<p class='chart-note'><strong>{html.escape(ori.titulo)}.</strong> "
                f"{html.escape(ori.texto)} <em>Fontes: {html.escape(fontes)}.</em></p>"
                if ori
                else ""
            )
            + "</article>"
        )
        md += [
            f"**{ROTULO_SITUACAO[sit]} — exemplo ({nota}):** {tributo} na nota "
            f"{_brl(ex['valor_declarado'])}; pela regra {_brl(ex['valor_esperado'])}; "
            f"diferença {_brl(dif)}. Regra: {ex['regra_titulo']} — {ex['dispositivo_legal']}.",
            "",
        ]
        if ori:
            md += [f"> {ori.titulo}. {ori.texto} Fontes: {fontes}.", ""]
    md.append("_O gráfico do caminho do dinheiro está na versão HTML/PDF do Dossiê._")
    corpo = (
        # Título, resumo e gráfico ficam juntos na mesma página do PDF
        "<section class='section'><div class='raiox-fig'><h2>Caminho do dinheiro (Raio-X)</h2>"
        f"<p class='sub'>{html.escape(resumo_txt)}</p>"
        f"{sankey_svg(layout, cores, fonte)}</div>"
        + (f"<div class='chart-grid'>{''.join(html_ex)}</div>" if html_ex else "")
        + "</section>"
    )
    return corpo, md
