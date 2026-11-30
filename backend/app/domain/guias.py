"""Contratos dos Guias SPED: catálogo oficial e regras de validação editáveis (Spec 0004)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

SpedKind = Literal["efd_icms_ipi", "efd_contribuicoes", "ecd", "ecf", "efd_reinf", "e_financeira"]
GuiaFormato = Literal["registros", "eventos"]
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
    "ecd": "ECD (Escrituração Contábil Digital)",
    "ecf": "ECF (Escrituração Contábil Fiscal — IRPJ/CSLL)",
    "efd_reinf": "EFD-Reinf (retenções e informações fiscais)",
    "e_financeira": "e-Financeira (operações financeiras)",
}

#: Nome do documento oficial de cada escrituração (o que o usuário procura no Portal SPED)
DOC_NAMES: dict[str, str] = {
    "efd_icms_ipi": "Guia Prático da EFD ICMS/IPI",
    "efd_contribuicoes": "Guia Prático da EFD-Contribuições",
    "ecd": "Manual de Orientação do Leiaute da ECD",
    "ecf": "Manual de Orientação do Leiaute da ECF",
    "efd_reinf": "Manual de Orientação do Usuário da EFD-Reinf",
    "e_financeira": "Manual da e-Financeira — Anexos II, III e IV (leiautes)",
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
    #: Grupo XML pai (só em leiautes por evento: e-Financeira)
    grupo: str = ""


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
    #: Orientações de preenchimento (eventos da EFD-Reinf)
    orientacoes: str = ""
    campos: list[GuiaCampo] = Field(default_factory=list)
    regras: list[GuiaRegra] = Field(default_factory=list)


class GuiaSped(BaseModel):
    sped: SpedKind
    formato: GuiaFormato = "registros"
    fonte: str
    url_fonte: str = ""
    documento: str
    versao_guia: str
    sha256_pdf: str
    extraido_em: str
    #: Nomes oficiais dos blocos, quando o documento os traz (ECD e ECF)
    blocos: dict[str, str] = Field(default_factory=dict)
    registros: list[GuiaRegistro]
    #: Preenchido ao carregar: "embutido" (veio com o Fiscow) ou "atualizado" (baixado)
    origem: Literal["embutido", "atualizado"] = "embutido"


class GuiaResumo(BaseModel):
    """Cartão de um SPED na visão geral."""

    sped: SpedKind
    nome: str
    documento: str = ""
    formato: GuiaFormato = "registros"
    versao_guia: str
    url_fonte: str = ""
    extraido_em: str = ""
    origem: Literal["embutido", "atualizado"] = "embutido"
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
