"""Avaliador determinístico de oportunidades fiscais por perfil empresarial e dados do lote."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from app.config import RULES_PACKS_DIR, resolve_data_directory
from app.domain.models import (
    CompanyProfile,
    CompanySector,
    DetectProfileResponse,
    FiscalOpportunityFinding,
    FiscalOpportunityPack,
)
from app.parsers.nfe_xml import parse_nfe_directory

SECTOR_LABELS: dict[str, str] = {
    "industria": "Indústria / Manufatura",
    "comercio_atacadista": "Comércio Atacadista / Distribuição",
    "comercio_varejista": "Comércio Varejista",
    "transporte_logistica": "Transporte e Logística",
    "agronegocio": "Agronegócio / Agroindústria",
    "servicos": "Prestação de Serviços",
}

REGIME_LABELS: dict[str, str] = {
    "lucro_real": "Lucro Real (Não Cumulativo)",
    "lucro_presumido": "Lucro Presumido",
    "simples_nacional": "Simples Nacional",
}

FEATURE_LABELS: dict[str, str] = {
    "usa_materiais_intermediarios": (
        "Consome materiais intermediários / embalagens no processo produtivo"
    ),
    "opera_interestadual": "Realiza operações interestaduais frequentes",
    "possui_frete_insumos": "Arca com frete na aquisição de insumos/mercadorias",
    "consome_energia_eletrica_producao": "Alto consumo de energia elétrica na produção/operação",
    "vende_produtos_st_monofasico": "Comercializa itens com ICMS-ST ou PIS/COFINS monofásico",
    "exporta_mercadorias": "Realiza exportação direta ou equiparada",
}


def _fmt_brl(value: float) -> str:
    formatted = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def load_opportunities_pack(base_dir: Path | None = None) -> FiscalOpportunityPack | None:
    """Carrega o catálogo público de oportunidades setoriais em YAML."""
    root = (base_dir or RULES_PACKS_DIR).resolve()
    pack_path = root / "oportunidades_fiscais_setoriais.yaml"
    if not pack_path.is_file():
        return None
    with pack_path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    return FiscalOpportunityPack.model_validate(raw)


def evaluate_fiscal_opportunities(
    profile: CompanyProfile,
    calculation_rows: list[dict[str, Any]],
    rule_metrics: dict[str, Any],
    base_dir: Path | None = None,
) -> list[FiscalOpportunityFinding]:
    """Cruza perfil da empresa + dados reais do lote contra o guia YAML de oportunidades."""
    pack = load_opportunities_pack(base_dir=base_dir)
    if pack is None:
        return []

    total_icms_destacado = float(rule_metrics.get("total_destacado", 0.0) or 0.0)
    total_bc_icms = float(rule_metrics.get("total_base", 0.0) or 0.0)

    itens_a_maior = [
        row for row in calculation_rows if str(row.get("situacao_fiscal")) == "DIVERGENTE_A_MAIOR"
    ]
    valor_a_maior = round(
        sum(float(row.get("diferenca", 0.0) or 0.0) for row in itens_a_maior), 2
    )
    cfops_lote = sorted({str(row.get("cfop", "")) for row in calculation_rows if row.get("cfop")})
    ufs_dest = sorted(
        {str(row.get("uf_dest", "")) for row in calculation_rows if row.get("uf_dest")}
    )

    profile_features = set(profile.caracteristicas)
    findings: list[FiscalOpportunityFinding] = []

    for rule in pack.oportunidades:
        if rule.ramos and profile.ramo_atividade not in rule.ramos:
            continue
        if rule.regimes and profile.regime_tributario not in rule.regimes:
            continue
        if rule.caracteristicas_qualquer and not (
            profile_features.intersection(rule.caracteristicas_qualquer)
        ):
            continue
        if rule.exige_divergencia_maior and valor_a_maior <= 0:
            continue
        if rule.exige_icms_destacado and total_icms_destacado <= 0:
            continue

        # Monta evidência objetiva vinculada aos números reais do lote
        if rule.opportunity_id == "OPP_RESTITUICAO_ICMS_A_MAIOR_LOTE":
            evidencia = (
                f"Identificado(s) {len(itens_a_maior)} item(ns) com destaque de ICMS acima da "
                f"alíquota legal, somando {_fmt_brl(valor_a_maior)} em crédito/restituição."
            )
        elif rule.opportunity_id == "OPP_EXCLUSAO_ICMS_BASE_PIS_COFINS":
            aliq_pc = 0.0925 if profile.regime_tributario == "lucro_real" else 0.0365
            est_economia = round(total_icms_destacado * aliq_pc, 2)
            evidencia = (
                f"ICMS destacado nas saídas válidas do lote: {_fmt_brl(total_icms_destacado)}. "
                f"Impacto estimado de PIS/COFINS sobre essa parcela ({aliq_pc * 100:.2f}%): "
                f"{_fmt_brl(est_economia)}."
            )
        elif rule.opportunity_id == "OPP_OPERACOES_INTERESTADUAIS_DIFAL":
            evidencia = (
                f"Lote analisado contém CFOPs {', '.join(cfops_lote) or '—'} e destinos "
                f"{', '.join(ufs_dest) or '—'} sobre base de {_fmt_brl(total_bc_icms)}."
            )
        else:
            sector_lbl = SECTOR_LABELS.get(profile.ramo_atividade, profile.ramo_atividade)
            regime_lbl = REGIME_LABELS.get(profile.regime_tributario, profile.regime_tributario)
            evidencia = (
                f"Aplicável ao perfil {sector_lbl} ({regime_lbl}, UF {profile.uf_sede}). "
                f"Lote auditado com base ICMS de {_fmt_brl(total_bc_icms)}."
            )

        findings.append(
            FiscalOpportunityFinding(
                opportunity_id=rule.opportunity_id,
                titulo=rule.titulo,
                tributo=rule.tributo,
                impacto=rule.impacto,
                resumo=rule.resumo,
                evidencia_lote=evidencia,
                guia_pratico=rule.guia_pratico,
                dispositivo_legal=rule.dispositivo_legal,
            )
        )

    impact_rank = {"ALTO": 0, "MEDIO": 1, "BAIXO": 2}
    findings.sort(key=lambda f: (impact_rank.get(f.impacto, 9), f.titulo))
    return findings


def _format_cnpj(raw: str) -> str:
    """Formata CNPJ numérico ou alfanumérico (IN RFB nº 2.229/2024): 12 posições de letras ou
    números e 2 dígitos verificadores numéricos. Fora desse padrão, devolve o texto original."""
    chars = "".join(ch for ch in raw.upper() if ch.isascii() and ch.isalnum())
    if len(chars) == 14 and chars[12:].isdigit():
        return f"{chars[:2]}.{chars[2:5]}.{chars[5:8]}/{chars[8:12]}-{chars[12:]}"
    return raw


def detect_company_profile_from_xmls(source_dir: str) -> DetectProfileResponse:
    """Infere dados objetivos do perfil empresarial a partir dos XMLs de NF-e."""
    directory = resolve_data_directory(source_dir)
    ingested = parse_nfe_directory(directory)
    df = ingested.approved_df

    signals: list[str] = []
    if df.height == 0:
        return DetectProfileResponse(
            profile=CompanyProfile(),
            detected_signals=["Nenhum XML encontrado na pasta para inferir o perfil."],
        )

    razao = str(df["razao_emit"][0] or "")
    cnpj_raw = str(df["cnpj_emit"][0] or "")
    uf_sede = str(df["uf_emit"][0] or "SP").upper()
    if razao:
        signals.append(f"Emitente identificado nos XMLs: {razao} (UF {uf_sede}).")

    cfops = {str(c) for c in df["cfop"].to_list() if c}
    csts = {str(c) for c in df["cst_icms"].to_list() if c}
    ufs_dest = {str(u).upper() for u in df["uf_dest"].to_list() if u}

    # Heurística determinística de ramo por CFOP e razão social
    razao_up = razao.upper()
    sector: CompanySector = "comercio_atacadista"
    if any(c in {"5101", "6101", "5124", "6124"} for c in cfops) or "IND" in razao_up:
        sector = "industria"
        signals.append("Ramo sugerido: Indústria (CFOP de produção própria ou razão social).")
    elif "VAREJ" in razao_up or "SUPERMERC" in razao_up or "LOJA" in razao_up:
        sector = "comercio_varejista"
        signals.append("Ramo sugerido: Comércio Varejista (identificado na razão social).")
    elif "TRANSP" in razao_up or "LOGIST" in razao_up:
        sector = "transporte_logistica"
        signals.append("Ramo sugerido: Transporte e Logística.")
    elif "AGRO" in razao_up or "FAZEND" in razao_up:
        sector = "agronegocio"
        signals.append("Ramo sugerido: Agronegócio.")
    else:
        signals.append(
            "Ramo sugerido: Comércio Atacadista / Distribuição (CFOPs de revenda 5102/6102)."
        )

    features: list[str] = []
    if any(c.startswith("6") for c in cfops) or any(u != uf_sede for u in ufs_dest):
        features.append("opera_interestadual")
        signals.append("Operações interestaduais detectadas (CFOP 6xxx ou UF destino distinta).")
    if any(c.startswith("7") or c in {"5501", "6501"} for c in cfops):
        features.append("exporta_mercadorias")
        signals.append("Operações de exportação detectadas nos CFOPs.")
    if any(c in {"10", "30", "60", "70", "201", "202", "500"} for c in csts):
        features.append("vende_produtos_st_monofasico")
        signals.append("CST/CSOSN com indicação de ICMS-ST detectado nas notas.")
    if sector == "industria":
        features.append("usa_materiais_intermediarios")
        signals.append(
            "Perfil industrial: sugerida revisão de materiais intermediários (confirmar)."
        )

    signals.append(
        "Regime tributário e características de compras/energia devem ser confirmados pelo auditor."
    )

    return DetectProfileResponse(
        profile=CompanyProfile(
            razao_social=razao,
            cnpj=_format_cnpj(cnpj_raw),
            uf_sede=uf_sede,
            ramo_atividade=sector,
            regime_tributario="lucro_real",
            caracteristicas=features,
        ),
        detected_signals=signals,
    )
