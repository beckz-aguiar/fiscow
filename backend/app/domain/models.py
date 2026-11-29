"""Contratos Pydantic v2 do domínio Fiscow (DAG, Auditoria, Base Legal e Marca White-Label)."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")

OperatorType = Literal[
    "eq",
    "neq",
    "in",
    "not_in",
    "gt",
    "gte",
    "lt",
    "lte",
    "is_null",
    "not_null",
    "contains",
]

NodeType = Literal[
    "ingest_nfe_xml",
    "audit_filter",
    "legal_rule_apply",
    "dossier_export",
    "note",
]


def _validate_hex_color(value: str) -> str:
    cleaned = value.strip()
    if not HEX_COLOR_RE.match(cleaned):
        raise ValueError(f"Cor inválida '{value}'. Use formato hexadecimal (#RGB ou #RRGGBB).")
    return cleaned.upper()


class BrandTokens(BaseModel):
    """Tokens visuais da marca (personalizáveis no modo white-label)."""

    primary: str = "#4F7A1C"
    secondary: str = "#432818"
    accent: str = "#7FA82E"
    surface: str = "#FFFFFF"
    background: str = "#FCF9F2"
    textPrimary: str = "#3A2214"
    textMuted: str = "#6E5849"
    border: str = "#E6DEC8"

    @field_validator(
        "primary",
        "secondary",
        "accent",
        "surface",
        "background",
        "textPrimary",
        "textMuted",
        "border",
    )
    @classmethod
    def check_hex(cls, value: str) -> str:
        return _validate_hex_color(value)


class StatusTokens(BaseModel):
    """Tokens semânticos de auditoria, independentes da paleta de marca."""

    approved: str = "#157347"
    approvedBg: str = "#E8F7EF"
    excluded: str = "#B42318"
    excludedBg: str = "#FEECEB"
    warning: str = "#9A5B00"
    warningBg: str = "#FFF4DE"

    @field_validator(
        "approved",
        "approvedBg",
        "excluded",
        "excludedBg",
        "warning",
        "warningBg",
    )
    @classmethod
    def check_hex(cls, value: str) -> str:
        return _validate_hex_color(value)


class BrandPreset(BaseModel):
    """Preset de tema pronto para seleção rápida."""

    label: str
    description: str = ""
    brand: BrandTokens
    status: StatusTokens


class BrandTheme(BaseModel):
    """Tema ativo usado pela interface e herdado pelo Dossiê HTML exportado."""

    appName: str = Field(default="Fiscow", min_length=1, max_length=80)
    subtitle: str = Field(
        default="Tax Analytics visual, auditável e 100% determinístico",
        max_length=160,
    )
    logoFullUrl: str = Field(default="/api/brand/assets/full")
    logoCompactUrl: str = Field(default="/api/brand/assets/compact")
    logoAlt: str = Field(default="Logotipo Fiscow", max_length=120)
    presetId: str = Field(default="fiscow-padrao")
    brand: BrandTokens = Field(default_factory=BrandTokens)
    status: StatusTokens = Field(default_factory=StatusTokens)


class BrandConfigFile(BaseModel):
    """Estrutura do arquivo central brand.config.json."""

    appName: str
    subtitle: str
    logoFullPath: str
    logoCompactPath: str
    logoAlt: str
    activePreset: str
    presets: dict[str, BrandPreset]

    def to_active_theme(
        self,
        logo_full_url: str = "/api/brand/assets/full",
        logo_compact_url: str = "/api/brand/assets/compact",
    ) -> BrandTheme:
        preset = self.presets.get(self.activePreset) or next(iter(self.presets.values()))
        return BrandTheme(
            appName=self.appName,
            subtitle=self.subtitle,
            logoFullUrl=logo_full_url,
            logoCompactUrl=logo_compact_url,
            logoAlt=self.logoAlt,
            presetId=self.activePreset,
            brand=preset.brand,
            status=preset.status,
        )


class LegalCitation(BaseModel):
    """Fundamentação legal vinculada a um nó ou regra tributária."""

    dispositivo_legal: str = ""
    vigencia_inicio: str | None = None
    vigencia_fim: str | None = None
    fonte: str | None = None


class FilterCondition(BaseModel):
    """Condição declarativa e auditável aplicada em um nó ou regra fiscal."""

    campo: str = Field(min_length=1)
    operador: OperatorType
    valor: Any = None
    motivo_exclusao: str | None = None


class LegalRule(BaseModel):
    """Regra tributária declarativa carregada de pacote YAML."""

    rule_id: str
    titulo: str
    descricao_simples: str
    dispositivo_legal: str
    vigencia_inicio: str
    vigencia_fim: str | None = None
    condicoes: list[FilterCondition] = Field(default_factory=list)
    aliquota_esperada: float = Field(ge=0.0, le=100.0)
    tolerancia_valor: float = Field(default=0.02, ge=0.0)


class LegalRulePack(BaseModel):
    """Pacote versionado de regras tributárias em YAML."""

    pack_id: str
    nome: str
    versao: str
    tributo: str
    descricao: str
    regras: list[LegalRule]


class NodePosition(BaseModel):
    """Coordenadas visuais do nó no canvas React Flow."""

    x: float = 0.0
    y: float = 0.0


class NodeDefinition(BaseModel):
    """Definição de um bloco/nó no grafo visual do Fiscow."""

    id: str = Field(min_length=1, pattern=r"^[a-zA-Z0-9_-]+$")
    type: NodeType
    label: str
    descricao_simples: str = ""
    base_legal: LegalCitation = Field(default_factory=LegalCitation)
    config: dict[str, Any] = Field(default_factory=dict)
    position: NodePosition = Field(default_factory=NodePosition)


class EdgeDefinition(BaseModel):
    """Conexão direcionada entre dois nós do DAG."""

    id: str
    source: str
    target: str


class GraphDefinition(BaseModel):
    """Representação serializável e Git-friendly de um fluxo analítico fiscal."""

    graph_id: str
    name: str
    description: str = ""
    nodes: list[NodeDefinition]
    edges: list[EdgeDefinition]


class DataQualityIssue(BaseModel):
    """Achado individual do check-up automático de Data Quality Fiscal."""

    severidade: Literal["error", "warning"]
    codigo: str
    titulo: str
    descricao: str
    chave_nfe: str | None = None
    arquivo: str | None = None
    detalhes: dict[str, Any] = Field(default_factory=dict)


class DataQualityReport(BaseModel):
    """Relatório consolidado de integridade fiscal gerado na ingestão."""

    arquivos_lidos: int
    notas_unicas: int
    itens_lidos: int
    total_erros: int
    total_alertas: int
    issues: list[DataQualityIssue] = Field(default_factory=list)


class NodeExecutionSummary(BaseModel):
    """Resumo determinístico da execução de um nó (alimenta badges e dossiê)."""

    node_id: str
    node_type: NodeType
    label: str
    descricao_simples: str
    base_legal: LegalCitation
    input_count: int
    approved_count: int
    excluded_count: int
    duration_ms: float
    metrics: dict[str, Any] = Field(default_factory=dict)
    data_quality: DataQualityReport | None = None
    applied_rules: list[LegalRule] = Field(default_factory=list)


class DossierResult(BaseModel):
    """Dossiê didático e memória de cálculo em Markdown e HTML."""

    run_id: str
    generated_at: str
    title: str
    markdown: str
    html: str
    summary_metrics: dict[str, Any] = Field(default_factory=dict)


class RunFlowRequest(BaseModel):
    """Requisição de execução determinística de um grafo."""

    graph: GraphDefinition
    brand_theme: BrandTheme | None = None


class RunFlowResponse(BaseModel):
    """Resposta completa da execução de um fluxo."""

    run_id: str
    executed_at: str
    graph_id: str
    graph_name: str
    execution_order: list[str]
    nodes: dict[str, NodeExecutionSummary]
    dossier: DossierResult | None = None


class AuditInspectionPage(BaseModel):
    """Página de registros aprovados ou excluídos consultada no DuckDB da sessão."""

    run_id: str
    node_id: str
    kind: Literal["approved", "excluded"]
    total: int
    limit: int
    offset: int
    columns: list[str]
    rows: list[dict[str, Any]]


class DossierExportRequest(BaseModel):
    """Requisição para recompilar o Dossiê de uma execução existente com novo tema."""

    brand_theme: BrandTheme | None = None
    title: str | None = None


class UploadBatchResponse(BaseModel):
    """Resposta do upload local de arquivos XML de NF-e."""

    batch_id: str
    source_dir: str
    files_count: int
    files: list[str]


class DirectoryInspectResponse(BaseModel):
    """Diagnóstico rápido de uma pasta de XMLs selecionada pelo usuário."""

    source_dir: str
    resolved_path: str
    exists: bool
    xml_count: int
    files: list[str]
