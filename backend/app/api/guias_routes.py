"""Rotas da aba "Guias SPED": consulta didática e edição de regras (Spec 0004)."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.domain.guias import (
    GuiaRegistro,
    GuiaRegistroResumo,
    GuiaRegra,
    GuiaResumo,
    RegrasEdicaoRequest,
    SpedKind,
)
from app.domain.models import LegalRulePack
from app.parsers.sped_layout import load_layout
from app.rules.guias import (
    SPED_KINDS,
    blocos_do_guia,
    effective_rules,
    guia_resumos,
    load_guia,
    registro_resumos,
    reset_overrides,
    save_overrides,
)
from app.rules.guias_update import check_updates, get_job, restore_bundled, start_update
from app.rules.loader import list_rule_packs, reset_user_pack, save_user_pack

router = APIRouter(prefix="/api/guias", tags=["guias"])


def _guarded(sped: str) -> str:
    if sped not in SPED_KINDS:
        raise HTTPException(status_code=404, detail="SPED desconhecido.")
    return sped


@router.get("", response_model=list[GuiaResumo])
def list_guias() -> list[GuiaResumo]:
    """Cartões da visão geral: um por SPED, com blocos e totais."""
    blocos: dict[str, list[dict[str, str]]] = {}
    for kind in SPED_KINDS:
        try:
            layout = load_layout(kind)
        except (FileNotFoundError, ValueError):
            blocos[kind] = blocos_do_guia(kind)
            continue
        descr = {c: b.descricao for c, b in layout.blocos.items()}
        itens = blocos_do_guia(kind, {c: b.nome for c, b in layout.blocos.items()})
        blocos[kind] = [{**b, "descricao": descr.get(b["bloco"], "")} for b in itens]
    return guia_resumos(blocos)


class AtualizarRequest(BaseModel):
    speds: list[str] = Field(min_length=1, max_length=6)


class GuiaAtualizacao(BaseModel):
    """Versão em uso × versão disponível no Portal SPED de um guia."""

    sped: SpedKind
    nome: str
    documento: str
    versao_atual: str
    origem: Literal["embutido", "atualizado"]
    versao_disponivel: str | None
    atualizar: bool
    erro: str | None


class GuiaUpdateJob(BaseModel):
    """Andamento de uma atualização de guias (o frontend consulta até terminar)."""

    job_id: str
    speds: list[SpedKind]
    etapa: Literal[
        "na_fila", "verificando", "baixando", "lendo", "validando", "concluido", "parcial", "erro"
    ]
    progresso: float
    mensagem: str
    atual: SpedKind | None
    concluidos: list[SpedKind]
    erros: dict[str, str]
    terminado: bool


@router.get("/atualizacoes", response_model=list[GuiaAtualizacao])
def verificar_atualizacoes() -> list[dict[str, Any]]:
    """Consulta o Portal SPED (só quando o usuário pede) e compara com a versão em uso."""
    return check_updates()


@router.post("/atualizacoes", response_model=GuiaUpdateJob)
def iniciar_atualizacao(body: AtualizarRequest) -> dict[str, Any]:
    try:
        return start_update(body.speds).as_dict()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/atualizacoes/{job_id}", response_model=GuiaUpdateJob)
def progresso_atualizacao(job_id: str) -> dict[str, Any]:
    job = get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Atualização não encontrada.")
    return job.as_dict()


@router.delete("/{sped}/atualizacao")
def restaurar_guia_embutido(sped: str) -> dict[str, bool]:
    return {"restaurado": restore_bundled(_guarded(sped))}


@router.get("/{sped}/registros", response_model=list[GuiaRegistroResumo])
def list_registros(
    sped: str, q: str = Query(default="", max_length=80)
) -> list[GuiaRegistroResumo]:
    return registro_resumos(_guarded(sped), q)


@router.get("/{sped}/registros/{codigo}", response_model=GuiaRegistro)
def get_registro(sped: str, codigo: str) -> GuiaRegistro:
    """Registro completo: descrição oficial, campos e regras com o estado atual (editado ou não)."""
    guia = load_guia(_guarded(sped))
    registro = next((r for r in guia.registros if r.codigo == codigo.upper()), None)
    if registro is None:
        raise HTTPException(status_code=404, detail=f"Registro {codigo} não está no Guia.")
    efetivas = {r.id: r for r in effective_rules(sped)}
    regras = [efetivas.get(r.id, r) for r in registro.regras]
    extras = [
        r for r in efetivas.values() if r.origem == "fiscow" and r.registro == registro.codigo
    ]
    return registro.model_copy(update={"regras": extras + regras})


@router.get("/{sped}/regras", response_model=list[GuiaRegra])
def list_regras(
    sped: str,
    tipo: str | None = Query(default=None, max_length=40),
    registro: str | None = Query(default=None, max_length=4),
) -> list[GuiaRegra]:
    regras = effective_rules(_guarded(sped))
    if tipo:
        regras = [r for r in regras if r.tipo == tipo]
    if registro:
        regras = [r for r in regras if r.registro == registro.upper()]
    return regras


@router.put("/{sped}/regras", response_model=list[GuiaRegra])
def edit_regras(sped: str, payload: RegrasEdicaoRequest) -> list[GuiaRegra]:
    """Salva edições (ativa, severidade, tolerância). Valem na próxima abertura do arquivo."""
    try:
        return save_overrides(_guarded(sped), payload.edicoes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/{sped}/regras")
def restore_regras(sped: str) -> dict[str, bool]:
    reset_overrides(_guarded(sped))
    return {"restaurado": True}


# ── Pacotes de conferência (alíquotas) ─────────────────────────────────────

packs_router = APIRouter(prefix="/api/rules-packs", tags=["guias"])


@packs_router.put("/{pack_id}", response_model=LegalRulePack)
def save_pack(pack_id: str, pack: LegalRulePack) -> LegalRulePack:
    """Valida e salva a versão do usuário. O pacote original nunca é sobrescrito."""
    if pack.pack_id != pack_id:
        raise HTTPException(status_code=400, detail="O identificador do pacote não confere.")
    return save_user_pack(pack)


@packs_router.delete("/{pack_id}")
def restore_pack(pack_id: str) -> dict[str, bool]:
    """Descarta a edição do usuário e volta ao pacote original."""
    if not any(p.pack_id == pack_id for p in list_rule_packs()):
        raise HTTPException(status_code=404, detail="Pacote não encontrado.")
    return {"restaurado": reset_user_pack(pack_id)}
