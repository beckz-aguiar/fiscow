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


class RegistroDisponivel(BaseModel):
    """Um registro com conteúdo nos arquivos vigentes da base (dá para consolidar)."""

    registro: str
    nome: str
    bloco: str
    escrituracoes: list[str]
    arquivos: int
    linhas: int


class BaseConsolidada(BaseModel):
    """O que entrou de um registro na tabela consolidada."""

    registro: str
    nome: str
    #: Linhas do SPED que entraram (depois de tirar as repetidas)
    linhas_origem: int
    #: Linhas na tabela consolidada (depois de agrupar)
    linhas: int
    #: Linhas da EFD-Contribuições deixadas de fora: o documento já está na EFD ICMS/IPI
    duplicadas: int
    escrituracoes: list[str]


class Consolidacao(BaseModel):
    """A tabela única com os registros escolhidos."""

    registros: list[str]
    bases: list[BaseConsolidada]
    linhas: int
    linhas_origem: int
    duplicadas: int
    gerado_em: str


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
    #: Registros com conteúdo nos arquivos vigentes (o que dá para consolidar)
    registros_disponiveis: list[RegistroDisponivel] = Field(default_factory=list)
    #: Arquivos vigentes que entraram numa versão anterior, sem as linhas (traga de novo)
    arquivos_sem_registros: int = 0
    consolidacao: Consolidacao | None = None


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
    #: Já estavam na base (de uma versão anterior) e tiveram as linhas lidas agora
    atualizados: list[str] = Field(default_factory=list)


class ColunaConsolidada(BaseModel):
    nome: str
    titulo: str
    tipo: str


class ConsolidarRequest(BaseModel):
    """Registros a juntar na tabela única (ex.: ["C170", "C190", "D190"]); vazio = desfazer."""

    registros: list[str] = Field(default_factory=list, max_length=200)


class ConsolidadoPagina(BaseModel):
    """Uma página da tabela consolidada, com o título de cada coluna (do Guia Prático)."""

    colunas: list[ColunaConsolidada]
    total: int
    itens: list[dict[str, Any]]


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
