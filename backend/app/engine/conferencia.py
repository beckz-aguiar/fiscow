"""Conferência de impostos por pacote de regras (Spec 0004 H3; Spec 0015).

Função pura: recebe a tabela de entrada e o pacote, devolve conferidos, excluídos e métricas.
Princípios (Constituição Art. I e V):

* **Dado ausente não vira zero.** Se faltar base, alíquota ou valor, o item recebe a situação
  ``DADOS_INSUFICIENTES`` em vez de ser declarado conforme ou divergente.
* **A vigência é aplicada.** Uma regra só confere documentos emitidos dentro da sua vigência.
  Itens que só se enquadram em regras fora da vigência vão para os Excluídos com o motivo.
* Valores em Decimal exato; a alíquota é aplicada com 8 casas e arredondada em centavos.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any

import polars as pl

from app.domain.models import LegalRule, LegalRulePack
from app.engine.conditions import build_condition_expr
from app.engine.dag import GraphValidationError

CONFORME = "CONFORME"
DIVERGENTE_A_MAIOR = "DIVERGENTE_A_MAIOR"
DIVERGENTE_A_MENOR = "DIVERGENTE_A_MENOR"
DADOS_INSUFICIENTES = "DADOS_INSUFICIENTES"

REGRA_FORA_DA_VIGENCIA = "FORA_DA_VIGENCIA"
REGRA_NAO_ENQUADRADA = "UNMATCHED_LEGAL_RULE"

MONEY = pl.Decimal(precision=18, scale=2)

#: Colunas reconhecidas como data do documento, em ordem de preferência
_DATE_COLUMNS = ("data_emissao", "DT_DOC")
_PARENT_DATE_RE = re.compile(r"^[a-z0-9]+_DT_DOC$")

RULE_OUTPUT_SCHEMA: dict[str, pl.DataType] = {
    "regra_id": pl.String(),
    "regra_titulo": pl.String(),
    "dispositivo_legal": pl.String(),
    "tributo": pl.String(),
    "base_calculo": MONEY,
    "aliquota_aplicada": pl.Float64(),
    "aliquota_esperada": pl.Float64(),
    "valor_destacado": MONEY,
    "valor_esperado": MONEY,
    "diferenca": MONEY,
    "situacao_fiscal": pl.String(),
}


@dataclass
class ConferenciaResult:
    approved: pl.DataFrame
    excluded: pl.DataFrame
    applied_rules: list[LegalRule]
    metrics: dict[str, Any] = field(default_factory=dict)


def document_date_column(columns: list[str]) -> str | None:
    """Coluna com a data do documento (NF-e: data_emissao; SPED: DT_DOC do registro pai)."""
    for name in _DATE_COLUMNS:
        if name in columns:
            return name
    return next((c for c in columns if _PARENT_DATE_RE.match(c)), None)


def _br(iso: str) -> str:
    d = date.fromisoformat(iso)
    return d.strftime("%d/%m/%Y")


def _periodo(rule: LegalRule) -> str:
    inicio = _br(rule.vigencia_inicio)
    return f"de {inicio} até {_br(rule.vigencia_fim)}" if rule.vigencia_fim else f"desde {inicio}"


def _vigencia_expr(rule: LegalRule, doc_date: pl.Expr | None) -> pl.Expr:
    """Verdadeiro quando o documento está na vigência da regra (ou a data é desconhecida)."""
    if doc_date is None:
        return pl.lit(True)
    inicio = date.fromisoformat(rule.vigencia_inicio)
    dentro = doc_date >= pl.lit(inicio)
    if rule.vigencia_fim:
        dentro = dentro & (doc_date <= pl.lit(date.fromisoformat(rule.vigencia_fim)))
    return doc_date.is_null() | dentro


def _money(expr: pl.Expr) -> pl.Expr:
    """Converte para Decimal(18,2) mantendo o vazio como vazio (nunca como zero)."""
    return expr.cast(MONEY, strict=False)


def _rule_frame(matched: pl.DataFrame, rule: LegalRule, pack: LegalRulePack) -> pl.DataFrame:
    """Calcula, em Decimal exato, o valor esperado de uma regra sobre as linhas que ela pegou."""
    campo_base = rule.campo_base or pack.campo_base
    campo_valor = rule.campo_valor or pack.campo_valor
    campo_aliq = rule.campo_aliquota or pack.campo_aliquota
    for col in (campo_base, campo_valor):
        if col not in matched.columns:
            raise GraphValidationError(
                f"A regra '{rule.rule_id}' usa a coluna '{col}', que não existe nos dados "
                "de entrada. "
                "Confira se o pacote de conferência combina com a origem (NF-e ou SPED)."
            )
    if rule.aliquota_do_campo:
        if rule.aliquota_do_campo not in matched.columns:
            raise GraphValidationError(
                f"A regra '{rule.rule_id}' usa a alíquota da coluna '{rule.aliquota_do_campo}', "
                "que não existe nos dados de entrada."
            )
        aliq_expr = pl.col(rule.aliquota_do_campo).cast(pl.Float64, strict=False)
    else:
        aliq_expr = pl.lit(float(rule.aliquota_esperada or 0.0))
    base = _money(pl.col(campo_base))
    # Fração da alíquota com 8 casas: base × fração arredondada em centavos (Constituição Art. I §5)
    fracao = (aliq_expr / 100.0).round(8).cast(pl.Decimal(precision=12, scale=8))
    esperado = (base * fracao).round(2).cast(MONEY)
    if rule.deduzir_campo:
        if rule.deduzir_campo not in matched.columns:
            raise GraphValidationError(
                f"A regra '{rule.rule_id}' desconta a coluna '{rule.deduzir_campo}', "
                "que não existe nos dados de entrada."
            )
        esperado = (esperado - _money(pl.col(rule.deduzir_campo))).cast(MONEY)
    destacado = _money(pl.col(campo_valor))
    diferenca = (destacado - esperado).cast(MONEY)
    tolerancia = pl.lit(Decimal(str(rule.tolerancia_valor)), dtype=MONEY)
    aplicada = (
        pl.col(campo_aliq).cast(pl.Float64, strict=False)
        if campo_aliq and campo_aliq in matched.columns
        else pl.lit(None, dtype=pl.Float64)
    )
    return matched.with_columns(
        pl.lit(rule.rule_id).alias("regra_id"),
        pl.lit(rule.titulo).alias("regra_titulo"),
        pl.lit(rule.dispositivo_legal).alias("dispositivo_legal"),
        pl.lit(rule.tributo or pack.tributo).alias("tributo"),
        base.alias("base_calculo"),
        aplicada.alias("aliquota_aplicada"),
        aliq_expr.cast(pl.Float64).alias("aliquota_esperada"),
        destacado.alias("valor_destacado"),
        esperado.alias("valor_esperado"),
        diferenca.alias("diferenca"),
    ).with_columns(
        pl.when(pl.col("diferenca").is_null())
        .then(pl.lit(DADOS_INSUFICIENTES))
        .when(pl.col("diferenca").abs() <= tolerancia)
        .then(pl.lit(CONFORME))
        .when(pl.col("diferenca") > 0)
        .then(pl.lit(DIVERGENTE_A_MAIOR))
        .otherwise(pl.lit(DIVERGENTE_A_MENOR))
        .alias("situacao_fiscal")
    )


def _sum(df: pl.DataFrame, col: str) -> float:
    if df.height == 0:
        return 0.0
    value = df[col].sum()
    return round(float(value), 2) if value is not None else 0.0


def apply_rule_pack(input_df: pl.DataFrame, pack: LegalRulePack) -> ConferenciaResult:
    """Aplica as regras na ordem do pacote: cada linha é conferida pela primeira regra vigente
    cujas condições ela atende. As demais vão para os Excluídos com o motivo."""
    sort_cols = [c for c in ("chave_nfe", "n_item", "arquivo", "linha") if c in input_df.columns]
    date_col = document_date_column(input_df.columns)
    doc_date = (
        pl.col(date_col).cast(pl.String).str.slice(0, 10).str.to_date("%Y-%m-%d", strict=False)
        if date_col
        else None
    )

    remaining = input_df.with_row_index("_row_idx").with_columns(
        pl.lit(None, dtype=pl.String).alias("_fora_vigencia")
    )
    frames: list[pl.DataFrame] = []
    applied: list[LegalRule] = []
    sem_data = 0
    for rule in pack.regras:
        if remaining.height == 0:
            break
        cond: pl.Expr = pl.lit(True)
        for c in rule.condicoes:
            cond = cond & build_condition_expr(c, input_df.columns).fill_null(False)
        vigente = _vigencia_expr(rule, doc_date)
        if doc_date is not None:
            motivo = pl.concat_str(
                [
                    pl.lit(
                        f"Fora da vigência: a regra {rule.rule_id} vale {_periodo(rule)} "
                        "e o documento é de "
                    ),
                    doc_date.dt.strftime("%d/%m/%Y"),
                ]
            )
            remaining = remaining.with_columns(
                pl.when(cond & ~vigente & pl.col("_fora_vigencia").is_null())
                .then(motivo)
                .otherwise(pl.col("_fora_vigencia"))
                .alias("_fora_vigencia")
            )
        hit = cond & vigente
        matched = remaining.filter(hit)
        if matched.height > 0:
            applied.append(rule)
            sem_data += (
                matched.height
                if doc_date is None
                else int(matched.select(doc_date.is_null().sum()).item())
            )
            frames.append(_rule_frame(matched.drop("_fora_vigencia"), rule, pack))
            remaining = remaining.filter(~hit)

    if frames:
        approved = pl.concat(frames, how="vertical_relaxed").sort("_row_idx").drop("_row_idx")
        if sort_cols:
            approved = approved.sort(sort_cols)
    else:
        approved = pl.DataFrame(schema={**dict(input_df.schema), **RULE_OUTPUT_SCHEMA})

    fora = remaining.filter(pl.col("_fora_vigencia").is_not_null()).height
    excluded = remaining.with_columns(
        pl.coalesce(
            pl.col("_fora_vigencia"),
            pl.lit(f"Item não enquadrado em nenhuma regra vigente do pacote '{pack.nome}'"),
        ).alias("motivo_exclusao"),
        pl.when(pl.col("_fora_vigencia").is_not_null())
        .then(pl.lit(REGRA_FORA_DA_VIGENCIA))
        .otherwise(pl.lit(REGRA_NAO_ENQUADRADA))
        .alias("regra_id"),
    ).drop("_row_idx", "_fora_vigencia")
    if sort_cols and excluded.height:
        excluded = excluded.sort(sort_cols)

    situacoes = (
        dict(approved.group_by("situacao_fiscal").len().iter_rows()) if approved.height else {}
    )
    conformes = int(situacoes.get(CONFORME, 0))
    divergentes = int(situacoes.get(DIVERGENTE_A_MAIOR, 0)) + int(
        situacoes.get(DIVERGENTE_A_MENOR, 0)
    )
    # Totais só dos itens com dados completos: destacado e esperado ficam comparáveis
    completos = approved.filter(pl.col("diferenca").is_not_null()) if approved.height else approved
    tributos = sorted(set(approved["tributo"].to_list())) if approved.height else [pack.tributo]
    metrics: dict[str, Any] = {
        "pack_id": pack.pack_id,
        "pack_nome": pack.nome,
        "pack_versao": pack.versao,
        "pack_origem": pack.origem,
        "tributo": ", ".join(tributos),
        "total_base": _sum(completos, "base_calculo"),
        "total_destacado": _sum(completos, "valor_destacado"),
        "total_esperado": _sum(completos, "valor_esperado"),
        "total_diferenca": _sum(completos, "diferenca"),
        "itens_conformes": conformes,
        "itens_divergentes": divergentes,
        "itens_dados_insuficientes": int(situacoes.get(DADOS_INSUFICIENTES, 0)),
        "itens_fora_vigencia": fora,
        "itens_nao_enquadrados": excluded.height - fora,
        "coluna_data_vigencia": date_col,
        "itens_vigencia_nao_verificada": sem_data,
    }
    return ConferenciaResult(approved, excluded, applied, metrics)
