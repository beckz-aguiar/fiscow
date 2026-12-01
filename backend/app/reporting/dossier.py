"""Compilador do Dossiê Fiscal Executivo (Markdown + HTML minimalista e responsivo com CSS Variables)."""

from __future__ import annotations

import base64
import html
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.config import FRONTEND_DIST_DIR, REPO_ROOT, load_raw_brand_config, resolve_brand_asset_path
from app.domain.models import (
    BrandConfigFile,
    BrandTheme,
    BrandTokens,
    DossierResult,
    GraphDefinition,
    NodeExecutionSummary,
    StatusTokens,
)
from app.engine.store import DuckDBAuditStore
from app.reporting.charts import (
    CHARTS_CSS,
    chart_colors,
    conference_cards,
    difference_by_rule,
    flow_meters,
)
from app.reporting.didactic import DIDACTIC_CSS, didactic_html, didactic_markdown
from app.reporting.raiox_dossie import cores as raiox_cores
from app.reporting.raiox_dossie import secao_raiox
from app.reporting.sections import resolve_sections
from app.rules.opportunities import (
    FEATURE_LABELS,
    REGIME_LABELS,
    SECTOR_LABELS,
    evaluate_fiscal_opportunities,
)

SAFE_DATA_IMAGE_RE = re.compile(
    r"^data:image/(?:png|jpeg|jpg|webp|svg\+xml);base64,[A-Za-z0-9+/=\s]+$"
)


#: Paleta do PDF: fundo branco, texto quase preto e cinzas neutros (independe do tema ativo)
PRINT_BRAND = BrandTokens(
    primary="#2B2B2B",
    secondary="#111111",
    accent="#8A8A8A",
    surface="#FFFFFF",
    background="#FFFFFF",
    textPrimary="#1F1F1F",
    textMuted="#5C5C5C",
    border="#D4D4D4",
)

#: Folha de impressão (PDF e "Imprimir" do navegador): A4, fundo branco, nada cortado na lateral,
#: seções que podem continuar na página seguinte (sem páginas meio vazias) e blocos pequenos inteiros.
PRINT_CSS = """
    @page { size: A4; margin: 14mm 12mm 16mm; }
    @media print {
      :root {
        color-scheme: light;
        --brand-primary: #2B2B2B; --brand-secondary: #111111; --brand-accent: #8A8A8A;
        --brand-surface: #FFFFFF; --brand-background: #FFFFFF; --brand-text-primary: #1F1F1F;
        --brand-text-muted: #5C5C5C; --brand-border: #D4D4D4;
      }
      html, body { background: var(--brand-background) !important; color: var(--brand-text-primary); font-size: 11px; }
      .page { max-width: none; padding: 0; gap: 14px; }
      header.top { padding-bottom: 10px; }
      .section, .kpi, .opp, .chart-card, .dq-row, .legal-row, .route li {
        background: var(--brand-surface) !important; box-shadow: none !important;
      }
      .section { border: none; border-top: 1.5px solid var(--brand-text-primary); border-radius: 0; padding: 10px 0 0; }
      .section, .opp-grid, .chart-grid { break-inside: auto; }
      h2, h3, .sec-head { break-after: avoid; page-break-after: avoid; }
      .kpi, .opp, .chart-card, .dq-row, .legal-row, .route li, .meter-row, .bar-row,
      .div-row, tr, svg, figure, .raiox-fig { break-inside: avoid; page-break-inside: avoid; }
      thead { display: table-header-group; }
      .table-wrap { overflow: visible; }
      table { font-size: 10px; }
      th, td { padding: 5px 6px; }
      th { white-space: normal; }
      .kpi-strip { grid-template-columns: repeat(4, 1fr); gap: 8px; }
      .kpi { padding: 8px 10px; border-radius: 6px; }
      .kpi strong { font-size: 15px; }
      .opp-grid, .chart-grid { grid-template-columns: 1fr !important; }
      .tag { background: var(--brand-surface); }
      a { color: inherit; text-decoration: none; }
    }
"""


def resolve_default_brand_theme() -> BrandTheme:
    raw = load_raw_brand_config()
    config = BrandConfigFile.model_validate(raw)
    return config.to_active_theme()


def _is_dark_hex(hex_color: str) -> bool:
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(ch * 2 for ch in cleaned)
    if len(cleaned) != 6:
        return False
    r = int(cleaned[0:2], 16)
    g = int(cleaned[2:4], 16)
    b = int(cleaned[4:6], 16)
    luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    return luminance < 0.45


def _file_to_data_uri(asset_path: Path) -> str:
    mime = "image/png"
    suffix = asset_path.suffix.lower()
    if suffix == ".svg":
        mime = "image/svg+xml"
    elif suffix in {".jpg", ".jpeg"}:
        mime = "image/jpeg"
    elif suffix == ".webp":
        mime = "image/webp"
    encoded = base64.b64encode(asset_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _resolve_logo_data_uri(theme: BrandTheme, prefer_compact: bool = False) -> str | None:
    """Converte o logotipo transparente (ou padrão) para Data URI Base64."""
    candidate = (theme.logoCompactUrl if prefer_compact else theme.logoFullUrl).strip()
    if SAFE_DATA_IMAGE_RE.match(candidate):
        return candidate

    transparent_name = "logo_icon.png" if prefer_compact else "logo_wordmark.png"
    for candidate_path in (
        FRONTEND_DIST_DIR / "brand" / transparent_name,
        REPO_ROOT / "frontend" / "public" / "brand" / transparent_name,
    ):
        if candidate_path.is_file():
            return _file_to_data_uri(candidate_path)

    raw_cfg = load_raw_brand_config()
    config = BrandConfigFile.model_validate(raw_cfg)
    asset_rel = config.logoCompactPath if prefer_compact else config.logoFullPath
    asset_path = resolve_brand_asset_path(asset_rel)
    if asset_path is None:
        return None
    return _file_to_data_uri(asset_path)


#: Rótulos da situação fiscal (Spec 0015: dado ausente aparece como tal, nunca como zero)
SITUACAO_LABEL = {
    "CONFORME": "Conforme",
    "DIVERGENTE_A_MAIOR": "A maior",
    "DIVERGENTE_A_MENOR": "A menor",
    "DADOS_INSUFICIENTES": "Dados insuficientes",
}


def _fmt_brl(value: Any) -> str:
    if value is None:
        return "—"
    try:
        num = float(value)
    except (TypeError, ValueError):
        return "R$ 0,00"
    formatted = f"{num:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def _fmt_pct(value: Any) -> str:
    if value is None:
        return "—"
    try:
        num = float(value)
    except (TypeError, ValueError):
        return "0,00%"
    return f"{num:.2f}%".replace(".", ",")


def _nao_conferidos_md(metrics: dict[str, Any]) -> list[str]:
    """Itens que a conferência não pôde testar (fora dos totais)."""
    linhas = []
    insuf = int(metrics.get("itens_dados_insuficientes", 0) or 0)
    fora = int(metrics.get("itens_fora_vigencia", 0) or 0)
    if insuf:
        linhas.append(
            f"- **Sem dados suficientes para conferir (fora dos totais):** {insuf} item(ns)"
        )
    if fora:
        linhas.append(
            f"- **Fora da vigência das regras (na Trilha de Exclusões):** {fora} item(ns)"
        )
    return linhas


def _rate_text(rule: Any) -> str:
    if getattr(rule, "aliquota_do_campo", None):
        return f"a informada no próprio item ({rule.aliquota_do_campo})"
    return _fmt_pct(rule.aliquota_esperada)


def compile_dossier(
    run_id: str,
    graph: GraphDefinition,
    execution_order: list[str],
    summaries: dict[str, NodeExecutionSummary],
    store: DuckDBAuditStore,
    brand_theme: BrandTheme | None = None,
    title: str | None = None,
    secoes: list[str] | None = None,
    impressao: bool = False,
) -> DossierResult:
    """Compila Dossiê Executivo minimalista (Markdown e HTML adaptável à tela).

    ``secoes`` escolhe o que entra na saída (Spec 0008, H9); sem ela, vale a escolha salva na
    caixa "Gerar relatório" do fluxo e, sem escolha salva, todas as seções.
    """
    incluir = resolve_sections(secoes, graph)
    theme = brand_theme or resolve_default_brand_theme()
    if impressao:
        # PDF (0.3.1): papel branco e tinta neutra, sem as cores do tema (claro ou escuro). As cores
        # de situação (conforme, a mais, a menos) continuam: elas carregam significado.
        theme = theme.model_copy(update={"brand": PRINT_BRAND, "status": StatusTokens()})
    # Caminho do dinheiro (Spec 0017, H9): mesmo layout da tela, em SVG estático
    raiox_html, raiox_md = (
        secao_raiox(
            store,
            raiox_cores(
                _is_dark_hex(theme.brand.background),
                theme.status.approved,
                theme.status.warning,
                theme.status.excluded,
            ),
            fonte=1.45 if impressao else 1.0,
        )
        if "raiox" in incluir
        else ("", [])
    )
    generated_at = datetime.now(UTC).strftime("%d/%m/%Y às %H:%M UTC")
    report_title = title or f"Dossiê Fiscal — {graph.name}"

    profile = graph.company_profile
    sector_label = SECTOR_LABELS.get(profile.ramo_atividade, profile.ramo_atividade)
    regime_label = REGIME_LABELS.get(profile.regime_tributario, profile.regime_tributario)
    feature_labels = [FEATURE_LABELS.get(f, f) for f in profile.caracteristicas]

    dq_report = None
    rule_node_id: str | None = None
    rule_metrics: dict[str, Any] = {}
    excluded_samples: list[dict[str, Any]] = []

    for node_id in execution_order:
        summary = summaries[node_id]
        if summary.node_type == "note":
            continue
        if summary.data_quality is not None:
            dq_report = summary.data_quality
        if summary.node_type == "legal_rule_apply":
            rule_node_id = node_id
            rule_metrics = summary.metrics
        if summary.excluded_count > 0:
            page = store.inspect_node(run_id, node_id, kind="excluded", limit=25, offset=0)
            for row in page.rows:
                excluded_samples.append(
                    {
                        "etapa": summary.label,
                        "chave_nfe": row.get("chave_nfe", ""),
                        "numero_nf": row.get("numero_nf", ""),
                        "n_item": row.get("n_item", ""),
                        "cfop": row.get("cfop", ""),
                        "motivo_exclusao": row.get("motivo_exclusao", ""),
                    }
                )

    calculation_rows: list[dict[str, Any]] = []
    if rule_node_id is not None:
        calc_page = store.inspect_node(run_id, rule_node_id, kind="approved", limit=100, offset=0)
        calculation_rows = calc_page.rows

    opportunities = evaluate_fiscal_opportunities(
        profile=profile,
        calculation_rows=calculation_rows,
        rule_metrics=rule_metrics,
    )

    # 1. Markdown executivo limpo
    company_display = profile.razao_social or "Empresa Auditada"
    md_lines: list[str] = [
        f"# {report_title}",
        "",
        f"**Empresa:** {company_display}"
        + (f" · **CNPJ:** {profile.cnpj}" if profile.cnpj else ""),
        f"**Perfil Fiscal:** {sector_label} · {regime_label} · UF {profile.uf_sede}",
        f"**Emissão:** {generated_at}",
        "",
    ]
    secao_md = 0

    def titulo_md(texto: str) -> str:
        nonlocal secao_md
        secao_md += 1
        return f"## {secao_md}. {texto}"

    if "etapas" in incluir:
        md_lines.extend(
            [
                titulo_md("Resumo da Revisão"),
                "",
                "| Etapa | Entrada | Aprovados | Excluídos | Base Legal |",
                "| :--- | ---: | ---: | ---: | :--- |",
            ]
        )
        for node_id in execution_order:
            s = summaries[node_id]
            if s.node_type == "note":
                continue
            legal_ref = s.base_legal.dispositivo_legal or "—"
            md_lines.append(
                f"| {s.label} | {s.input_count} | {s.approved_count} | {s.excluded_count} | {legal_ref} |"
            )

    if raiox_md:
        md_lines.extend(["", titulo_md("Caminho do Dinheiro (Raio-X)"), "", *raiox_md])

    if opportunities and "oportunidades" in incluir:
        md_lines.extend(["", titulo_md("Oportunidades Fiscais Identificadas"), ""])
        for opp in opportunities:
            md_lines.extend(
                [
                    f"### {opp.titulo} ({opp.tributo} — Impacto {opp.impacto})",
                    f"{opp.resumo}",
                    f"- **Nos dados analisados:** {opp.evidencia_lote}",
                    f"- **Como validar:** {opp.guia_pratico}",
                    f"- **Fundamentação:** {opp.dispositivo_legal}",
                    "",
                ]
            )

    if calculation_rows and "memoria_calculo" in incluir:
        md_lines.extend(
            [
                titulo_md("Memória de Cálculo por Item"),
                "",
                f"- **Base de cálculo:** {_fmt_brl(rule_metrics.get('total_base', 0))}",
                f"- **Imposto destacado:** {_fmt_brl(rule_metrics.get('total_destacado', 0))}",
                f"- **Imposto esperado pela regra:** {_fmt_brl(rule_metrics.get('total_esperado', 0))}",
                f"- **Diferença Líquida:** {_fmt_brl(rule_metrics.get('total_diferenca', 0))}",
                *_nao_conferidos_md(rule_metrics),
                "",
                "| NF / Item | UF | CFOP | Base ICMS | Alíq. NF | Alíq. Regra | ICMS NF | ICMS Regra | Diferença | Situação |",
                "| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |",
            ]
        )
        for row in calculation_rows:
            uf_pair = f"{row.get('uf_emit', '')}->{row.get('uf_dest', '')}"
            md_lines.append(
                f"| NF {row.get('numero_nf')} / #{row.get('n_item')} | {uf_pair} | `{row.get('cfop')}` | "
                f"{_fmt_brl(row.get('base_calculo'))} | {_fmt_pct(row.get('aliquota_aplicada'))} | "
                f"{_fmt_pct(row.get('aliquota_esperada'))} | {_fmt_brl(row.get('valor_destacado'))} | "
                f"{_fmt_brl(row.get('valor_esperado'))} | {_fmt_brl(row.get('diferenca'))} | "
                f"{SITUACAO_LABEL.get(str(row.get('situacao_fiscal')), row.get('situacao_fiscal'))} |"
            )
        md_lines.append("")

    if excluded_samples and "exclusoes" in incluir:
        md_lines.extend(
            [
                titulo_md("Registros Descartados na Auditoria"),
                "",
                "| Etapa | NF / Item | CFOP | Motivo da Exclusão |",
                "| :--- | :--- | :--- | :--- |",
            ]
        )
        for item in excluded_samples:
            md_lines.append(
                f"| {item['etapa']} | NF {item['numero_nf']} / #{item['n_item']} | "
                f"`{item['cfop']}` | {item['motivo_exclusao']} |"
            )
        md_lines.append("")

    if dq_report is not None and dq_report.issues and "integridade" in incluir:
        md_lines.extend([titulo_md("Pontos de Integridade dos Documentos"), ""])
        for issue in dq_report.issues:
            md_lines.append(f"- **{issue.titulo}:** {issue.descricao}")
        md_lines.append("")

    md_lines.extend(
        didactic_markdown(graph, run_id, generated_at, execution_order, summaries, incluir)
    )
    markdown_text = "\n".join(md_lines)

    # 2. HTML Minimalista, Executivo e 100% Adaptável à Tela (CSS Variables only)
    is_dark_theme = _is_dark_hex(theme.brand.background)
    logo_data_uri = _resolve_logo_data_uri(theme, prefer_compact=is_dark_theme)
    if logo_data_uri and is_dark_theme:
        logo_html = (
            "<div class='brand-lockup'>"
            f'<img class="brand-icon" src="{logo_data_uri}" alt="{html.escape(theme.logoAlt)}" />'
            f'<span class="brand-word">{html.escape(theme.appName.lower())}</span>'
            "</div>"
        )
    elif logo_data_uri:
        logo_html = (
            f'<img class="brand-logo" src="{logo_data_uri}" alt="{html.escape(theme.logoAlt)}" />'
        )
    else:
        logo_html = f'<div class="brand-fallback">{html.escape(theme.appName)}</div>'

    # KPIs principais do topo (resumo imediato para o cliente)
    top_kpis = ""
    if calculation_rows and "indicadores" in incluir:
        top_kpis = (
            "<div class='kpi-strip'>"
            f"<div class='kpi'><span class='kpi-label'>Base de cálculo analisada</span><strong>{html.escape(_fmt_brl(rule_metrics.get('total_base', 0)))}</strong></div>"
            f"<div class='kpi'><span class='kpi-label'>Imposto destacado</span><strong>{html.escape(_fmt_brl(rule_metrics.get('total_destacado', 0)))}</strong></div>"
            f"<div class='kpi'><span class='kpi-label'>Imposto esperado</span><strong>{html.escape(_fmt_brl(rule_metrics.get('total_esperado', 0)))}</strong></div>"
            f"<div class='kpi'><span class='kpi-label'>Diferença Apurada</span><strong class='accent'>{html.escape(_fmt_brl(rule_metrics.get('total_diferenca', 0)))}</strong></div>"
            "</div>"
        )

    # Indicadores visuais (Spec 0007, H5): caminho dos dados, conferências e diferença por regra
    colors = chart_colors(is_dark_theme, theme.status.approved, theme.status.warning)
    linhas_conferidas: list[dict[str, Any]] = []
    for node_id in execution_order:
        if summaries[node_id].node_type == "legal_rule_apply":
            pagina = store.inspect_node(run_id, node_id, kind="approved", limit=5000, offset=0)
            linhas_conferidas.extend(pagina.rows)
    charts_html = (
        conference_cards(execution_order, summaries, colors)
        + difference_by_rule(linhas_conferidas, colors)
        + flow_meters(execution_order, summaries, colors)
        if "graficos" in incluir
        else ""
    )

    # Etapas (limpas, sem códigos internos)
    step_rows_html = []
    for node_id in execution_order:
        s = summaries[node_id]
        if s.node_type == "note":
            continue
        legal_txt = html.escape(s.base_legal.dispositivo_legal or "—")
        step_rows_html.append(
            "<tr>"
            f"<td><strong>{html.escape(s.label)}</strong>"
            + (
                f"<div class='sub'>{html.escape(s.descricao_simples)}</div>"
                if s.descricao_simples
                else ""
            )
            + "</td>"
            f"<td class='num'>{s.input_count}</td>"
            f"<td class='num'><span class='pill pill-ok'>{s.approved_count}</span></td>"
            f"<td class='num'><span class='pill pill-err'>{s.excluded_count}</span></td>"
            f"<td class='sub'>{legal_txt}</td>"
            "</tr>"
        )

    # Oportunidades Fiscais
    feature_pills = "".join(
        f"<span class='tag'>{html.escape(lbl)}</span>" for lbl in feature_labels
    )
    opp_cards_html = []
    for opp in opportunities:
        pill_cls = "pill-ok" if opp.impacto == "ALTO" else "pill-warn"
        opp_cards_html.append(
            "<article class='opp'>"
            "<div class='opp-top'>"
            f"<h3>{html.escape(opp.titulo)}</h3>"
            f"<span class='pill {pill_cls}'>{html.escape(opp.tributo)} · {html.escape(opp.impacto)}</span>"
            "</div>"
            f"<p>{html.escape(opp.resumo)}</p>"
            f"<div class='opp-box'><strong>Nos dados analisados:</strong> {html.escape(opp.evidencia_lote)}</div>"
            f"<p class='guide'><strong>Próximo passo sugerido:</strong> {html.escape(opp.guia_pratico)}</p>"
            f"<div class='sub'>{html.escape(opp.dispositivo_legal)}</div>"
            "</article>"
        )

    cnpj_part = f" · CNPJ {profile.cnpj}" if profile.cnpj else ""
    opportunities_html = (
        "<section class='section'>"
        "<div class='sec-head'>"
        "<h2>Oportunidades Fiscais &amp; Perfil da Empresa</h2>"
        "<div class='tags'>"
        f"<span class='tag tag-strong'>{html.escape(sector_label)}</span>"
        f"<span class='tag tag-strong'>{html.escape(regime_label)}</span>"
        f"<span class='tag'>UF {html.escape(profile.uf_sede)}</span>"
        "</div>"
        "</div>"
        + (f"<div class='tags feature-tags'>{feature_pills}</div>" if feature_pills else "")
        + (
            f"<div class='opp-grid'>{''.join(opp_cards_html)}</div>"
            if opp_cards_html
            else "<p class='sub'>Nenhuma oportunidade adicional mapeada para o perfil atual.</p>"
        )
        + "</section>"
    )

    # Memória de Cálculo
    calc_html = ""
    if calculation_rows:
        calc_rows_html = []
        for row in calculation_rows:
            situacao = str(row.get("situacao_fiscal", ""))
            situacao_lbl = SITUACAO_LABEL.get(situacao, situacao)
            pill_cls = {"CONFORME": "pill-ok", "DADOS_INSUFICIENTES": ""}.get(situacao, "pill-warn")
            calc_rows_html.append(
                "<tr>"
                f"<td class='nowrap'>NF {html.escape(str(row.get('numero_nf')))} / #{html.escape(str(row.get('n_item')))}</td>"
                f"<td class='nowrap'>{html.escape(str(row.get('uf_emit')))} → {html.escape(str(row.get('uf_dest')))}</td>"
                f"<td class='mono'>{html.escape(str(row.get('cfop')))}</td>"
                f"<td class='num mono'>{html.escape(_fmt_brl(row.get('base_calculo')))}</td>"
                f"<td class='num mono'>{html.escape(_fmt_pct(row.get('aliquota_aplicada')))}</td>"
                f"<td class='num mono'>{html.escape(_fmt_pct(row.get('aliquota_esperada')))}</td>"
                f"<td class='num mono'>{html.escape(_fmt_brl(row.get('valor_destacado')))}</td>"
                f"<td class='num mono'>{html.escape(_fmt_brl(row.get('valor_esperado')))}</td>"
                f"<td class='num mono'><strong>{html.escape(_fmt_brl(row.get('diferenca')))}</strong></td>"
                f"<td><span class='pill {pill_cls}'>{situacao_lbl}</span></td>"
                "</tr>"
            )
        calc_html = (
            "<section class='section'>"
            "<h2>Memória de Cálculo (Item a Item)</h2>"
            "<div class='table-wrap'>"
            "<table><thead><tr>"
            "<th>Documento</th><th>Rota</th><th>CFOP</th><th class='num'>Base ICMS</th>"
            "<th class='num'>Alíq. NF</th><th class='num'>Alíq. Legal</th>"
            "<th class='num'>ICMS NF</th><th class='num'>ICMS Legal</th>"
            "<th class='num'>Diferença</th><th>Status</th>"
            "</tr></thead>"
            f"<tbody>{''.join(calc_rows_html)}</tbody></table>"
            "</div>"
            "</section>"
        )

    # Exclusões
    excl_html = ""
    if excluded_samples:
        excl_rows_html = [
            "<tr>"
            f"<td>{html.escape(str(item['etapa']))}</td>"
            f"<td class='nowrap'>NF {html.escape(str(item['numero_nf']))} / #{html.escape(str(item['n_item']))}</td>"
            f"<td class='mono'>{html.escape(str(item['cfop']))}</td>"
            f"<td class='txt-err'>{html.escape(str(item['motivo_exclusao']))}</td>"
            "</tr>"
            for item in excluded_samples
        ]
        excl_html = (
            "<section class='section'>"
            "<h2>Registros Desconsiderados na Revisão</h2>"
            "<div class='table-wrap'>"
            "<table><thead><tr><th>Etapa</th><th>Documento</th><th>CFOP</th><th>Motivo</th></tr></thead>"
            f"<tbody>{''.join(excl_rows_html)}</tbody></table>"
            "</div>"
            "</section>"
        )

    # Integridade dos documentos (Data Quality em linguagem simples)
    dq_html = ""
    if dq_report is not None and dq_report.issues:
        dq_items_html = []
        for issue in dq_report.issues:
            pill_cls = "pill-err" if issue.severidade == "error" else "pill-warn"
            label_sev = "Crítico" if issue.severidade == "error" else "Atenção"
            dq_items_html.append(
                "<div class='dq-row'>"
                f"<span class='pill {pill_cls}'>{label_sev}</span>"
                f"<div><strong>{html.escape(issue.titulo)}</strong><div class='sub'>{html.escape(issue.descricao)}</div></div>"
                "</div>"
            )
        dq_html = (
            "<section class='section'>"
            "<h2>Integridade dos Documentos Fiscais</h2>"
            f"<div class='dq-list'>{''.join(dq_items_html)}</div>"
            "</section>"
        )

    # Fundamentação legal consolidada
    legal_items = []
    for node_id in execution_order:
        s = summaries[node_id]
        for rule in s.applied_rules:
            legal_items.append(
                "<div class='legal-row'>"
                f"<strong>{html.escape(rule.titulo)}</strong>"
                f"<span class='sub'>{html.escape(rule.dispositivo_legal)} · Alíquota de referência: {html.escape(_rate_text(rule))}</span>"
                "</div>"
            )
    legal_html = (
        "<section class='section'><h2>Fundamentação Legal de Referência</h2>"
        f"<div class='legal-list'>{''.join(legal_items)}</div>"
        "</section>"
        if legal_items
        else ""
    )

    color_scheme = "dark" if is_dark_theme else "light"
    css_tokens = f"""
    :root {{
      color-scheme: {color_scheme};
      --brand-primary: {theme.brand.primaryText or theme.brand.primary};
      --brand-secondary: {theme.brand.secondary};
      --brand-accent: {theme.brand.accent};
      --brand-surface: {theme.brand.surface};
      --brand-background: {theme.brand.background};
      --brand-text-primary: {theme.brand.textPrimary};
      --brand-text-muted: {theme.brand.textMuted};
      --brand-border: {theme.brand.border};
      --status-approved: {theme.status.approved};
      --status-approved-bg: {theme.status.approvedBg};
      --status-excluded: {theme.status.excluded};
      --status-excluded-bg: {theme.status.excludedBg};
      --status-warning: {theme.status.warning};
      --status-warning-bg: {theme.status.warningBg};
    }}
    """

    # Seções escolhidas pelo usuário (Spec 0008, H9)
    if "oportunidades" not in incluir:
        opportunities_html = ""
    if "memoria_calculo" not in incluir:
        calc_html = ""
    if "exclusoes" not in incluir:
        excl_html = ""
    if "integridade" not in incluir:
        dq_html = ""
    if "fundamentacao" not in incluir:
        legal_html = ""
    etapas_html = (
        "<section class='section'><h2>Etapas da Revisão</h2><div class='table-wrap'><table>"
        "<thead><tr><th>Etapa</th><th class='num'>Entrada</th><th class='num'>Aprovados</th>"
        "<th class='num'>Excluídos</th><th>Base Legal</th></tr></thead><tbody>"
        + "".join(step_rows_html)
        + "</tbody></table></div></section>"
        if "etapas" in incluir
        else ""
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(report_title)} — {html.escape(theme.appName)}</title>
  <style>
    {css_tokens}
    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0;
      padding: 0;
      background-color: var(--brand-background);
      color: var(--brand-text-primary);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      line-height: 1.55;
      -webkit-font-smoothing: antialiased;
    }}
    .page {{
      width: 100%;
      max-width: 1420px;
      margin: 0 auto;
      padding: clamp(16px, 2.5vw, 32px);
      display: flex;
      flex-direction: column;
      gap: 20px;
    }}
    header.top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 16px;
      padding-bottom: 18px;
      border-bottom: 1px solid var(--brand-border);
    }}
    .brand-logo {{ max-height: 44px; width: auto; object-fit: contain; margin-bottom: 6px; }}
    .brand-lockup {{ display: inline-flex; align-items: center; gap: 10px; margin-bottom: 6px; }}
    .brand-icon {{ height: 34px; width: 34px; object-fit: contain; }}
    .brand-word {{ font-size: 21px; font-weight: 800; letter-spacing: -0.02em; color: var(--brand-secondary); }}
    .brand-fallback {{ font-size: 22px; font-weight: 800; color: var(--brand-secondary); }}
    h1 {{ margin: 0; font-size: clamp(20px, 2vw, 26px); font-weight: 700; color: var(--brand-secondary); letter-spacing: -0.02em; }}
    h2 {{ margin: 0 0 14px 0; font-size: 15px; font-weight: 700; color: var(--brand-secondary); letter-spacing: -0.01em; }}
    h3 {{ margin: 0; font-size: 13.5px; font-weight: 700; color: var(--brand-secondary); }}
    .meta {{ text-align: right; font-size: 12.5px; color: var(--brand-text-muted); }}
    .meta strong {{ color: var(--brand-secondary); }}
    .sub {{ color: var(--brand-text-muted); font-size: 12px; }}
    .kpi-strip {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(min(100%, 200px), 1fr));
      gap: 12px;
    }}
    .kpi {{
      background-color: var(--brand-surface);
      border: 1px solid var(--brand-border);
      border-radius: 12px;
      padding: 14px 16px;
      display: flex;
      flex-direction: column;
      gap: 4px;
    }}
    .kpi-label {{ font-size: 11.5px; color: var(--brand-text-muted); }}
    .kpi strong {{ font-size: 20px; font-weight: 700; color: var(--brand-secondary); font-variant-numeric: tabular-nums; }}
    .kpi strong.accent {{ color: var(--brand-primary); }}
    .section {{
      background-color: var(--brand-surface);
      border: 1px solid var(--brand-border);
      border-radius: 14px;
      padding: clamp(16px, 2vw, 24px);
    }}
    .sec-head {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
      margin-bottom: 12px;
    }}
    .sec-head h2 {{ margin: 0; }}
    .tags {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .feature-tags {{ margin-bottom: 14px; }}
    .tag {{
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 11px;
      background-color: var(--brand-background);
      border: 1px solid var(--brand-border);
      color: var(--brand-text-muted);
    }}
    .tag-strong {{ color: var(--brand-primary); border-color: var(--brand-primary); font-weight: 600; }}
    .opp-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(min(100%, 380px), 1fr));
      gap: 12px;
    }}
    .opp {{
      background-color: var(--brand-background);
      border: 1px solid var(--brand-border);
      border-radius: 10px;
      padding: 14px 16px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      font-size: 12.5px;
    }}
    .opp p {{ margin: 0; }}
    .opp-top {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }}
    .opp-box {{
      background-color: var(--brand-surface);
      border-left: 3px solid var(--brand-primary);
      border-radius: 6px;
      padding: 8px 10px;
      font-size: 12px;
    }}
    .guide {{ font-size: 12px; color: var(--brand-text-primary); }}
    .table-wrap {{ width: 100%; overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
    th, td {{
      text-align: left;
      padding: 10px 8px;
      border-bottom: 1px solid var(--brand-border);
      vertical-align: top;
    }}
    th {{
      font-size: 11px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.03em;
      color: var(--brand-text-muted);
      white-space: nowrap;
    }}
    tr:last-child td {{ border-bottom: none; }}
    .num {{ text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }}
    .nowrap {{ white-space: nowrap; }}
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; }}
    .pill {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 600;
      white-space: nowrap;
    }}
    .pill-ok {{ background-color: var(--status-approved-bg); color: var(--status-approved); }}
    .pill-err {{ background-color: var(--status-excluded-bg); color: var(--status-excluded); }}
    .pill-warn {{ background-color: var(--status-warning-bg); color: var(--status-warning); }}
    .txt-err {{ color: var(--status-excluded); }}
    .dq-list, .legal-list {{ display: flex; flex-direction: column; gap: 10px; }}
    .dq-row {{
      display: flex;
      align-items: flex-start;
      gap: 12px;
      padding: 10px 12px;
      border-radius: 8px;
      background-color: var(--brand-background);
      border: 1px solid var(--brand-border);
      font-size: 12.5px;
    }}
    .legal-row {{
      display: flex;
      flex-direction: column;
      gap: 2px;
      padding: 8px 12px;
      border-left: 3px solid var(--brand-accent);
      background-color: var(--brand-background);
      border-radius: 6px;
      font-size: 12.5px;
    }}
    footer {{
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 8px;
      padding-top: 8px;
      font-size: 11.5px;
      color: var(--brand-text-muted);
    }}
    {DIDACTIC_CSS}
    {CHARTS_CSS}
    {PRINT_CSS}
  </style>
</head>
<body>
  <div class="page">
    <header class="top">
      <div>
        {logo_html}
        <h1>{html.escape(report_title)}</h1>
      </div>
      <div class="meta">
        <div><strong>{html.escape(company_display)}</strong>{html.escape(cnpj_part)}</div>
        <div>Emitido em {html.escape(generated_at)}</div>
      </div>
    </header>

    {top_kpis}
    {charts_html}
    {raiox_html}
    {opportunities_html}
    {calc_html}

    {etapas_html}

    {didactic_html(graph, run_id, generated_at, execution_order, summaries, incluir)}

    {excl_html}
    {dq_html}
    {legal_html}

    <footer>
      <span>Relatório elaborado via {html.escape(theme.appName)}</span>
      <span>Ref. {html.escape(run_id)}</span>
    </footer>
  </div>
</body>
</html>
"""

    return DossierResult(
        run_id=run_id,
        generated_at=generated_at,
        title=report_title,
        markdown=markdown_text,
        html=html_doc,
        summary_metrics=rule_metrics,
    )
