"""Contratos dos Cadastros SPED consolidados (0.3.1, Spec 0018)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from app.domain.models import LakeTableInfo, SavedQuery

EntidadeCadastro = Literal["estabelecimentos", "participantes", "produtos"]


class CadastroArquivo(BaseModel):
    """Um arquivo SPED na base. ``vigente`` é falso quando uma retificadora o substituiu."""

    sha: str
    nome: str
    tipo: str
    cnpj: str
    nome_empresa: str
    uf: str
    competencia: str
    dt_ini: str
    dt_fin: str
    retificadora: bool
    importado_em: str
    vigente: bool


class CoberturaCompetencia(BaseModel):
    """Um estabelecimento numa competência, com as escriturações que a base tem dele."""

    cnpj: str
    nome: str
    competencia: str
    tipos: list[str]


class CadastrosResumo(BaseModel):
    arquivos: list[CadastroArquivo]
    cobertura: list[CoberturaCompetencia]
    competencias: list[str]
    contagens: dict[str, int]
    mudancas: int
    mudancas_fiscais: int
    divergencias: int
    rotulos: dict[str, str]
    tipos_item: dict[str, str]
    campos_fiscais: list[str]


class AdicionarCadastrosRequest(BaseModel):
    """Arquivos a juntar na base: caminhos locais (ou enviados), uma pasta, ou o exemplo."""

    fontes: list[str] = Field(default_factory=list, max_length=2000)
    pasta: str | None = Field(default=None, max_length=1024)
    exemplo: bool = False


class ErroArquivo(BaseModel):
    arquivo: str
    motivo: str


class AdicionarCadastrosResposta(BaseModel):
    adicionados: list[str]
    repetidos: list[str]
    erros: list[ErroArquivo]
    resumo: CadastrosResumo


class CadastroMudanca(BaseModel):
    """Um campo que mudou entre competências ou que diverge entre as escriturações."""

    entidade: EntidadeCadastro
    chave: str
    cnpj_estab: str | None
    rotulo: str | None
    campo: str
    tipo: str
    competencia_anterior: str | None
    valor_anterior: str | None
    competencia: str
    valor_novo: str | None
    fiscal: bool
    natureza: Literal["mudanca", "divergencia"]


class CadastrosPagina(BaseModel):
    """Versão mais recente de cada cadastro (campos do registro, em minúsculas) + resumo."""

    total: int
    itens: list[dict[str, Any]]


class CadastroHistorico(BaseModel):
    versoes: list[dict[str, Any]]
    mudancas: list[CadastroMudanca]
    alteracoes_0205: list[dict[str, Any]]


class EnviarLakeRequest(BaseModel):
    """Pasta do Data Lake (a mesma escolhida na tela do Data Lake; vazio = a pasta padrão)."""

    lake_dir: str | None = Field(default=None, max_length=1024)


class EnviarLakeResposta(BaseModel):
    lake_dir: str
    tabelas: list[LakeTableInfo]
    consultas: list[SavedQuery]


class MudancasPagina(BaseModel):
    total: int
    itens: list[CadastroMudanca]
