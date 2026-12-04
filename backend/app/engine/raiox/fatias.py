"""Fatias de valor do Raio-X do imposto (Spec 0017, T-010).

Transforma os itens das notas (leitor de NF-e) e os resultados das etapas "Conferir impostos" numa
tabela longa de **fatias**: cada linha é um pedaço do valor de um item que vai de uma coluna do
Sankey para a seguinte, com o valor declarado na nota, o valor esperado pela regra (quando houver),
a situação da conferência e a regra aplicada.

Colunas do Sankey (sempre as mesmas):
  0. agrupamento escolhido (operação, produto, NCM, nota, cliente, UF);
  1. composição do valor: mercadoria (líquida de desconto e desoneração deduzida), tributos "por
     fora", acréscimos (frete, seguro, outras, serviços) e "não explicado";
  2. tributo: os "por dentro" saem da mercadoria (ICMS, FCP, PIS, COFINS) e o resto da mercadoria
     é "sem tributos"; os "por fora" passam direto;
  3. situação da conferência de cada tributo.

Regras de modelagem (ver a spec):
* Campo ausente não vira zero: tributo sem valor declarado não gera faixa (aparece no resumo).
* No cenário "esperado" o **preço fica fixo**: corrigir um tributo "por dentro" muda a fatia
  "sem tributos", não a mercadoria.
* Diferença entre o total da nota e a soma dos componentes vira a fatia "não explicado".
* Notas canceladas ou denegadas ficam fora (contadas no resumo).
* DIFAL, IBS e CBS (teste de 2026) não compõem o total da nota: viram fatias "info:" que o Sankey
  não desenha, mas o resumo soma.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import polars as pl

from app.domain.composicao import COMPONENTES, Componente
from app.domain.privacy import mask_cpf

ZERO = Decimal("0.00")
TOLERANCIA = Decimal("0.02")
MONEY = pl.Decimal(precision=18, scale=2)

#: Situações da coluna 3, na ordem de exibição
SITUACOES: tuple[str, ...] = (
    "conforme",
    "a_mais",
    "a_menos",
    "dados_insuficientes",
    "fora_vigencia",
    "sem_regra",
    "aguardando_regime",
    "recolhido_das",
)
_DE_CONFERENCIA = {
    "CONFORME": "conforme",
    "DIVERGENTE_A_MAIOR": "a_mais",
    "DIVERGENTE_A_MENOR": "a_menos",
    "DADOS_INSUFICIENTES": "dados_insuficientes",
}

POR_DENTRO = ("icms", "fcp", "pis", "cofins")
POR_FORA = ("ipi", "icms_st", "fcp_st", "icms_mono_reten", "ii", "ipi_devol", "pis_st", "cofins_st")
ACRESCIMOS = ("frete", "seguro", "outras")

_CAMPOS_REGRA = ("regra_node_id", "regra_pack_id", "regra_id", "regra_titulo", "dispositivo_legal")
#: Como a regra chegou ao valor esperado (para explicar o porquê de a mais / a menos)
_CAMPOS_CALCULO = ("base_calculo", "aliquota_aplicada", "aliquota_esperada")

FATIAS_SCHEMA: dict[str, pl.DataType] = {
    "chave_nfe": pl.String(),
    "n_item": pl.Int64(),
    "numero_nf": pl.Int64(),
    "data_emissao": pl.String(),
    "operacao": pl.String(),
    "c_prod": pl.String(),
    "x_prod": pl.String(),
    "ncm": pl.String(),
    "cfop": pl.String(),
    "uf_dest": pl.String(),
    "cliente": pl.String(),
    "coluna1": pl.String(),
    "coluna2": pl.String(),
    "situacao": pl.String(),
    "valor_declarado": MONEY,
    "valor_esperado": MONEY,
    "regra_node_id": pl.String(),
    "regra_pack_id": pl.String(),
    "regra_id": pl.String(),
    "regra_titulo": pl.String(),
    "dispositivo_legal": pl.String(),
    "base_calculo": MONEY,
    "aliquota_aplicada": pl.Float64(),
    "aliquota_esperada": pl.Float64(),
}


@dataclass(frozen=True)
class Conferencia:
    """Resultado de uma etapa "Conferir impostos" da execução."""

    node_id: str
    pack_id: str
    componente: str
    approved: pl.DataFrame
    excluded: pl.DataFrame


def componente_do_campo(campo_valor: str) -> Componente | None:
    """Qual componente uma conferência confere, pelo campo de valor do pacote."""
    for c in COMPONENTES:
        if campo_valor in (c.nfe, c.sped_item):
            return c
    return None


def operacao(cfop: str, fin_nfe: str) -> str:
    """Rótulo da operação pelo 1º dígito do CFOP (e devolução pela finalidade da nota)."""
    if fin_nfe == "4":
        return "Devoluções"
    return {
        "1": "Entradas do estado",
        "2": "Entradas de outros estados",
        "3": "Entradas do exterior",
        "5": "Saídas no estado",
        "6": "Saídas para outros estados",
        "7": "Saídas para o exterior",
    }.get((cfop or "?")[:1], "Outras operações")


def _cliente(row: dict[str, Any]) -> str:
    doc = row.get("cnpj_dest") or ""
    if not doc and row.get("cpf_dest"):
        doc = str(mask_cpf(str(row["cpf_dest"])))
    nome = row.get("razao_dest") or ""
    return f"{nome} ({doc})" if nome and doc else (nome or doc or "Sem destinatário")


def _d(v: Any) -> Decimal | None:
    return v if isinstance(v, Decimal) else (Decimal(str(v)) if v is not None else None)


def _indice_conferencias(
    conferencias: Iterable[Conferencia],
) -> tuple[dict[tuple[str, int, str], dict[str, Any]], dict[tuple[str, int, str], str]]:
    """(chave, item, componente) → resultado da 1ª conferência que conferiu; e motivos de fora."""
    conferidos: dict[tuple[str, int, str], dict[str, Any]] = {}
    fora: dict[tuple[str, int, str], str] = {}
    for conf in conferencias:
        if {"chave_nfe", "n_item"} - set(conf.approved.columns):
            continue
        for r in conf.approved.iter_rows(named=True):
            k = (str(r["chave_nfe"]), int(r["n_item"]), conf.componente)
            if k not in conferidos:
                conferidos[k] = {
                    "situacao": _DE_CONFERENCIA.get(str(r.get("situacao_fiscal")), "sem_regra"),
                    "valor_esperado": _d(r.get("valor_esperado")),
                    "regra_node_id": conf.node_id,
                    "regra_pack_id": conf.pack_id,
                    "regra_id": r.get("regra_id"),
                    "regra_titulo": r.get("regra_titulo"),
                    "dispositivo_legal": r.get("dispositivo_legal"),
                    "base_calculo": _d(r.get("base_calculo")),
                    "aliquota_aplicada": r.get("aliquota_aplicada"),
                    "aliquota_esperada": r.get("aliquota_esperada"),
                }
        if {"chave_nfe", "n_item", "regra_id"} - set(conf.excluded.columns):
            continue
        for r in conf.excluded.iter_rows(named=True):
            k = (str(r["chave_nfe"]), int(r["n_item"]), conf.componente)
            motivo = "fora_vigencia" if r.get("regra_id") == "FORA_DA_VIGENCIA" else "sem_regra"
            # "fora da vigência" é mais informativo que "sem regra": prevalece
            if fora.get(k) != "fora_vigencia":
                fora[k] = motivo
    return conferidos, fora


_NFE_COL = {c.id: c.nfe or "" for c in COMPONENTES}


class _Item:
    """Monta as fatias de um item (separado do laço para ser lido e testado com calma)."""

    def __init__(
        self,
        row: dict[str, Any],
        conferidos: dict[tuple[str, int, str], dict[str, Any]],
        fora: dict[tuple[str, int, str], str],
        padrao: dict[str, str],
    ) -> None:
        self.row = row
        self.chave = str(row["chave_nfe"])
        self.n_item = int(row["n_item"])
        self.conferidos = conferidos
        self.fora = fora
        self.padrao = padrao
        self.base = {
            "chave_nfe": self.chave,
            "n_item": self.n_item,
            "numero_nf": row.get("numero_nf"),
            "data_emissao": row.get("data_emissao"),
            "operacao": operacao(str(row.get("cfop") or ""), str(row.get("fin_nfe") or "")),
            "c_prod": row.get("c_prod"),
            "x_prod": row.get("x_prod"),
            "ncm": row.get("ncm"),
            "cfop": row.get("cfop"),
            "uf_dest": row.get("uf_dest"),
            "cliente": _cliente(row),
        }
        self.linhas: list[dict[str, Any]] = []
        self.soma = ZERO  # parte do total da nota explicada por este item

    def _valor(self, comp: str) -> Decimal | None:
        return _d(self.row.get(_NFE_COL[comp]))

    def _tributo(self, comp: str) -> tuple[Decimal | None, dict[str, Any]]:
        k = (self.chave, self.n_item, comp)
        if k in self.conferidos:
            info = self.conferidos[k]
            return info["valor_esperado"], info
        return None, {"situacao": self.fora.get(k) or self.padrao.get(comp, "sem_regra")}

    def _add(
        self,
        coluna1: str,
        coluna2: str | None,
        declarado: Decimal,
        esperado: Decimal | None = None,
        info: dict[str, Any] | None = None,
    ) -> None:
        info = info or {}
        self.linhas.append(
            {
                **self.base,
                "coluna1": coluna1,
                "coluna2": coluna2,
                "situacao": info.get("situacao"),
                "valor_declarado": declarado,
                "valor_esperado": esperado if esperado is not None else declarado,
                **{k: info.get(k) for k in _CAMPOS_REGRA},
                **{k: info.get(k) for k in _CAMPOS_CALCULO},
            }
        )

    def montar(self, resumo: dict[str, Any]) -> None:
        row = self.row
        # 1. Mercadoria líquida: desconto e desoneração deduzida saem do valor
        deson = self._valor("icms_deson") if row.get("ind_deduz_deson") == "1" else None
        mercadoria = (self._valor("mercadoria") or ZERO) - (self._valor("desconto") or ZERO)
        mercadoria -= deson or ZERO
        self.soma += mercadoria

        dentro_decl = ZERO
        dentro_esp = ZERO
        for comp in POR_DENTRO:
            valor = self._valor(comp)
            esperado, info = self._tributo(comp)
            if valor is None:
                # Sem valor na nota não há faixa; a conferência marcou "dados insuficientes"
                if info.get("situacao") == "dados_insuficientes":
                    resumo["tributos_sem_valor"] += 1
                continue
            dentro_decl += valor
            dentro_esp += esperado if esperado is not None else valor
            self._add("mercadoria", f"t:{comp}", valor, esperado, info)
        # Preço fixo: corrigir um tributo "por dentro" muda só o que sobra sem tributos
        self._add(
            "mercadoria",
            "t:sem_tributos",
            max(mercadoria - dentro_decl, ZERO),
            max(mercadoria - dentro_esp, ZERO),
        )

        # 2. Tributos por fora (passam direto para a coluna de tributo)
        veiculo_novo = row.get("tp_op") == "2"
        for comp in POR_FORA:
            valor = self._valor(comp)
            if not valor:
                continue
            if comp in {"pis_st", "cofins_st"} and row.get(f"ind_soma_{comp}") != "1":
                continue
            if veiculo_novo and comp in {"icms_st", "fcp_st", "ipi_devol"}:
                continue
            esperado, info = self._tributo(comp)
            self.soma += valor
            self._add(comp, f"t:{comp}", valor, esperado, info)

        # 3. Acréscimos (terminam na coluna 1)
        for comp in ACRESCIMOS:
            valor = self._valor(comp)
            if valor:
                self.soma += valor
                self._add(comp, None, valor)

        # Informativos: não fazem parte do total da nota; ficam fora do Sankey (coluna1 "info:")
        for comp in ("difal", "ibs_uf", "ibs_mun", "cbs"):
            valor = self._valor(comp)
            if valor:
                self._add(f"info:{comp}", None, valor)


def montar_fatias(
    itens: pl.DataFrame,
    conferencias: Iterable[Conferencia],
    sem_conferencia: dict[str, str] | None = None,
) -> tuple[pl.DataFrame, dict[str, Any]]:
    """Fatias de valor de todos os itens + resumo (notas fora, informativos, não explicado).

    ``sem_conferencia`` diz a situação de um componente que nenhuma etapa conferiu (ex.:
    ``{"pis": "aguardando_regime"}``); o padrão é "sem_regra".
    """
    conferidos, fora = _indice_conferencias(conferencias)
    padrao = sem_conferencia or {}
    linhas: list[dict[str, Any]] = []
    resumo: dict[str, Any] = {
        "notas_fora": 0,
        "itens": 0,
        "tributos_sem_valor": 0,
        "excesso_componentes": ZERO,
    }
    notas_fora: set[str] = set()
    por_nota: dict[str, dict[str, Any]] = {}

    for row in itens.sort(["chave_nfe", "n_item"]).iter_rows(named=True):
        if row.get("status_nfe") in {"CANCELADA", "DENEGADA"}:
            notas_fora.add(str(row["chave_nfe"]))
            continue
        resumo["itens"] += 1
        item = _Item(row, conferidos, fora, padrao)
        item.montar(resumo)
        linhas.extend(item.linhas)
        nota = por_nota.setdefault(
            item.chave,
            {
                "base": {**item.base, "n_item": 0, "c_prod": None, "x_prod": None, "ncm": None},
                "v_nf": _d(row.get("v_nf_cabecalho")),
                "v_serv": _d(row.get("v_serv_cabecalho")),
                "soma": ZERO,
            },
        )
        nota["soma"] += item.soma

    # 4. Por nota: serviços e o que o total da nota tem a mais que os componentes
    for nota in por_nota.values():
        soma = nota["soma"]
        if nota["v_serv"]:
            soma += nota["v_serv"]
            linhas.append(_linha_nota(nota["base"], "servicos", nota["v_serv"]))
        if nota["v_nf"] is not None:
            resto = nota["v_nf"] - soma
            if resto > TOLERANCIA:
                linhas.append(_linha_nota(nota["base"], "nao_explicado", resto))
            elif resto < -TOLERANCIA:
                resumo["excesso_componentes"] += -resto

    resumo["notas_fora"] = len(notas_fora)
    if not linhas:
        return pl.DataFrame(schema=FATIAS_SCHEMA), resumo
    return pl.DataFrame(linhas, schema=FATIAS_SCHEMA), resumo


def _linha_nota(base: dict[str, Any], coluna1: str, valor: Decimal) -> dict[str, Any]:
    return {
        **base,
        "coluna1": coluna1,
        "coluna2": None,
        "situacao": None,
        "valor_declarado": valor,
        "valor_esperado": valor,
        **dict.fromkeys(_CAMPOS_REGRA),
        **dict.fromkeys(_CAMPOS_CALCULO),
    }
