"""Contratos do domínio SPED: leiaute declarativo, árvore de registros e alertas (Spec 0002)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

FieldKind = Literal["texto", "data", "dinheiro", "decimal", "percentual", "inteiro"]
AlertSeverity = Literal["error", "warning", "info"]


class SpedFieldLayout(BaseModel):
    """Um campo de um registro, conforme o Guia Prático."""

    nome: str = Field(min_length=1)
    titulo: str = ""
    explicacao: str = ""
    tipo: FieldKind = "texto"
    valores: str | None = None
    pessoal: bool = False


class SpedRegisterLayout(BaseModel):
    """Um tipo de registro (ex.: C100), com nível hierárquico e campos."""

    codigo: str = Field(min_length=4, max_length=4)
    nivel: int = Field(ge=0, le=6)
    nome: str
    descricao: str = ""
    rotulo: str | None = None
    pais: list[str] = Field(default_factory=list)
    campos: list[SpedFieldLayout] = Field(default_factory=list)


class SpedBlockLayout(BaseModel):
    nome: str
    descricao: str = ""


class SpedLayout(BaseModel):
    """Leiaute completo de um tipo de arquivo SPED (ex.: EFD ICMS/IPI)."""

    layout_id: str
    nome: str
    versao: str
    fonte: str
    cod_ver_suportados: list[str] = Field(default_factory=list)
    blocos: dict[str, SpedBlockLayout]
    valores: dict[str, dict[str, str]] = Field(default_factory=dict)
    registros: list[SpedRegisterLayout]

    def register(self, codigo: str) -> SpedRegisterLayout | None:
        return self._index().get(codigo)

    def _index(self) -> dict[str, SpedRegisterLayout]:
        cached: dict[str, SpedRegisterLayout] | None = getattr(self, "_cache", None)
        if cached is None:
            cached = {reg.codigo: reg for reg in self.registros}
            object.__setattr__(self, "_cache", cached)
        return cached


class SpedAlert(BaseModel):
    """Alerta estrutural encontrado no arquivo, com explicação em linguagem simples."""

    linha: int
    reg: str
    codigo: str
    severidade: AlertSeverity
    titulo: str
    explicacao: str


class SpedRegisterCount(BaseModel):
    reg: str
    nome: str
    quantidade: int


class SpedBlockSummary(BaseModel):
    """Cartão do "Mapa do arquivo": um bloco com contagens em linguagem natural."""

    bloco: str
    nome: str
    descricao: str
    linha_abertura: int | None = None
    total_linhas: int
    registros: list[SpedRegisterCount]
    frase: str
    alertas: int


class SpedFileSummary(BaseModel):
    """Resultado da abertura de um arquivo SPED no Explorador."""

    sped_id: str
    sped: str = "efd_icms_ipi"
    arquivo: str
    layout_nome: str
    layout_versao: str
    cod_ver: str = ""
    empresa: str = ""
    cnpj: str = ""
    periodo_inicio: str = ""
    periodo_fim: str = ""
    total_linhas: int
    blocos: list[SpedBlockSummary]
    total_alertas: int
    alertas_por_codigo: dict[str, int] = Field(default_factory=dict)
    sha256: str


class SpedTreeNode(BaseModel):
    """Um nó da árvore pai → filho."""

    linha: int
    reg: str
    nivel: int
    linha_pai: int | None
    nome: str
    rotulo: str
    filhos: int
    alertas: int
    alertas_abaixo: int


class SpedTreePage(BaseModel):
    sped_id: str
    pai: int | None
    total: int
    offset: int
    limit: int
    nos: list[SpedTreeNode]


class SpedFieldValue(BaseModel):
    """Um campo da Ficha do registro: nome oficial, nome amigável, explicação e valor."""

    posicao: int
    nome: str
    titulo: str
    explicacao: str = ""
    valor_bruto: str
    valor_formatado: str
    significado: str = ""
    pessoal: bool = False


class SpedRecordDetail(BaseModel):
    """Ficha completa de um registro."""

    sped_id: str
    linha: int
    reg: str
    nome: str
    descricao: str
    nivel: int
    bloco: str
    caminho: list[SpedTreeNode]
    campos: list[SpedFieldValue]
    linha_bruta: str
    alertas: list[SpedAlert]
    mapeado: bool


class SpedSearchHit(BaseModel):
    linha: int
    reg: str
    rotulo: str
    caminho: list[int]


class SpedSearchResult(BaseModel):
    sped_id: str
    consulta: str
    total: int
    resultados: list[SpedSearchHit]


class SpedOpenRequest(BaseModel):
    source_path: str = Field(min_length=1)


class SpedUploadResponse(BaseModel):
    source_path: str
    arquivo: str
    tamanho_bytes: int
