"""Compilador determinístico do Dossiê Didático (Markdown + HTML largo com perfil empresarial e CSS Variables)."""

from __future__ import annotations

import base64
import html
import re
from datetime import UTC, datetime
from typing import Any

from app.config import load_raw_brand_config, resolve_brand_asset_path
from app.domain.models import (
    BrandConfigFile,
    BrandTheme,
    DossierResult,
    GraphDefinition,
    NodeExecutionSummary,
)
from app.engine.store import DuckDBAuditStore
from app.rules.opportunities import (
    FEATURE_LABELS,
    REGIME_LABELS,
    SECTOR_LABELS,
    evaluate_fiscal_opportunities,
)

SAFE_DATA_IMAGE_RE = re.compile(
    r"^data:image/(?:png|jpeg|jpg|webp|svg\+xml);base64,[A-Za-z0-9+/=\s]+$"
)


def resolve_default_brand_theme() -> BrandTheme:
    raw = load_raw_brand_config()
    config = BrandConfigFile.model_validate(raw)
    return config.to_active_theme()


def _resolve_logo_data_uri(theme: BrandTheme) -> str | None:
    """Converte o logotipo ativo para Data URI Base64, tornando o Dossiê HTML 100% offline."""
    candidate = theme.logoFullUrl.strip()
    if SAFE_DATA_IMAGE_RE.match(candidate):
        return candidate

    raw_cfg = load_raw_brand_config()
    config = BrandConfigFile.model_validate(raw_cfg)
    asset_rel = config.logoFullPath
    if candidate.endswith("/compact"):
        asset_rel = config.logoCompactPath

    asset_path = resolve_brand_asset_path(asset_rel)
    if asset_path is None:
        return None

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


def _fmt_brl(value: Any) -> str:
    try:
        num = float(value)
    except (TypeError, ValueError):
        return "R$ 0,00"
    formatted = f"{num:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def _fmt_pct(value: Any) -> str:
    try:
        num = float(value)
    except (TypeError, ValueError):
        return "0,00%"
    return f"{num:.2f}%".replace(".", ",")


def compile_dossier(
    run_id: str,
    graph: GraphDefinition,
    execution_order: list[str],
    summaries: dict[str, NodeExecutionSummary],
    store: DuckDBAuditStore,
    brand_theme: BrandTheme | None = None,
    title: str | None = None,
) -> DossierResult:
    """Compila Dossiê determinístico (Markdown e HTML largo estilizado com BrandTheme)."""
    theme = brand_theme or resolve_default_brand_theme()
    generated_at = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S UTC")
    report_title = title or f"Dossiê Fiscal — {graph.name}"

    profile = graph.company_profile
    sector_label = SECTOR_LABELS.get(profile.ramo_atividade, profile.ramo_atividade)
    regime_label = REGIME_LABELS.get(profile.regime_tributario, profile.regime_tributario)
    feature_labels = [FEATURE_LABELS.get(f, f) for f in profile.caracteristicas]

    # Coleta de métricas consolidadas e amostras determinísticas do DuckDB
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

    # 1. Montagem do Markdown determinístico
    md_lines: list[str] = [
        f"# {report_title}",
        "",
        f"> Gerado de forma 100% determinística por **{theme.appName}** — {theme.subtitle}",
        "",
        f"- **Execução (Run ID):** `{run_id}`",
        f"- **Data de emissão:** `{generated_at}`",
        f"- **Fluxo:** `{graph.graph_id}` — {graph.name}",
        f"- **Empresa Auditada:** {profile.razao_social or 'Não informada'} ({profile.cnpj or 'CNPJ não informado'})",
        f"- **Perfil Fiscal:** {sector_label} · {regime_label} · UF {profile.uf_sede}",
        "- **Motor:** Polars + DuckDB (álgebra relacional pura, sem IA embarcada)",
        "",
        "## 1. Resumo das Etapas do Fluxo (Trilha de Auditoria)",
        "",
        "| Etapa | Tipo | Entrada | Passaram | Excluídos | Fundamentação Legal |",
        "| :--- | :--- | ---: | ---: | ---: | :--- |",
    ]

    for node_id in execution_order:
        s = summaries[node_id]
        if s.node_type == "note":
            continue
        legal_ref = s.base_legal.dispositivo_legal or "—"
        md_lines.append(
            f"| {s.label} | `{s.node_type}` | {s.input_count} | {s.approved_count} | "
            f"{s.excluded_count} | {legal_ref} |"
        )

    if opportunities:
        md_lines.extend(
            [
                "",
                "## 2. Perfil Empresarial & Oportunidades Fiscais Mapeadas (Regras Públicas e Guias)",
                "",
                f"- **Ramo de atividade:** {sector_label}",
                f"- **Regime tributário:** {regime_label}",
                f"- **UF sede:** {profile.uf_sede}",
                f"- **Características operacionais:** {'; '.join(feature_labels) if feature_labels else 'Nenhuma marcada'}",
                "",
            ]
        )
        for opp in opportunities:
            md_lines.extend(
                [
                    f"### [{opp.impacto}] {opp.titulo} (`{opp.tributo}`)",
                    f"- **Contexto:** {opp.resumo}",
                    f"- **Evidência / Vínculo com o lote:** {opp.evidencia_lote}",
                    f"- **Guia prático de validação:** {opp.guia_pratico}",
                    f"- **Base Legal Pública:** {opp.dispositivo_legal}",
                    "",
                ]
            )

    md_lines.extend(["## 3. Raciocínio Tributário Passo a Passo", ""])
    step_num = 0
    for node_id in execution_order:
        s = summaries[node_id]
        if s.node_type == "note":
            continue
        step_num += 1
        md_lines.append(f"### 3.{step_num}. {s.label}")
        if s.descricao_simples:
            md_lines.append(f"{s.descricao_simples}")
        if s.base_legal.dispositivo_legal:
            vigencia = s.base_legal.vigencia_inicio or "vigência aberta"
            md_lines.append(
                f"- **Base Legal:** {s.base_legal.dispositivo_legal} (vigência a partir de {vigencia})"
            )
        md_lines.append(
            f"- **Contagem auditada:** {s.input_count} entrada(s) → "
            f"**{s.approved_count} aprovada(s)** e **{s.excluded_count} excluída(s)**."
        )
        if s.applied_rules:
            md_lines.append("- **Regras declarativas aplicadas:**")
            for rule in s.applied_rules:
                md_lines.append(
                    f"  - `{rule.rule_id}` — **{rule.titulo}** "
                    f"(alíquota esperada: {_fmt_pct(rule.aliquota_esperada)} | "
                    f"{rule.dispositivo_legal})"
                )
        md_lines.append("")

    if dq_report is not None:
        md_lines.extend(
            [
                "## 4. Data Quality Fiscal na Entrada",
                "",
                f"- Arquivos XML lidos: **{dq_report.arquivos_lidos}**",
                f"- Notas fiscais únicas: **{dq_report.notas_unicas}**",
                f"- Itens lidos: **{dq_report.itens_lidos}**",
                f"- Erros críticos: **{dq_report.total_erros}** | Alertas: **{dq_report.total_alertas}**",
                "",
            ]
        )
        if dq_report.issues:
            md_lines.extend(
                [
                    "| Severidade | Código | Diagnóstico | Arquivo / Chave |",
                    "| :--- | :--- | :--- | :--- |",
                ]
            )
            for issue in dq_report.issues:
                ref = issue.arquivo or issue.chave_nfe or "Lote"
                md_lines.append(
                    f"| `{issue.severidade.upper()}` | `{issue.codigo}` | {issue.descricao} | `{ref}` |"
                )
            md_lines.append("")

    if excluded_samples:
        md_lines.extend(
            [
                "## 5. Trilha de Exclusões (Registros Descartados e Motivos)",
                "",
                "| Etapa | NF / Item | CFOP | Chave NF-e | Motivo da Exclusão |",
                "| :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for item in excluded_samples:
            md_lines.append(
                f"| {item['etapa']} | NF {item['numero_nf']} (item {item['n_item']}) | "
                f"`{item['cfop']}` | `{item['chave_nfe']}` | {item['motivo_exclusao']} |"
            )
        md_lines.append("")

    if calculation_rows:
        md_lines.extend(
            [
                "## 6. Memória de Cálculo por Item (Chave NF-e)",
                "",
                f"- **Base de Cálculo ICMS analisada:** {_fmt_brl(rule_metrics.get('total_bc_icms', 0))}",
                f"- **ICMS Destacado nas notas:** {_fmt_brl(rule_metrics.get('total_icms_destacado', 0))}",
                f"- **ICMS Esperado pela regra:** {_fmt_brl(rule_metrics.get('total_icms_esperado', 0))}",
                f"- **Diferença líquida (Destacado - Esperado):** {_fmt_brl(rule_metrics.get('total_diferenca_icms', 0))}",
                "",
                "| NF / Item | UF | CFOP | Base ICMS | Aliq. Nota | Aliq. Regra | ICMS Nota | ICMS Esperado | Diferença | Situação | Regra |",
                "| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- | :--- |",
            ]
        )
        for row in calculation_rows:
            uf_pair = f"{row.get('uf_emit', '')}->{row.get('uf_dest', '')}"
            md_lines.append(
                f"| NF {row.get('numero_nf')} / #{row.get('n_item')} | {uf_pair} | `{row.get('cfop')}` | "
                f"{_fmt_brl(row.get('v_bc_icms'))} | {_fmt_pct(row.get('p_icms'))} | "
                f"{_fmt_pct(row.get('aliquota_esperada'))} | {_fmt_brl(row.get('v_icms'))} | "
                f"{_fmt_brl(row.get('icms_esperado'))} | {_fmt_brl(row.get('diferenca_icms'))} | "
                f"`{row.get('situacao_fiscal')}` | `{row.get('regra_id')}` |"
            )
        md_lines.append("")

    markdown_text = "\n".join(md_lines)

    # 2. Montagem do HTML autocontido LARGO usando exclusivamente CSS Variables do BrandTheme
    logo_data_uri = _resolve_logo_data_uri(theme)
    logo_html = (
        f'<img class="brand-logo" src="{logo_data_uri}" alt="{html.escape(theme.logoAlt)}" />'
        if logo_data_uri
        else f'<div class="brand-fallback">{html.escape(theme.appName)}</div>'
    )

    step_rows_html = []
    for node_id in execution_order:
        s = summaries[node_id]
        if s.node_type == "note":
            continue
        legal_txt = html.escape(s.base_legal.dispositivo_legal or "—")
        step_rows_html.append(
            "<tr>"
            f"<td><strong>{html.escape(s.label)}</strong><div class='muted'>{html.escape(s.descricao_simples)}</div></td>"
            f"<td><code>{html.escape(s.node_type)}</code></td>"
            f"<td class='num'>{s.input_count}</td>"
            f"<td class='num'><span class='badge badge-approved'>{s.approved_count}</span></td>"
            f"<td class='num'><span class='badge badge-excluded'>{s.excluded_count}</span></td>"
            f"<td>{legal_txt}</td>"
            "</tr>"
        )

    # Seção Perfil da Empresa + Oportunidades Fiscais Determinísticas
    feature_pills = "".join(
        f"<span class='chip'>{html.escape(lbl)}</span>" for lbl in feature_labels
    )
    opp_cards_html = []
    for opp in opportunities:
        impact_cls = (
            "badge-approved"
            if opp.impacto == "ALTO"
            else ("badge-warning" if opp.impacto == "MEDIO" else "badge-neutral")
        )
        opp_cards_html.append(
            "<article class='opp-card'>"
            "<div class='opp-head'>"
            f"<strong>{html.escape(opp.titulo)}</strong>"
            "<div class='opp-tags'>"
            f"<span class='badge {impact_cls}'>Impacto {html.escape(opp.impacto)}</span>"
            f"<code>{html.escape(opp.tributo)}</code>"
            "</div>"
            "</div>"
            f"<p class='opp-summary'>{html.escape(opp.resumo)}</p>"
            f"<div class='opp-evidence'><strong>Evidência no lote:</strong> {html.escape(opp.evidencia_lote)}</div>"
            f"<div class='opp-guide'><strong>Guia prático de validação:</strong> {html.escape(opp.guia_pratico)}</div>"
            f"<div class='muted'><strong>Base legal pública:</strong> {html.escape(opp.dispositivo_legal)}</div>"
            "</article>"
        )

    company_display = profile.razao_social or "Empresa em Auditoria"
    cnpj_display = f" · CNPJ {profile.cnpj}" if profile.cnpj else ""
    opportunities_html = (
        "<section class='card'>"
        "<h2>Perfil da Empresa Auditada &amp; Oportunidades Fiscais (Regras Públicas e Guias)</h2>"
        "<div class='profile-bar'>"
        f"<div><strong>{html.escape(company_display)}</strong><span class='muted'>{html.escape(cnpj_display)}</span></div>"
        "<div class='profile-pills'>"
        f"<span class='chip chip-primary'>{html.escape(sector_label)}</span>"
        f"<span class='chip chip-primary'>{html.escape(regime_label)}</span>"
        f"<span class='chip'>UF {html.escape(profile.uf_sede)}</span>"
        "</div>"
        "</div>"
        + (f"<div class='feature-list'>{feature_pills}</div>" if feature_pills else "")
        + (
            f"<div class='opp-grid'>{''.join(opp_cards_html)}</div>"
            if opp_cards_html
            else "<p class='muted'>Nenhuma oportunidade setorial mapeada para o perfil selecionado.</p>"
        )
        + "</section>"
    )

    dq_html = ""
    if dq_report is not None:
        dq_items_html = []
        for issue in dq_report.issues:
            badge_cls = "badge-excluded" if issue.severidade == "error" else "badge-warning"
            ref = issue.arquivo or issue.chave_nfe or "Lote"
            dq_items_html.append(
                "<tr>"
                f"<td><span class='badge {badge_cls}'>{html.escape(issue.severidade.upper())}</span></td>"
                f"<td><code>{html.escape(issue.codigo)}</code></td>"
                f"<td><strong>{html.escape(issue.titulo)}</strong><div class='muted'>{html.escape(issue.descricao)}</div></td>"
                f"<td><code class='wrap-code'>{html.escape(str(ref))}</code></td>"
                "</tr>"
            )
        dq_html = (
            "<section class='card'>"
            "<h2>Data Quality Fiscal na Entrada</h2>"
            "<div class='kpi-grid'>"
            f"<div class='kpi'><span class='kpi-label'>Arquivos XML</span><strong>{dq_report.arquivos_lidos}</strong></div>"
            f"<div class='kpi'><span class='kpi-label'>Notas Únicas</span><strong>{dq_report.notas_unicas}</strong></div>"
            f"<div class='kpi'><span class='kpi-label'>Erros Críticos</span><strong class='txt-excluded'>{dq_report.total_erros}</strong></div>"
            f"<div class='kpi'><span class='kpi-label'>Alertas</span><strong class='txt-warning'>{dq_report.total_alertas}</strong></div>"
            "</div>"
            + (
                "<table><thead><tr><th>Severidade</th><th>Código</th><th>Diagnóstico</th><th>Referência</th></tr></thead>"
                f"<tbody>{''.join(dq_items_html)}</tbody></table>"
                if dq_items_html
                else "<p class='muted'>Nenhuma inconsistência encontrada no lote ingerido.</p>"
            )
            + "</section>"
        )

    excl_html = ""
    if excluded_samples:
        excl_rows_html = [
            "<tr>"
            f"<td>{html.escape(str(item['etapa']))}</td>"
            f"<td class='nowrap'>NF {html.escape(str(item['numero_nf']))} / #{html.escape(str(item['n_item']))}</td>"
            f"<td><code>{html.escape(str(item['cfop']))}</code></td>"
            f"<td><code class='chave'>{html.escape(str(item['chave_nfe']))}</code></td>"
            f"<td><span class='txt-excluded'>{html.escape(str(item['motivo_exclusao']))}</span></td>"
            "</tr>"
            for item in excluded_samples
        ]
        excl_html = (
            "<section class='card'>"
            "<h2>Trilha de Exclusões (Audit Drill-Through)</h2>"
            "<p class='muted'>Cada registro descartado no fluxo preserva sua chave fiscal e o motivo exato da exclusão.</p>"
            "<table><thead><tr><th>Etapa</th><th>NF / Item</th><th>CFOP</th><th>Chave NF-e</th><th>Motivo da Exclusão</th></tr></thead>"
            f"<tbody>{''.join(excl_rows_html)}</tbody></table>"
            "</section>"
        )

    calc_html = ""
    if calculation_rows:
        calc_rows_html = []
        for row in calculation_rows:
            situacao = str(row.get("situacao_fiscal", ""))
            badge_cls = "badge-approved" if situacao == "CONFORME" else "badge-warning"
            calc_rows_html.append(
                "<tr>"
                f"<td class='nowrap'>NF {html.escape(str(row.get('numero_nf')))} / #{html.escape(str(row.get('n_item')))}</td>"
                f"<td class='nowrap'>{html.escape(str(row.get('uf_emit')))} → {html.escape(str(row.get('uf_dest')))}</td>"
                f"<td><code>{html.escape(str(row.get('cfop')))}</code></td>"
                f"<td class='num'>{html.escape(_fmt_brl(row.get('v_bc_icms')))}</td>"
                f"<td class='num'>{html.escape(_fmt_pct(row.get('p_icms')))}</td>"
                f"<td class='num'>{html.escape(_fmt_pct(row.get('aliquota_esperada')))}</td>"
                f"<td class='num'>{html.escape(_fmt_brl(row.get('v_icms')))}</td>"
                f"<td class='num'>{html.escape(_fmt_brl(row.get('icms_esperado')))}</td>"
                f"<td class='num'><strong>{html.escape(_fmt_brl(row.get('diferenca_icms')))}</strong></td>"
                f"<td><span class='badge {badge_cls}'>{html.escape(situacao)}</span></td>"
                f"<td><code class='wrap-code'>{html.escape(str(row.get('regra_id')))}</code></td>"
                "</tr>"
            )
        calc_html = (
            "<section class='card'>"
            "<h2>Memória de Cálculo Determinística (Item a Item)</h2>"
            "<div class='kpi-grid'>"
            f"<div class='kpi'><span class='kpi-label'>Base ICMS Analisada</span><strong>{html.escape(_fmt_brl(rule_metrics.get('total_bc_icms', 0)))}</strong></div>"
            f"<div class='kpi'><span class='kpi-label'>ICMS Destacado</span><strong>{html.escape(_fmt_brl(rule_metrics.get('total_icms_destacado', 0)))}</strong></div>"
            f"<div class='kpi'><span class='kpi-label'>ICMS Esperado</span><strong>{html.escape(_fmt_brl(rule_metrics.get('total_icms_esperado', 0)))}</strong></div>"
            f"<div class='kpi'><span class='kpi-label'>Diferença Líquida</span><strong>{html.escape(_fmt_brl(rule_metrics.get('total_diferenca_icms', 0)))}</strong></div>"
            "</div>"
            "<table class='calc-table'><thead><tr>"
            "<th>NF / Item</th><th>UF</th><th>CFOP</th><th class='num'>Base ICMS</th>"
            "<th class='num'>Alíq. NF</th><th class='num'>Alíq. Regra</th>"
            "<th class='num'>ICMS NF</th><th class='num'>ICMS Regra</th>"
            "<th class='num'>Diferença</th><th>Situação</th><th>Regra</th>"
            "</tr></thead>"
            f"<tbody>{''.join(calc_rows_html)}</tbody></table>"
            "</section>"
        )

    legal_cards = []
    for node_id in execution_order:
        s = summaries[node_id]
        for rule in s.applied_rules:
            legal_cards.append(
                "<div class='legal-item'>"
                f"<div class='legal-head'><strong>{html.escape(rule.titulo)}</strong> <code>{html.escape(rule.rule_id)}</code></div>"
                f"<p>{html.escape(rule.descricao_simples)}</p>"
                f"<div class='muted'><strong>Base Legal:</strong> {html.escape(rule.dispositivo_legal)} · "
                f"<strong>Vigência:</strong> {html.escape(rule.vigencia_inicio)} a {html.escape(rule.vigencia_fim or 'vigente')} · "
                f"<strong>Alíquota Esperada:</strong> {html.escape(_fmt_pct(rule.aliquota_esperada))}</div>"
                "</div>"
            )
    legal_section = (
        "<section class='card'><h2>Fundamentação Legal Aplicada</h2>"
        + "".join(legal_cards)
        + "</section>"
        if legal_cards
        else ""
    )

    css_tokens = f"""
    :root {{
      --brand-primary: {theme.brand.primary};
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
      overflow-x: hidden;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background-color: var(--brand-background);
      color: var(--brand-text-primary);
      line-height: 1.48;
    }}
    body {{ padding: 20px 24px; }}
    .container {{ width: 100%; max-width: 1560px; margin: 0 auto; display: flex; flex-direction: column; gap: 18px; }}
    header.dossier-header {{
      background-color: var(--brand-surface);
      border: 1px solid var(--brand-border);
      border-top: 4px solid var(--brand-primary);
      border-radius: 12px;
      padding: 20px 22px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 20px;
      flex-wrap: wrap;
    }}
    .brand-logo {{ max-height: 54px; width: auto; object-fit: contain; }}
    .brand-fallback {{ font-size: 26px; font-weight: 800; color: var(--brand-secondary); }}
    .header-meta {{ text-align: right; font-size: 12px; color: var(--brand-text-muted); }}
    h1 {{ margin: 4px 0 4px 0; font-size: 22px; color: var(--brand-secondary); }}
    h2 {{ margin: 0 0 12px 0; font-size: 16px; color: var(--brand-secondary); border-bottom: 1px solid var(--brand-border); padding-bottom: 6px; }}
    .card {{
      background-color: var(--brand-surface);
      border: 1px solid var(--brand-border);
      border-radius: 12px;
      padding: 18px 20px;
    }}
    .muted {{ color: var(--brand-text-muted); font-size: 12px; }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
      gap: 10px;
      margin-bottom: 14px;
    }}
    .kpi {{
      background-color: var(--brand-background);
      border: 1px solid var(--brand-border);
      border-radius: 10px;
      padding: 10px 14px;
      display: flex;
      flex-direction: column;
      gap: 3px;
    }}
    .kpi-label {{ font-size: 11px; color: var(--brand-text-muted); }}
    .kpi strong {{ font-size: 17px; color: var(--brand-secondary); }}
    .profile-bar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
      margin-bottom: 10px;
    }}
    .profile-pills, .feature-list {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-bottom: 12px;
    }}
    .chip {{
      display: inline-block;
      padding: 3px 9px;
      border-radius: 999px;
      font-size: 11px;
      background-color: var(--brand-background);
      border: 1px solid var(--brand-border);
      color: var(--brand-text-muted);
    }}
    .chip-primary {{
      border-color: var(--brand-primary);
      color: var(--brand-primary);
      font-weight: 700;
    }}
    .opp-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(420px, 1fr));
      gap: 12px;
    }}
    .opp-card {{
      background-color: var(--brand-background);
      border: 1px solid var(--brand-border);
      border-left: 4px solid var(--brand-primary);
      border-radius: 10px;
      padding: 13px 15px;
      display: flex;
      flex-direction: column;
      gap: 7px;
      font-size: 12px;
    }}
    .opp-head {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 8px;
    }}
    .opp-tags {{ display: flex; gap: 6px; align-items: center; flex-shrink: 0; }}
    .opp-summary {{ margin: 0; color: var(--brand-text-primary); }}
    .opp-evidence {{
      padding: 7px 10px;
      border-radius: 7px;
      background-color: var(--brand-surface);
      border: 1px solid var(--brand-border);
    }}
    .opp-guide {{ color: var(--brand-text-primary); }}
    table {{ width: 100%; border-collapse: collapse; font-size: 12px; table-layout: auto; }}
    .calc-table {{ font-size: 11.5px; }}
    th, td {{
      text-align: left;
      padding: 8px 6px;
      border-bottom: 1px solid var(--brand-border);
      vertical-align: top;
      overflow-wrap: anywhere;
    }}
    th {{
      color: var(--brand-text-muted);
      font-weight: 600;
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.02em;
      white-space: nowrap;
    }}
    .num {{ text-align: right; white-space: nowrap; }}
    .nowrap {{ white-space: nowrap; }}
    code {{
      background-color: var(--brand-background);
      border: 1px solid var(--brand-border);
      border-radius: 4px;
      padding: 1px 5px;
      font-size: 11px;
    }}
    .wrap-code {{ word-break: break-word; display: inline-block; }}
    .chave {{ font-size: 10.5px; word-break: break-all; }}
    .badge {{
      display: inline-block;
      padding: 2px 7px;
      border-radius: 999px;
      font-size: 10.5px;
      font-weight: 700;
      white-space: nowrap;
    }}
    .badge-approved {{ background-color: var(--status-approved-bg); color: var(--status-approved); }}
    .badge-excluded {{ background-color: var(--status-excluded-bg); color: var(--status-excluded); }}
    .badge-warning {{ background-color: var(--status-warning-bg); color: var(--status-warning); }}
    .badge-neutral {{ background-color: var(--brand-background); color: var(--brand-text-muted); border: 1px solid var(--brand-border); }}
    .txt-excluded {{ color: var(--status-excluded); }}
    .txt-warning {{ color: var(--status-warning); }}
    .legal-item {{
      border-left: 4px solid var(--brand-accent);
      background-color: var(--brand-background);
      padding: 11px 14px;
      border-radius: 8px;
      margin-bottom: 10px;
      font-size: 12.5px;
    }}
    .legal-head {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; }}
    footer {{ text-align: center; font-size: 12px; color: var(--brand-text-muted); padding-top: 6px; }}
  </style>
</head>
<body>
  <div class="container">
    <header class="dossier-header">
      <div>
        {logo_html}
        <h1>{html.escape(report_title)}</h1>
        <div class="muted">{html.escape(theme.subtitle)}</div>
      </div>
      <div class="header-meta">
        <div><strong>Execução:</strong> <code>{html.escape(run_id)}</code></div>
        <div><strong>Emitido em:</strong> {html.escape(generated_at)}</div>
        <div><strong>Motor:</strong> Polars + DuckDB (100% Determinístico)</div>
      </div>
    </header>

    <section class="card">
      <h2>Resumo das Etapas do Fluxo</h2>
      <table>
        <thead>
          <tr>
            <th>Etapa</th>
            <th>Tipo</th>
            <th class="num">Entrada</th>
            <th class="num">Passaram</th>
            <th class="num">Excluídos</th>
            <th>Base Legal</th>
          </tr>
        </thead>
        <tbody>
          {''.join(step_rows_html)}
        </tbody>
      </table>
    </section>

    {opportunities_html}
    {dq_html}
    {excl_html}
    {calc_html}
    {legal_section}

    <footer>
      Relatório determinístico gerado localmente por {html.escape(theme.appName)} — Zero caixa-preta e zero IA embarcada.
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
