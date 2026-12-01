"""Rotas do Raio-X do imposto (Spec 0017): análise do lote, respostas por empresa, fluxo
automático, visão Dinheiro (Sankey), itens de uma faixa e a regra na versão do cálculo."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.api.routes import _get_run_db_path
from app.config import resolve_data_directory
from app.domain.models import GraphDefinition, RunFlowResponse
from app.domain.orientacoes import ORIENTACOES, Orientacao
from app.engine.dag import GraphValidationError
from app.engine.executor import execute_graph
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
from app.engine.raiox.servico import (
    ItensDinheiro,
    RegraNaExecucao,
    SemNotasError,
    aplicar_filtros,
    fatias_da_execucao,
    itens_do_no,
    parse_filtros,
    regra_da_execucao,
)

router = APIRouter(prefix="/api", tags=["raio-x"])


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
    except (GraphValidationError, ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return RaioXResponse(graph=graph, run=run)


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
