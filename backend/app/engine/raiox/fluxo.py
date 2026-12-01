"""Subiu, viu (Spec 0017, H1 e H2): dedução a partir do lote, respostas por empresa e o fluxo
automático do Raio-X.

* **Dedução:** o que dá para saber das próprias notas (empresa mais provável, regime do emitente
  pelo CRT, alíquotas de PIS/COFINS usadas, UFs). Só vira pergunta o que as notas não dizem.
* **Respostas por empresa:** guardadas localmente, por CNPJ, na pasta de dados do Fiscow (escrita
  atômica, formato validado). Perguntadas uma única vez.
* **Fluxo automático:** determinístico, montado a partir das respostas; aparece na visão Processo
  como qualquer outro fluxo.
"""

from __future__ import annotations

import re
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import polars as pl
from pydantic import BaseModel, Field, field_validator

from app.config import USER_DATA_ROOT
from app.domain.migrations import GRAPH_SCHEMA_VERSION
from app.domain.models import (
    EdgeDefinition,
    GraphDefinition,
    LegalCitation,
    NodeDefinition,
    NodePosition,
    RaioXContexto,
)
from app.engine.raiox.lote import (
    REGIME_0110,
    ConteudoLote,
    SpedNoLote,
    conteudo_do_lote,
    escrituracao_do_grafico,
    raiz,
)
from app.parsers.nfe_xml import parse_nfe_directory

Regime = Literal["nao_cumulativo", "cumulativo", "simples", "nao_sei"]
_CNPJ_RE = re.compile(r"^[0-9A-Z]{14}$")
_SIMPLES_CRT = {"1", "2", "4"}


def _cnpj_valido(cnpj: str) -> str:
    limpo = "".join(ch for ch in cnpj.upper() if ch.isascii() and ch.isalnum())
    if not _CNPJ_RE.match(limpo):
        raise ValueError("CNPJ inválido: informe os 14 caracteres (números ou letras).")
    return limpo


# --------------------------------------------------------------------------- respostas


class RespostasEmpresa(BaseModel):
    cnpj: str
    razao_social: str = ""
    regime: Regime
    atualizado_em: str = ""

    @field_validator("cnpj")
    @classmethod
    def _cnpj(cls, v: str) -> str:
        return _cnpj_valido(v)


def _pasta_respostas(base: Path | None = None) -> Path:
    pasta = (base or USER_DATA_ROOT) / "empresas"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def ler_respostas(cnpj: str, base: Path | None = None) -> RespostasEmpresa | None:
    arquivo = _pasta_respostas(base) / f"{_cnpj_valido(cnpj)}.json"
    if not arquivo.is_file():
        return None
    try:
        return RespostasEmpresa.model_validate_json(arquivo.read_text(encoding="utf-8"))
    except ValueError:
        return None  # arquivo corrompido nunca derruba a análise: pergunta de novo


def salvar_respostas(resp: RespostasEmpresa, base: Path | None = None) -> RespostasEmpresa:
    gravada = resp.model_copy(
        update={"atualizado_em": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")}
    )
    destino = _pasta_respostas(base) / f"{gravada.cnpj}.json"
    tmp = destino.with_suffix(".tmp")
    tmp.write_text(gravada.model_dump_json(indent=2), encoding="utf-8")
    tmp.replace(destino)
    return gravada


# --------------------------------------------------------------------------- dedução


class EmpresaCandidata(BaseModel):
    cnpj: str
    razao_social: str
    notas: int
    como_emitente: int
    como_destinatario: int


class AnaliseLote(BaseModel):
    notas: int
    itens: int
    empresas: list[EmpresaCandidata]
    empresa_sugerida: str | None
    motivo_empresa: str
    crt: str | None
    regime_sugerido: Regime | None
    motivo_regime: str
    #: Perguntas que precisam ser feitas: "empresa" e/ou "regime" (no máximo duas)
    perguntas: list[Literal["empresa", "regime"]] = Field(default_factory=list)
    respostas_salvas: RespostasEmpresa | None = None
    #: O que chegou no lote (Spec 0019): XML, SPED reconhecidos e TXT ignorados
    conteudo: ConteudoLote = Field(
        default_factory=lambda: ConteudoLote(xmls=0, speds=[], ignorados=[])
    )
    #: De onde sai o gráfico: das notas (XML) ou dos itens do SPED (C170)
    fonte: Literal["xml", "sped"] = "xml"
    #: Há XML e SPED da empresa: a execução também concilia os dois
    conciliacao: bool = False


def _contar(paths: list[Path], prefixos: tuple[bytes, ...]) -> dict[bytes, int]:
    """Conta linhas por registro (leitura em bytes, sem montar o arquivo)."""
    total = dict.fromkeys(prefixos, 0)
    for p in paths:
        with p.open("rb") as fh:
            for linha in fh:
                for pref in prefixos:
                    if linha.startswith(pref):
                        total[pref] += 1
    return total


def _regime_do_0110(speds: list[SpedNoLote], cnpj: str | None) -> tuple[Regime | None, str]:
    cods = {
        s.cod_inc_trib
        for s in speds
        if s.tipo == "efd_contribuicoes" and raiz(s.cnpj) == raiz(cnpj)
    }
    cods.discard(None)
    if len(cods) == 1:
        cod = next(iter(cods))
        if cod in REGIME_0110:
            regime: Regime = REGIME_0110[cod]  # type: ignore[assignment]
            nome = (
                "não cumulativo (Lucro Real)"
                if regime == "nao_cumulativo"
                else "cumulativo (Lucro Presumido)"
            )
            return regime, f"A EFD-Contribuições informa o regime {nome} (registro 0110)."
        if cod == "3":
            return (
                None,
                "A EFD-Contribuições informa os dois regimes (0110): escolha o predominante.",
            )
    return None, ""


def analisar_lote(source_dir: Path, base_respostas: Path | None = None) -> AnaliseLote:
    conteudo = conteudo_do_lote(source_dir)
    if not conteudo.xmls and conteudo.speds:
        return _analisar_so_sped(conteudo, source_dir, base_respostas)
    analise = _analisar_xml(source_dir, base_respostas)
    analise.conteudo = conteudo
    if conteudo.speds:
        _completar_com_sped(analise, conteudo, base_respostas)
    return analise


def _empresas_do_sped(speds: list[SpedNoLote]) -> list[EmpresaCandidata]:
    por_raiz: dict[str, list[SpedNoLote]] = {}
    for s in speds:
        por_raiz.setdefault(raiz(s.cnpj), []).append(s)
    saida = []
    for lista in por_raiz.values():
        # A matriz (ou o primeiro estabelecimento) representa a empresa
        rep = sorted(lista, key=lambda s: (s.cnpj[8:12] != "0001", s.cnpj))[0]
        saida.append(EmpresaCandidata(cnpj=rep.cnpj, razao_social=rep.nome, notas=len(lista),
                                      como_emitente=0, como_destinatario=0))  # fmt: skip
    return sorted(saida, key=lambda e: (-e.notas, e.cnpj))


def _completar_com_sped(analise: AnaliseLote, conteudo: ConteudoLote, base: Path | None) -> None:
    """XML + SPED: a empresa é a dos arquivos SPED; o 0110 sugere o regime."""
    empresas = _empresas_do_sped(conteudo.speds)
    if len(empresas) == 1:
        e = empresas[0]
        cand = next((c for c in analise.empresas if raiz(c.cnpj) == raiz(e.cnpj)), None)
        analise.empresa_sugerida = cand.cnpj if cand else e.cnpj
        if cand is None:
            analise.empresas.insert(0, e)
        analise.motivo_empresa = "É a empresa dos arquivos SPED enviados."
        analise.perguntas = [p for p in analise.perguntas if p != "empresa"]
        analise.conciliacao = True
        analise.respostas_salvas = ler_respostas(analise.empresa_sugerida, base)
        if analise.respostas_salvas:
            analise.perguntas = [p for p in analise.perguntas if p != "regime"]
        elif "regime" not in analise.perguntas and analise.regime_sugerido != "simples":
            analise.perguntas.append("regime")
    regime, motivo = _regime_do_0110(conteudo.speds, analise.empresa_sugerida)
    if regime or motivo:
        analise.regime_sugerido = regime
        analise.motivo_regime = motivo


def _analisar_so_sped(conteudo: ConteudoLote, pasta: Path, base: Path | None) -> AnaliseLote:
    empresas = _empresas_do_sped(conteudo.speds)
    sugerida = empresas[0].cnpj if empresas else None
    perguntas: list[Literal["empresa", "regime"]] = ["empresa"] if len(empresas) > 1 else []
    usados = escrituracao_do_grafico(conteudo.speds, sugerida or "")
    contagem = _contar([pasta / s.arquivo for s in usados], (b"|C100|", b"|C170|"))
    regime, motivo = _regime_do_0110(conteudo.speds, sugerida)
    salvas = ler_respostas(sugerida, base) if sugerida else None
    if not salvas:
        perguntas.append("regime")
    return AnaliseLote(
        notas=contagem[b"|C100|"],
        itens=contagem[b"|C170|"],
        empresas=empresas,
        empresa_sugerida=sugerida,
        motivo_empresa="É a empresa do registro 0000 dos arquivos SPED." if sugerida else "",
        crt=None,
        regime_sugerido=regime,
        motivo_regime=motivo or "O SPED enviado não informa o regime de PIS e COFINS.",
        perguntas=perguntas,
        respostas_salvas=salvas,
        conteudo=conteudo,
        fonte="sped",
    )


def _analisar_xml(source_dir: Path, base_respostas: Path | None = None) -> AnaliseLote:
    df = parse_nfe_directory(source_dir).approved_df
    df = df.filter(~pl.col("status_nfe").is_in(["CANCELADA", "DENEGADA"]))
    notas = df.select(
        "chave_nfe", "cnpj_emit", "razao_emit", "cnpj_dest", "razao_dest", "crt"
    ).unique("chave_nfe")
    total = notas.height
    emit: Counter[str] = Counter()
    dest: Counter[str] = Counter()
    nomes: dict[str, str] = {}
    for r in notas.iter_rows(named=True):
        if r["cnpj_emit"]:
            emit[r["cnpj_emit"]] += 1
            nomes.setdefault(r["cnpj_emit"], r["razao_emit"] or "")
        if r["cnpj_dest"]:
            dest[r["cnpj_dest"]] += 1
            nomes.setdefault(r["cnpj_dest"], r["razao_dest"] or "")
    candidatos = sorted(
        (
            EmpresaCandidata(
                cnpj=c,
                razao_social=nomes.get(c, ""),
                notas=emit[c] + dest[c],
                como_emitente=emit[c],
                como_destinatario=dest[c],
            )
            for c in set(emit) | set(dest)
        ),
        key=lambda e: (-e.notas, e.cnpj),
    )[:5]

    perguntas: list[Literal["empresa", "regime"]] = []
    sugerida = candidatos[0].cnpj if candidatos else None
    em_todas = [e for e in candidatos if e.notas == total]
    if len(em_todas) == 1:
        motivo_empresa = "Aparece em todas as notas do lote."
    else:
        motivo_empresa = (
            "É a empresa que aparece em mais notas do lote." if sugerida else "Sem CNPJ nas notas."
        )
        if len(candidatos) > 1:
            perguntas.append("empresa")

    salvas = ler_respostas(sugerida, base_respostas) if sugerida else None
    crt = None
    regime: Regime | None = None
    motivo_regime = ""
    if sugerida:
        crts = notas.filter(pl.col("cnpj_emit") == sugerida)["crt"].drop_nulls().to_list()
        crt = Counter(c for c in crts if c).most_common(1)[0][0] if any(crts) else None
    if crt in _SIMPLES_CRT:
        regime = "simples"
        motivo_regime = "As notas emitidas pela empresa indicam Simples Nacional ou MEI (CRT)."
    else:
        aliquotas = (
            df.filter((pl.col("cnpj_emit") == sugerida) & (pl.col("cst_pis") == "01"))["p_pis"]
            .drop_nulls()
            .to_list()
            if sugerida
            else []
        )
        if aliquotas:
            mais_comum = Counter(aliquotas).most_common(1)[0][0]
            if abs(mais_comum - 1.65) < 0.001:
                regime = "nao_cumulativo"
                motivo_regime = "As notas usam PIS de 1,65% (Lucro Real, não cumulativo)."
            elif abs(mais_comum - 0.65) < 0.001:
                regime = "cumulativo"
                motivo_regime = "As notas usam PIS de 0,65% (Lucro Presumido, cumulativo)."
        if not motivo_regime:
            motivo_regime = "As notas não mostram o regime de PIS e COFINS da empresa."
        if not salvas:
            perguntas.append("regime")

    return AnaliseLote(
        notas=total,
        itens=df.height,
        empresas=candidatos,
        empresa_sugerida=sugerida,
        motivo_empresa=motivo_empresa,
        crt=crt,
        regime_sugerido=regime,
        motivo_regime=motivo_regime,
        perguntas=perguntas,
        respostas_salvas=salvas,
    )


# --------------------------------------------------------------------------- fluxo


_PACOTES_PIS_COFINS: dict[str, tuple[str, str]] = {
    "nao_cumulativo": ("pis_nfe_nao_cumulativo", "cofins_nfe_nao_cumulativo"),
    "cumulativo": ("pis_nfe_cumulativo", "cofins_nfe_cumulativo"),
}


def _no(nid: str, tipo: str, rotulo: str, descricao: str, config: dict[str, object],
        x: float, y: float) -> NodeDefinition:  # fmt: skip
    return NodeDefinition.model_validate(
        {
            "id": nid,
            "type": tipo,
            "label": rotulo,
            "descricao_simples": descricao,
            "base_legal": LegalCitation(),
            "config": config,
            "position": NodePosition(x=x, y=y),
        }
    )


_PACOTES_PIS_COFINS_SPED: dict[str, tuple[str, str]] = {
    "nao_cumulativo": ("pis_nao_cumulativo", "cofins_nao_cumulativo"),
    "cumulativo": ("pis_cumulativo", "cofins_cumulativo"),
}


def montar_fluxo_raiox(source_dir: str, cnpj: str, regime: Regime) -> GraphDefinition:
    """Fluxo do Raio-X: pelas notas (XML) quando houver; senão, pelos itens do SPED (C170)."""
    pasta = Path(source_dir)
    conteudo = conteudo_do_lote(pasta) if pasta.is_dir() else None
    if conteudo and not conteudo.xmls and conteudo.speds:
        return _montar_fluxo_sped(pasta, conteudo, cnpj, regime)
    return _montar_fluxo_xml(source_dir, cnpj, regime)


def _rotulo_sped(s: SpedNoLote) -> str:
    tipo = "EFD ICMS/IPI" if s.tipo == "efd_icms_ipi" else "EFD-Contribuições"
    return f"{tipo} {s.competencia[5:7]}/{s.competencia[:4]} ({s.cnpj[8:12]}-{s.cnpj[12:]})"


def _montar_fluxo_sped(
    pasta: Path, conteudo: ConteudoLote, cnpj: str, regime: Regime
) -> GraphDefinition:
    """Só SPED (Spec 0019, H2): uma entrada por arquivo, Unir tabelas e as conferências do C170."""
    usados = escrituracao_do_grafico(conteudo.speds, cnpj)
    if not usados:
        raise ValueError("Nenhum arquivo SPED desta empresa no lote.")
    nos: list[NodeDefinition] = []
    arestas: list[EdgeDefinition] = []
    for i, s in enumerate(usados, start=1):
        nos.append(_no(f"sped_{i}", "ingest_sped", _rotulo_sped(s),
                       "Lê os itens das notas (registro C170) deste arquivo SPED.",
                       {"source_path": str(pasta / s.arquivo), "registro": "C170",
                        "sped_kind": s.tipo, "cnpj": s.cnpj,
                        "competencia": f"{s.competencia[5:7]}/{s.competencia[:4]}"},
                       0, 80 + 120 * (i - 1)))  # fmt: skip
    fonte = "sped_1"
    if len(usados) > 1:
        fonte = "itens"
        nos.append(_no("itens", "union", "Itens de todos os SPED",
                       "Junta os itens dos arquivos SPED pelo nome das colunas.",
                       {"coluna_origem": False}, 160, 80))  # fmt: skip
        arestas += [EdgeDefinition(id=f"e_sped_{i}", source=f"sped_{i}", target="itens")
                    for i in range(1, len(usados) + 1)]  # fmt: skip
    conferencias = [
        _no("icms", "legal_rule_apply", "ICMS do item",
            "Confere se o ICMS de cada item é a base vezes a alíquota informada.",
            {"rule_pack": "sped_c170_icms_consistencia"}, 360, 40),
    ]  # fmt: skip
    pacotes = _PACOTES_PIS_COFINS_SPED.get(regime)
    if pacotes:
        conferencias += [
            _no("pis", "legal_rule_apply", "PIS", "Confere o PIS de cada item.",
                {"rule_pack": pacotes[0]}, 360, 160),
            _no("cofins", "legal_rule_apply", "COFINS", "Confere a COFINS de cada item.",
                {"rule_pack": pacotes[1]}, 360, 280),
        ]  # fmt: skip
    nos += conferencias
    arestas += [EdgeDefinition(id=f"e_{n.id}", source=fonte, target=n.id) for n in conferencias]
    return GraphDefinition(
        graph_id=f"raiox_{cnpj.lower()}",
        name="Raio-X do imposto (SPED)",
        description="Fluxo montado pelo Raio-X a partir dos arquivos SPED e das suas respostas.",
        nodes=nos,
        edges=arestas,
        schema_version=GRAPH_SCHEMA_VERSION,
        raiox=RaioXContexto(cnpj=cnpj, regime=regime),
    )


def _montar_fluxo_xml(source_dir: str, cnpj: str, regime: Regime) -> GraphDefinition:
    """Fluxo determinístico do Raio-X: entrada de notas → conferências em paralelo.

    A ordem das conferências de ICMS importa: a interestadual vem antes da interna; a primeira que
    conferir um item vale para ele no Sankey.
    """
    nos = [
        _no(
            "entrada",
            "ingest_nfe_xml",
            "Notas fiscais",
            "Lê as notas enviadas.",
            {"source_dir": source_dir},
            0,
            200,
        ),  # fmt: skip
        _no(
            "icms_interestadual",
            "legal_rule_apply",
            "ICMS interestadual",
            "Confere as alíquotas de ICMS das vendas para outros estados.",
            {"rule_pack": "icms_interestadual"},
            320,
            40,
        ),  # fmt: skip
        _no(
            "icms_interno",
            "legal_rule_apply",
            "ICMS interno",
            "Confere a alíquota geral de ICMS das vendas dentro do mesmo estado (27 UFs).",
            {"rule_pack": "icms_interno_uf"},
            320,
            160,
        ),  # fmt: skip
        # 0.3.1: consistência do cálculo dos tributos "por fora" e do FCP
        _no(
            "ipi",
            "legal_rule_apply",
            "IPI",
            "Confere se o IPI de cada item é a base vezes a alíquota informada.",
            {"rule_pack": "ipi_consistencia_nfe"},
            620,
            40,
        ),  # fmt: skip
        _no(
            "icms_st",
            "legal_rule_apply",
            "ICMS-ST",
            "Confere se o ICMS retido por substituição é a base ST vezes a alíquota, menos "
            "o ICMS próprio.",
            {"rule_pack": "icms_st_consistencia_nfe"},
            620,
            160,
        ),  # fmt: skip
        _no(
            "fcp",
            "legal_rule_apply",
            "FCP",
            "Confere se o adicional de fundo de pobreza é a base vezes o percentual informado.",
            {"rule_pack": "fcp_consistencia_nfe"},
            620,
            280,
        ),  # fmt: skip
    ]
    pacotes = _PACOTES_PIS_COFINS.get(regime)
    if pacotes:
        nos += [
            _no(
                "pis",
                "legal_rule_apply",
                "PIS",
                "Confere o PIS destacado em cada item.",
                {"rule_pack": pacotes[0]},
                320,
                280,
            ),  # fmt: skip
            _no(
                "cofins",
                "legal_rule_apply",
                "COFINS",
                "Confere a COFINS destacada em cada item.",
                {"rule_pack": pacotes[1]},
                320,
                400,
            ),  # fmt: skip
        ]
    arestas = [EdgeDefinition(id=f"e_{n.id}", source="entrada", target=n.id) for n in nos[1:]]
    return GraphDefinition(
        graph_id=f"raiox_{cnpj.lower()}",
        name="Raio-X do imposto",
        description="Fluxo montado pelo Raio-X a partir das notas enviadas e das suas respostas.",
        nodes=nos,
        edges=arestas,
        schema_version=GRAPH_SCHEMA_VERSION,
        raiox=RaioXContexto(cnpj=cnpj, regime=regime),
    )
