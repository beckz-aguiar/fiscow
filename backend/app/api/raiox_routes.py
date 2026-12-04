"""Rotas do Raio-X do imposto (Spec 0017): análise do lote, respostas por empresa, fluxo
automático, visão Dinheiro (Sankey), itens de uma faixa e a regra na versão do cálculo."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.api.routes import _get_run_db_path
from app.config import resolve_data_directory
from app.domain.models import GraphDefinition, RunFlowResponse
from app.domain.orientacoes import ORIENTACOES, Orientacao
from app.engine.dag import GraphValidationError
from app.engine.executor import execute_graph
from app.engine.raiox import conciliacao as conc
from app.engine.raiox.fluxo import (
    AnaliseLote,
    Regime,
    RespostasEmpresa,
    analisar_lote,
    ler_respostas,
    montar_fluxo_raiox,
    salvar_respostas,
)
from app.engine.raiox.layout import Agrupamento, Cenario, SankeyLayout, calcular_layout
from app.engine.raiox.lote import conteudo_do_lote, raiz
from app.engine.raiox.servico import (
    ExplicacaoDiferenca,
    ItensDinheiro,
    RegraNaExecucao,
    SemNotasError,
    aplicar_filtros,
    fatias_da_execucao,
    itens_do_no,
    parse_filtros,
    porque_do_no,
    regra_da_execucao,
)

router = APIRouter(prefix="/api", tags=["raio-x"])

SituacaoConciliacao = Literal[
    "confere", "valores_diferentes", "situacao_diferente", "so_no_xml", "so_no_sped"
]


class CampoComparado(BaseModel):
    campo: str
    xml: Decimal | None
    sped: Decimal | None
    igual: bool


class NotaConciliada(BaseModel):
    tipo: Literal["efd_icms_ipi", "efd_contribuicoes"]
    chave_nfe: str
    numero_nf: int | None
    data_emissao: str
    operacao: str
    participante: str
    situacao: SituacaoConciliacao
    situacao_xml: str | None
    situacao_sped: str | None
    arquivo_sped: str | None
    campos_diferentes: list[str]
    comparacao: list[CampoComparado]
    itens_diferentes: int
    v_nf_xml: Decimal | None
    v_doc_sped: Decimal | None


class ItemConciliado(BaseModel):
    n_item: int
    descricao: str
    situacao: Literal["confere", "valores_diferentes", "so_no_xml", "so_no_sped"]
    campos_diferentes: list[str]
    comparacao: list[CampoComparado]


class ArquivoConciliado(BaseModel):
    arquivo: str
    tipo: str
    cnpj: str
    competencia: str
    retificadora: bool
    vigente: bool
    sha256: str


class Conciliacao(BaseModel):
    """XML × SPED da execução (Spec 0019, H3), por escrituração."""

    empresa: str
    arquivos: list[ArquivoConciliado]
    periodos: dict[str, dict[str, str]]
    contagens: dict[str, dict[str, int]]
    fora_do_periodo: dict[str, int]
    documentos_sem_chave: dict[str, int]
    notas: list[NotaConciliada]


def _comparacao(js: str | None) -> list[CampoComparado]:
    dados = json.loads(js or "{}")
    saida = []
    for campo, v in dados.items():
        x = Decimal(v["xml"]) if v.get("xml") is not None else None
        s = Decimal(v["sped"]) if v.get("sped") is not None else None
        igual = abs((x or Decimal(0)) - (s or Decimal(0))) <= conc.TOLERANCIA
        saida.append(CampoComparado(campo=campo, xml=x, sped=s, igual=igual))
    return saida


def _lista(txt: str | None) -> list[str]:
    return [c for c in (txt or "").split(", ") if c]


class LoteRequest(BaseModel):
    source_dir: str


class RaioXRequest(BaseModel):
    source_dir: str
    cnpj: str
    regime: Regime
    razao_social: str = ""


class RaioXResponse(BaseModel):
    graph: GraphDefinition
    run: RunFlowResponse


def _pasta(source_dir: str) -> Path:
    try:
        return resolve_data_directory(source_dir)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/raiox/analisar", response_model=AnaliseLote)
def analisar(payload: LoteRequest) -> AnaliseLote:
    """O que as notas já dizem e o que ainda precisa ser perguntado (no máximo duas perguntas)."""
    return analisar_lote(_pasta(payload.source_dir))


@router.get("/raiox/orientacoes", response_model=list[Orientacao])
def orientacoes() -> list[Orientacao]:
    """Orientações didáticas por tipo de diferença (as mesmas do Dossiê)."""
    return list(ORIENTACOES)


@router.get("/empresas/{cnpj}/respostas", response_model=RespostasEmpresa | None)
def obter_respostas(cnpj: str) -> RespostasEmpresa | None:
    try:
        return ler_respostas(cnpj)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.put("/empresas/{cnpj}/respostas", response_model=RespostasEmpresa)
def gravar_respostas(cnpj: str, payload: RespostasEmpresa) -> RespostasEmpresa:
    if payload.cnpj != RespostasEmpresa(cnpj=cnpj, regime=payload.regime).cnpj:
        raise HTTPException(status_code=400, detail="O CNPJ do endereço e o das respostas diferem.")
    return salvar_respostas(payload)


@router.post("/raiox", response_model=RaioXResponse)
def executar_raiox(payload: RaioXRequest) -> RaioXResponse:
    """Grava as respostas, monta o fluxo automático e executa (subiu, viu)."""
    pasta = _pasta(payload.source_dir)
    try:
        resp = salvar_respostas(
            RespostasEmpresa(
                cnpj=payload.cnpj, razao_social=payload.razao_social, regime=payload.regime
            )
        )
        graph = montar_fluxo_raiox(str(pasta), resp.cnpj, resp.regime)
        run = execute_graph(graph)
        # XML e SPED da empresa no mesmo lote: concilia e guarda na execução (Spec 0019, H3)
        conteudo = conteudo_do_lote(pasta)
        if conteudo.xmls and any(raiz(s.cnpj) == raiz(resp.cnpj) for s in conteudo.speds):
            conc.guardar(_get_run_db_path(run.run_id), conc.conciliar(pasta, resp.cnpj))
    except (GraphValidationError, ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return RaioXResponse(graph=graph, run=run)


@router.get("/runs/{run_id}/conciliacao", response_model=Conciliacao)
def conciliacao(run_id: str) -> Conciliacao:
    """Conciliação XML × SPED desta execução (404 quando a análise não tinha os dois)."""
    res = conc.ler(_get_run_db_path(run_id))
    if res is None:
        raise HTTPException(status_code=404, detail="Esta análise não tem conciliação XML × SPED.")
    m = res.meta
    contagens = {
        tipo: {str(c["situacao"]): int(c["count"]) for c in lista}
        for tipo, lista in m.get("contagens", {}).items()
    }
    notas = [
        NotaConciliada(
            **{
                k: r[k]
                for k in (
                    "tipo",
                    "chave_nfe",
                    "numero_nf",
                    "data_emissao",
                    "operacao",
                    "situacao",
                    "situacao_xml",
                    "situacao_sped",
                    "arquivo_sped",
                    "itens_diferentes",
                    "v_nf_xml",
                    "v_doc_sped",
                )
            },
            participante=r["participante"] or "",
            campos_diferentes=_lista(r["campos_diferentes"]),
            comparacao=_comparacao(r["comparacao_json"]),
        )  # fmt: skip
        for r in res.notas.iter_rows(named=True)
    ]
    return Conciliacao(
        empresa=str(m.get("empresa", "")),
        arquivos=[ArquivoConciliado.model_validate(a) for a in m.get("arquivos", [])],
        periodos=m.get("periodos", {}),
        contagens=contagens,
        fora_do_periodo=m.get("fora_do_periodo", {}),
        documentos_sem_chave=m.get("documentos_sem_chave", {}),
        notas=notas,
    )


@router.get("/runs/{run_id}/conciliacao/itens", response_model=list[ItemConciliado])
def conciliacao_itens(
    run_id: str,
    chave: Annotated[str, Query(min_length=44, max_length=44)],
    tipo: Literal["efd_icms_ipi", "efd_contribuicoes"] = "efd_icms_ipi",
) -> list[ItemConciliado]:
    """Itens de uma nota, comparados com o C170 (vazio quando o SPED não detalha os itens)."""
    res = conc.ler(_get_run_db_path(run_id))
    if res is None:
        raise HTTPException(status_code=404, detail="Esta análise não tem conciliação XML × SPED.")
    sel = res.itens.filter((res.itens["chave_nfe"] == chave) & (res.itens["tipo"] == tipo))
    return [
        ItemConciliado(
            n_item=int(r["n_item"]),
            descricao=r["descricao"] or "",
            situacao=r["situacao"],
            campos_diferentes=_lista(r["campos_diferentes"]),
            comparacao=_comparacao(r["comparacao_json"]),
        )
        for r in sel.iter_rows(named=True)
    ]


@router.get("/runs/{run_id}/dinheiro", response_model=SankeyLayout)
def dinheiro(
    run_id: str,
    agrupamento: Agrupamento = "operacao",
    cenario: Cenario = "declarado",
    filtros: Annotated[str | None, Query(max_length=600)] = None,
) -> SankeyLayout:
    """Sankey do caminho do dinheiro desta execução, no escopo dos filtros (trilha)."""
    db = _get_run_db_path(run_id)
    try:
        df, resumo = fatias_da_execucao(db)
        return calcular_layout(
            aplicar_filtros(df, parse_filtros(filtros)),
            agrupamento,
            cenario,
            fonte_sped=resumo.get("fonte_sped"),
        )
    except SemNotasError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/runs/{run_id}/dinheiro/porque", response_model=list[ExplicacaoDiferenca])
def dinheiro_porque(
    run_id: str,
    no: Annotated[str, Query(min_length=2, max_length=200)],
    filtros: Annotated[str | None, Query(max_length=600)] = None,
) -> list[ExplicacaoDiferenca]:
    """Por que os itens de um nó ficaram a mais ou a menos: a conta de cada regra, em frases."""
    db = _get_run_db_path(run_id)
    try:
        df, _ = fatias_da_execucao(db)
        return porque_do_no(aplicar_filtros(df, parse_filtros(filtros)), no)
    except SemNotasError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/runs/{run_id}/dinheiro/itens", response_model=ItensDinheiro)
def dinheiro_itens(
    run_id: str,
    no: Annotated[str, Query(min_length=2, max_length=200)],
    filtros: Annotated[str | None, Query(max_length=600)] = None,
    limite: Annotated[int, Query(ge=1, le=500)] = 500,
) -> ItensDinheiro:
    """Itens que passam por uma faixa (nó) do Sankey: a tabela abaixo do gráfico."""
    db = _get_run_db_path(run_id)
    try:
        df, _ = fatias_da_execucao(db)
        return itens_do_no(aplicar_filtros(df, parse_filtros(filtros)), no, limite)
    except SemNotasError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/runs/{run_id}/regras/{pack_id}/{rule_id}", response_model=RegraNaExecucao)
def regra_na_execucao(run_id: str, pack_id: str, rule_id: str) -> RegraNaExecucao:
    """A regra exatamente como foi usada nesta análise (e se ela mudou depois)."""
    try:
        return regra_da_execucao(_get_run_db_path(run_id), pack_id, rule_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc.args[0])) from exc
