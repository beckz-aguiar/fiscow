"""Contratos Pydantic v2 do domínio Fiscow (DAG, Auditoria, Base Legal e Marca White-Label)."""

from __future__ import annotations

import re
from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.domain.migrations import GRAPH_SCHEMA_VERSION, migrate_graph_dict

HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def _iso_date(value: str, rule_id: str, campo: str) -> date:
    """Data de vigência no formato AAAA-MM-DD (a comparação com o documento depende disso)."""
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(
            f"Regra '{rule_id}': {campo} deve ser uma data no formato AAAA-MM-DD "
            f"(recebido: '{value}')."
        ) from exc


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
    "ingest_sped",
    "ingest_database",
    "ingest_parquet",
    "ingest_csv",
    "audit_filter",
    "legal_rule_apply",
    "group_aggregate",
    "formula",
    "select_columns",
    "sort_rows",
    "rank_rows",
    "data_cleaning",
    "sql_transform",
    "export_csv",
    "dossier_export",
    "lake_publish",
    "union",
    "note",
]

CompanySector = Literal[
    "industria",
    "comercio_atacadista",
    "comercio_varejista",
    "transporte_logistica",
    "agronegocio",
    "servicos",
]

TaxRegime = Literal[
    "lucro_real",
    "lucro_presumido",
    "simples_nacional",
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
    #: Cor da marca em textos, ícones e bordas, quando a cor de preenchimento não tem contraste
    #: para isso (ex.: lima sobre fundo claro). Vazio = a própria ``primary``.
    primaryText: str | None = None
    #: Texto sobre a cor da marca (botões cheios). Vazio = a cor de fundo do tema.
    onPrimary: str | None = None

    @field_validator("primaryText", "onPrimary")
    @classmethod
    def check_hex_opcional(cls, value: str | None) -> str | None:
        return _validate_hex_color(value) if value else None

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
    #: Família de paleta ("classica", "grafite-lima") e modo; o seletor de aparência usa os dois
    family: str = ""
    mode: Literal["claro", "escuro"] | None = None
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
    aliquota_esperada: float | None = Field(default=None, ge=0.0, le=100.0)
    #: Em vez de uma alíquota fixa, usa a alíquota informada nesta coluna (conferência de
    #: consistência: base × alíquota informada = valor informado).
    aliquota_do_campo: str | None = None
    #: Valor a descontar do esperado (0.3.1). Ex.: ICMS-ST = base ST × alíquota interna − ICMS
    #: próprio (LC 87/1996, art. 8º, § 5º). Se a coluna estiver vazia, o item fica com dados
    #: insuficientes (o vazio não vira zero).
    deduzir_campo: str | None = None
    tolerancia_valor: float = Field(default=0.02, ge=0.0)
    tributo: str | None = None
    campo_base: str | None = None
    campo_valor: str | None = None
    campo_aliquota: str | None = None
    #: De onde a regra foi tirada (publicação oficial, URL ou manual). Obrigatória nos pacotes
    #: que acompanham o Fiscow (Constituição Art. V §1); pacotes do usuário podem omitir.
    fonte: str | None = None

    @model_validator(mode="after")
    def _check_rate(self) -> LegalRule:
        if self.aliquota_esperada is None and not self.aliquota_do_campo:
            raise ValueError(
                f"Regra '{self.rule_id}': informe a alíquota esperada ou o campo de alíquota."
            )
        inicio = _iso_date(self.vigencia_inicio, self.rule_id, "vigencia_inicio")
        if self.vigencia_fim:
            fim = _iso_date(self.vigencia_fim, self.rule_id, "vigencia_fim")
            if fim < inicio:
                raise ValueError(
                    f"Regra '{self.rule_id}': o fim da vigência ({self.vigencia_fim}) é anterior "
                    f"ao início ({self.vigencia_inicio})."
                )
        return self


class LegalRulePack(BaseModel):
    """Pacote versionado de regras tributárias em YAML (editável na aba Regras tributárias)."""

    pack_id: str = Field(min_length=1, max_length=80, pattern=r"^[a-z0-9_]+$")
    nome: str = Field(min_length=1, max_length=160)
    versao: str
    tributo: str
    descricao: str
    #: Colunas padrão das regras do pacote (cada regra pode sobrescrever)
    campo_base: str = "v_bc_icms"
    campo_valor: str = "v_icms"
    campo_aliquota: str | None = "p_icms"
    #: Onde o pacote se aplica (ajuda didática na aba Regras tributárias)
    aplica_em: str = "Notas fiscais (XML NF-e)"
    regras: list[LegalRule]
    editado_em: str | None = None
    origem: Literal["padrao", "editado", "novo"] = "padrao"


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
    """Conexão direcionada entre dois nós do DAG.

    ``target_handle`` identifica a porta de entrada nomeada (ex.: "esquerda"/"direita" de um Join)
    nas ferramentas que declaram portas; nas demais fica vazio (Spec 0016, B-254).
    """

    id: str
    source: str
    target: str
    source_handle: str | None = None
    target_handle: str | None = None


class CompanyProfile(BaseModel):
    """Perfil tributário e operacional da empresa auditada para diagnósticos determinísticos."""

    razao_social: str = ""
    cnpj: str = ""
    uf_sede: str = "SP"
    ramo_atividade: CompanySector = "industria"
    regime_tributario: TaxRegime = "lucro_real"
    caracteristicas: list[str] = Field(
        default_factory=lambda: [
            "usa_materiais_intermediarios",
            "opera_interestadual",
            "possui_frete_insumos",
        ]
    )


class FiscalOpportunityRule(BaseModel):
    """Regra declarativa de oportunidade fiscal carregada de rules_packs/."""

    opportunity_id: str
    titulo: str
    tributo: str
    impacto: Literal["ALTO", "MEDIO", "BAIXO"] = "MEDIO"
    ramos: list[CompanySector] = Field(default_factory=list)
    regimes: list[TaxRegime] = Field(default_factory=list)
    caracteristicas_qualquer: list[str] = Field(default_factory=list)
    exige_divergencia_maior: bool = False
    exige_icms_destacado: bool = False
    resumo: str
    guia_pratico: str
    dispositivo_legal: str


class FiscalOpportunityPack(BaseModel):
    """Catálogo declarativo público de oportunidades fiscais setoriais."""

    pack_id: str
    nome: str
    versao: str
    descricao: str
    oportunidades: list[FiscalOpportunityRule]


class FiscalOpportunityFinding(BaseModel):
    """Oportunidade fiscal avaliada para o perfil da empresa e os dados do lote."""

    opportunity_id: str
    titulo: str
    tributo: str
    impacto: Literal["ALTO", "MEDIO", "BAIXO"]
    resumo: str
    evidencia_lote: str
    guia_pratico: str
    dispositivo_legal: str


class RaioXContexto(BaseModel):
    """Respostas que o Raio-X do imposto usou para montar o fluxo (Spec 0017, H2)."""

    cnpj: str = ""
    #: Regime de PIS/COFINS da empresa analisada; "nao_sei" deixa PIS/COFINS aguardando
    regime: Literal["nao_cumulativo", "cumulativo", "simples", "nao_sei"] = "nao_sei"


class GraphDefinition(BaseModel):
    """Representação serializável e Git-friendly de um fluxo analítico fiscal."""

    graph_id: str
    name: str
    description: str = ""
    company_profile: CompanyProfile = Field(default_factory=CompanyProfile)
    nodes: list[NodeDefinition]
    edges: list[EdgeDefinition]
    #: Versão do formato do fluxo salvo; fluxos antigos são migrados na leitura (Spec 0016)
    schema_version: int = GRAPH_SCHEMA_VERSION
    #: Presente quando o fluxo foi montado pelo Raio-X do imposto (Spec 0017)
    raiox: RaioXContexto | None = None

    @model_validator(mode="before")
    @classmethod
    def _migrate(cls, data: Any) -> Any:
        if isinstance(data, dict):
            migrated, _avisos = migrate_graph_dict(data)
            return migrated
        return data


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
    #: Pasta do Data Lake escolhida na interface (usada pela caixa "Salvar tabela tratada")
    lake_dir: str | None = None


class ManifestInput(BaseModel):
    """Arquivo de entrada lido na execução (só o nome, nunca o caminho completo)."""

    node_id: str
    arquivo: str
    sha256: str


class ManifestRulePack(BaseModel):
    node_id: str
    pack_id: str
    versao: str
    origem: str
    sha256: str


class ManifestStep(BaseModel):
    node_id: str
    tipo: str
    entrada: int
    resultantes: int
    excluidos: int


class RunManifest(BaseModel):
    """Manifesto de execução (Constituição Art. I §3; Spec 0016, B-252).

    Permite refazer a análise e provar que o resultado veio destes arquivos, deste fluxo, destas
    regras e desta versão do Fiscow.
    """

    manifesto_versao: int = 1
    run_id: str
    executado_em: str
    fiscow_versao: str
    schema_version: int
    grafo_sha256: str
    grafo: dict[str, Any]
    ordem_execucao: list[str]
    entradas: list[ManifestInput] = Field(default_factory=list)
    pacotes_regras: list[ManifestRulePack] = Field(default_factory=list)
    etapas: list[ManifestStep] = Field(default_factory=list)
    ambiente: dict[str, str] = Field(default_factory=dict)


class RunFlowResponse(BaseModel):
    """Resposta completa da execução de um fluxo."""

    run_id: str
    executed_at: str
    graph_id: str
    graph_name: str
    execution_order: list[str]
    nodes: dict[str, NodeExecutionSummary]
    dossier: DossierResult | None = None
    manifest: RunManifest | None = None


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
    #: Seções do Dossiê a incluir (Spec 0008, H9); None = a escolha salva no fluxo
    secoes: list[str] | None = Field(default=None, max_length=20)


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


class LakeTableInfo(BaseModel):
    """Metadados de uma tabela Parquet publicada no Data Lake da empresa."""

    table_name: str
    file_path: str
    empresa_ref: str = ""
    descricao: str = ""
    source_run_id: str = ""
    source_node_id: str = ""
    source_kind: str = "approved"
    row_count: int
    columns: list[str]
    published_at: str
    tem_rota: bool = False


class SavedQuery(BaseModel):
    """Consulta SQL DuckDB salva e compartilhável entre usuários do mesmo Data Lake."""

    query_id: str = Field(min_length=1, pattern=r"^[a-zA-Z0-9_-]+$")
    titulo: str = Field(min_length=1, max_length=120)
    descricao: str = ""
    autor: str = "Equipe Fiscal"
    empresa_ref: str = ""
    sql: str = Field(min_length=1)
    tags: list[str] = Field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""


class LakeCatalogResponse(BaseModel):
    """Catálogo completo do Data Lake (tabelas Parquet + queries compartilhadas)."""

    lake_dir: str
    tables: list[LakeTableInfo]
    queries: list[SavedQuery]


class PublishLakeTableRequest(BaseModel):
    """Requisição para publicar a saída de um nó executado como tabela Parquet no Data Lake."""

    run_id: str
    node_id: str
    kind: Literal["approved", "excluded"] = "approved"
    table_name: str = Field(min_length=1, max_length=80)
    empresa_ref: str = ""
    descricao: str = ""
    lake_dir: str | None = None


class SaveQueryRequest(BaseModel):
    """Requisição para salvar ou atualizar uma consulta compartilhável no Data Lake."""

    query_id: str | None = None
    titulo: str = Field(min_length=1, max_length=120)
    descricao: str = ""
    autor: str = "Equipe Fiscal"
    empresa_ref: str = ""
    sql: str = Field(min_length=1)
    tags: list[str] = Field(default_factory=list)
    lake_dir: str | None = None


class RunLakeQueryRequest(BaseModel):
    """Requisição para executar SQL somente-leitura diretamente sobre o Data Lake Parquet."""

    sql: str = Field(min_length=1)
    lake_dir: str | None = None
    limit: int = Field(default=200, ge=1, le=2000)


class RunLakeQueryResponse(BaseModel):
    """Resultado de uma consulta SQL executada no Data Lake."""

    lake_dir: str
    columns: list[str]
    rows: list[dict[str, Any]]
    row_count: int
    truncated: bool
    duration_ms: float


class DetectProfileRequest(BaseModel):
    """Solicita detecção determinística de perfil empresarial a partir dos XMLs."""

    source_dir: str = "fixtures/nfe"


class DetectProfileResponse(BaseModel):
    """Perfil sugerido automaticamente a partir dos dados fiscais dos XMLs."""

    profile: CompanyProfile
    detected_signals: list[str]
