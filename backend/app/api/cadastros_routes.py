"""Rotas dos Cadastros SPED consolidados (0.3.1, Spec 0018). Os arquivos SPED só são lidos."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Response

from app.config import CADASTROS_EXEMPLO_DIR, UPLOADS_DIR, resolve_sped_source
from app.domain.cadastros import (
    AdicionarCadastrosRequest,
    AdicionarCadastrosResposta,
    CadastroHistorico,
    CadastrosPagina,
    CadastrosResumo,
    Consolidacao,
    ConsolidadoPagina,
    ConsolidarRequest,
    EntidadeCadastro,
    EnviarLakeRequest,
    EnviarLakeResposta,
    ErroArquivo,
    MudancasPagina,
)
from app.engine.cadastros import (
    CAMPOS_FISCAIS,
    ROTULOS,
    TIPO_ITEM,
    BaseCadastros,
    arquivos_da_pasta,
)
from app.engine.cadastros_lake import exportar_para_lake

router = APIRouter(prefix="/api/cadastros", tags=["cadastros"])


def _base() -> BaseCadastros:
    return BaseCadastros()


def _resumo(base: BaseCadastros) -> CadastrosResumo:
    return CadastrosResumo(
        **base.resumo(),
        rotulos=ROTULOS,
        tipos_item=TIPO_ITEM,
        campos_fiscais=sorted(CAMPOS_FISCAIS),
    )


@router.get("", response_model=CadastrosResumo)
def get_resumo() -> CadastrosResumo:
    """Arquivos na base, competências por estabelecimento e quantos cadastros e mudanças há."""
    return _resumo(_base())


@router.post("/arquivos", response_model=AdicionarCadastrosResposta)
def adicionar_arquivos(payload: AdicionarCadastrosRequest) -> AdicionarCadastrosResposta:
    """Junta arquivos SPED na base (bloco 0 e as linhas, para consolidar registros depois).
    Arquivo repetido não entra de novo. Com registros já escolhidos, a tabela consolidada é
    refeita com os arquivos novos."""
    caminhos: list[Path] = []
    erros: list[ErroArquivo] = []
    enviados: list[Path] = []
    try:
        if payload.exemplo:
            caminhos += arquivos_da_pasta(CADASTROS_EXEMPLO_DIR)
        if payload.pasta:
            caminhos += arquivos_da_pasta(Path(payload.pasta).expanduser().resolve())
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    for fonte in payload.fontes:
        try:
            caminho = resolve_sped_source(fonte)
        except (FileNotFoundError, ValueError) as exc:
            erros.append(ErroArquivo(arquivo=Path(fonte).name, motivo=str(exc)))
            continue
        caminhos.append(caminho)
        if fonte.replace("\\", "/").startswith("uploads/"):
            enviados.append(caminho)
    base = _base()
    try:
        res = base.adicionar(caminhos)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        # Cópias enviadas pela interface: o que foi pedido já está na base, o resto não fica
        for caminho in enviados:
            lote = caminho.parent
            if lote.resolve().parent == UPLOADS_DIR.resolve():
                shutil.rmtree(lote, ignore_errors=True)
    erros += [ErroArquivo(arquivo=a, motivo=m) for a, m in res.erros]
    return AdicionarCadastrosResposta(
        adicionados=res.adicionados,
        repetidos=res.repetidos,
        atualizados=res.atualizados,
        erros=erros,
        resumo=_resumo(base),
    )


@router.delete("/arquivos/{sha}", response_model=CadastrosResumo)
def remover_arquivo(sha: str) -> CadastrosResumo:
    """Tira um arquivo da base (o arquivo original não é tocado)."""
    base = _base()
    if not base.remover(sha):
        raise HTTPException(status_code=404, detail="Arquivo não está na base.")
    return _resumo(base)


@router.delete("", response_model=CadastrosResumo)
def limpar_base() -> CadastrosResumo:
    """Esvazia a base consolidada (os arquivos originais não são tocados)."""
    base = _base()
    base.limpar()
    return _resumo(base)


@router.post("/lake", response_model=EnviarLakeResposta)
def enviar_para_lake(payload: EnviarLakeRequest) -> EnviarLakeResposta:
    """Publica a base no Data Lake (tabelas Parquet com rota + consultas prontas). CPF mascarado."""
    try:
        res = exportar_para_lake(_base(), payload.lake_dir)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return EnviarLakeResposta(lake_dir=res.lake_dir, tabelas=res.tabelas, consultas=res.consultas)


@router.get("/mudancas", response_model=MudancasPagina)
def get_mudancas(
    entidade: EntidadeCadastro | None = None,
    cnpj_estab: str = Query(default="", max_length=20),
    natureza: str = Query(default="", pattern="^(|mudanca|divergencia)$"),
    so_fiscais: bool = False,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=200, ge=1, le=2000),
    revelar: bool = False,
) -> MudancasPagina:
    """O que mudou entre competências e o que diverge entre EFD ICMS/IPI e EFD-Contribuições."""
    return MudancasPagina.model_validate(
        _base().mudancas(entidade or "", cnpj_estab, natureza, so_fiscais, offset, limit, revelar)
    )


@router.post("/consolidar", response_model=Consolidacao | None)
def consolidar_registros(payload: ConsolidarRequest) -> Consolidacao | None:
    """Junta os registros escolhidos numa tabela única (agrupada, sem duplicar valores).
    Lista vazia desfaz a consolidação."""
    try:
        info = _base().consolidar(payload.registros)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return Consolidacao.model_validate(info) if info else None


@router.get("/consolidado", response_model=ConsolidadoPagina)
def listar_consolidado(
    busca: str = Query(default="", max_length=120),
    base: str = Query(default="", pattern="^(|[0-9A-Z]{4})$"),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    revelar: bool = False,
) -> ConsolidadoPagina:
    """Uma página da tabela consolidada (busca em todas as colunas; filtro por Base)."""
    try:
        return ConsolidadoPagina.model_validate(
            _base().listar_consolidado(busca, base, offset, limit, revelar)
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc.args[0])) from exc


@router.get("/consolidado/csv")
def exportar_consolidado(revelar: bool = False) -> Response:
    """A tabela consolidada inteira em CSV (;), com vírgula decimal."""
    texto = _base().exportar_consolidado_csv(revelar)
    if not texto:
        raise HTTPException(status_code=404, detail="Nenhum registro consolidado.")
    return Response(
        content="﻿" + texto,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="sped_consolidado.csv"'},
    )


def _filtros(busca: str, cnpj_estab: str, tipo_item: str, so_mudancas: bool) -> dict[str, Any]:
    return {
        "busca": busca,
        "cnpj_estab": cnpj_estab,
        "tipo_item": tipo_item,
        "so_mudancas": so_mudancas,
    }


@router.get("/{entidade}", response_model=CadastrosPagina)
def listar_cadastros(
    entidade: EntidadeCadastro,
    busca: str = Query(default="", max_length=120),
    cnpj_estab: str = Query(default="", max_length=20),
    tipo_item: str = Query(default="", max_length=2),
    so_mudancas: bool = False,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    revelar: bool = False,
) -> CadastrosPagina:
    """Versão mais recente de cada cadastro, com primeira e última competência e mudanças."""
    return CadastrosPagina.model_validate(
        _base().listar(
            entidade,
            offset=offset,
            limit=limit,
            revelar=revelar,
            **_filtros(busca, cnpj_estab, tipo_item, so_mudancas),
        )
    )


@router.get("/{entidade}/historico", response_model=CadastroHistorico)
def historico_cadastro(
    entidade: EntidadeCadastro,
    chave: str = Query(min_length=1, max_length=200),
    revelar: bool = False,
) -> CadastroHistorico:
    """Cada competência em que o cadastro aparece, o que mudou e as alterações do 0205."""
    try:
        return CadastroHistorico.model_validate(_base().historico(entidade, chave, revelar))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc.args[0])) from exc


@router.get("/{entidade}/csv")
def exportar_cadastros(
    entidade: EntidadeCadastro,
    busca: str = Query(default="", max_length=120),
    cnpj_estab: str = Query(default="", max_length=20),
    tipo_item: str = Query(default="", max_length=2),
    so_mudancas: bool = False,
    revelar: bool = False,
) -> Response:
    """Os cadastros consolidados (com os filtros da tela) em CSV separado por ponto e vírgula."""
    texto = _base().exportar_csv(
        entidade, revelar=revelar, **_filtros(busca, cnpj_estab, tipo_item, so_mudancas)
    )
    return Response(
        # BOM: o Excel abre os acentos corretamente
        content="﻿" + texto,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="cadastros_{entidade}.csv"'},
    )
