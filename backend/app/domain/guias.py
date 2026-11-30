"""Contratos dos Guias SPED: catálogo oficial e regras de validação editáveis (Spec 0004)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

SpedKind = Literal["efd_icms_ipi", "efd_contribuicoes"]
RuleKind = Literal[
    "valores_validos",
    "soma_filhos",
    "referencia",
    "maior_que_zero",
    "ate_fim_periodo",
    "pai_obrigatorio",
    "contagem_9900",
    "contagem_bloco",
    "total_linhas",
    "linha_malformada",
]
Severity = Literal["error", "warning", "info"]

SPED_NAMES: dict[str, str] = {
    "efd_icms_ipi": "EFD ICMS/IPI (SPED Fiscal)",
    "efd_contribuicoes": "EFD-Contribuições (PIS/COFINS)",
}


class GuiaCampo(BaseModel):
    """Um campo de registro conforme a tabela do Guia Prático."""

    posicao: int
    nome: str
    descricao: str = ""
    tipo: str | None = None
    tamanho: str | None = None
    decimais: int | None = None
    obrig_entrada: str | None = None
    obrig_saida: str | None = None
    regras_texto: str = ""


class GuiaRegra(BaseModel):
    """Regra executável reconhecida no texto do Guia (ou acrescentada pelo Fiscow)."""

    id: str
    tipo: RuleKind
    registro: str
    campo: str = ""
    valores: list[str] = Field(default_factory=list)
    filho: str = ""
    campo_filho: str = ""
    registro_ref: str = ""
    campo_ref: str = ""
    ignorar_cod_sit: list[str] = Field(default_factory=list)
    origem: Literal["guia", "fiscow"] = "guia"
    titulo: str = ""
    explicacao: str = ""
    texto_oficial: str = ""
    # Estado editável
    ativa: bool = True
    severidade: Severity = "error"
    tolerancia: float = 0.01
    editada: bool = False


class GuiaRegistro(BaseModel):
    codigo: str
    titulo: str
    descricao: str = ""
    validacao_registro: str = ""
    nivel: int | None = None
    ocorrencia: str = ""
    campos: list[GuiaCampo] = Field(default_factory=list)
    regras: list[GuiaRegra] = Field(default_factory=list)


class GuiaSped(BaseModel):
    sped: SpedKind
    fonte: str
    documento: str
    versao_guia: str
    sha256_pdf: str
    extraido_em: str
    registros: list[GuiaRegistro]


class GuiaResumo(BaseModel):
    """Cartão de um SPED na visão geral."""

    sped: SpedKind
    nome: str
    versao_guia: str
    fonte: str
    total_registros: int
    total_campos: int
    total_regras: int
    regras_editadas: int
    blocos: list[dict[str, str]]


class GuiaRegistroResumo(BaseModel):
    codigo: str
    titulo: str
    nivel: int | None
    bloco: str
    campos: int
    regras: int


class RegraEdicao(BaseModel):
    """Edição do usuário sobre uma regra (somente o que pode mudar)."""

    ativa: bool | None = None
    severidade: Severity | None = None
    tolerancia: float | None = Field(default=None, ge=0, le=1_000_000)


class RegrasEdicaoRequest(BaseModel):
    edicoes: dict[str, RegraEdicao]
