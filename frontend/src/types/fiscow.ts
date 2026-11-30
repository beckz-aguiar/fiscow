export type NodeType =
  | 'ingest_nfe_xml'
  | 'ingest_sped'
  | 'audit_filter'
  | 'legal_rule_apply'
  | 'group_aggregate'
  | 'sql_transform'
  | 'export_csv'
  | 'dossier_export'
  | 'note';

export type CompanySector =
  | 'industria'
  | 'comercio_atacadista'
  | 'comercio_varejista'
  | 'transporte_logistica'
  | 'agronegocio'
  | 'servicos';

export type TaxRegime = 'lucro_real' | 'lucro_presumido' | 'simples_nacional';

export interface CompanyProfile {
  razao_social: string;
  cnpj: string;
  uf_sede: string;
  ramo_atividade: CompanySector;
  regime_tributario: TaxRegime;
  caracteristicas: string[];
}

export type FilterOperator =
  | 'eq'
  | 'neq'
  | 'in'
  | 'not_in'
  | 'gt'
  | 'gte'
  | 'lt'
  | 'lte'
  | 'is_null'
  | 'not_null'
  | 'contains';

export interface BrandTokens {
  primary: string;
  secondary: string;
  accent: string;
  surface: string;
  background: string;
  textPrimary: string;
  textMuted: string;
  border: string;
}

export interface StatusTokens {
  approved: string;
  approvedBg: string;
  excluded: string;
  excludedBg: string;
  warning: string;
  warningBg: string;
}

export interface BrandPreset {
  label: string;
  description: string;
  brand: BrandTokens;
  status: StatusTokens;
}

export interface BrandConfigFile {
  appName: string;
  subtitle: string;
  logoFullPath: string;
  logoCompactPath: string;
  logoAlt: string;
  activePreset: string;
  presets: Record<string, BrandPreset>;
}

export interface BrandTheme {
  appName: string;
  subtitle: string;
  logoFullUrl: string;
  logoCompactUrl: string;
  logoAlt: string;
  presetId: string;
  brand: BrandTokens;
  status: StatusTokens;
}

export interface LegalCitation {
  dispositivo_legal: string;
  vigencia_inicio?: string | null;
  vigencia_fim?: string | null;
  fonte?: string | null;
}

export interface FilterCondition {
  campo: string;
  operador: FilterOperator;
  valor?: unknown;
  motivo_exclusao?: string | null;
}

export interface LegalRule {
  rule_id: string;
  titulo: string;
  descricao_simples: string;
  dispositivo_legal: string;
  vigencia_inicio: string;
  vigencia_fim?: string | null;
  condicoes: FilterCondition[];
  aliquota_esperada: number;
  tolerancia_valor: number;
}

export interface LegalRulePack {
  pack_id: string;
  nome: string;
  versao: string;
  tributo: string;
  descricao: string;
  regras: LegalRule[];
}

export interface NodePosition {
  x: number;
  y: number;
}

export interface NodeDefinition {
  id: string;
  type: NodeType;
  label: string;
  descricao_simples: string;
  base_legal: LegalCitation;
  config: Record<string, unknown>;
  position: NodePosition;
}

export interface EdgeDefinition {
  id: string;
  source: string;
  target: string;
}

export interface GraphDefinition {
  graph_id: string;
  name: string;
  description: string;
  company_profile?: CompanyProfile;
  nodes: NodeDefinition[];
  edges: EdgeDefinition[];
}

export interface DataQualityIssue {
  severidade: 'error' | 'warning';
  codigo: string;
  titulo: string;
  descricao: string;
  chave_nfe?: string | null;
  arquivo?: string | null;
  detalhes: Record<string, unknown>;
}

export interface DataQualityReport {
  arquivos_lidos: number;
  notas_unicas: number;
  itens_lidos: number;
  total_erros: number;
  total_alertas: number;
  issues: DataQualityIssue[];
}

export interface NodeExecutionSummary {
  node_id: string;
  node_type: NodeType;
  label: string;
  descricao_simples: string;
  base_legal: LegalCitation;
  input_count: number;
  approved_count: number;
  excluded_count: number;
  duration_ms: number;
  metrics: Record<string, unknown>;
  data_quality?: DataQualityReport | null;
  applied_rules: LegalRule[];
}

export interface DossierResult {
  run_id: string;
  generated_at: string;
  title: string;
  markdown: string;
  html: string;
  summary_metrics: Record<string, unknown>;
}

export interface RunFlowResponse {
  run_id: string;
  executed_at: string;
  graph_id: string;
  graph_name: string;
  execution_order: string[];
  nodes: Record<string, NodeExecutionSummary>;
  dossier?: DossierResult | null;
}

export interface AuditInspectionPage {
  run_id: string;
  node_id: string;
  kind: 'approved' | 'excluded';
  total: number;
  limit: number;
  offset: number;
  columns: string[];
  rows: Record<string, unknown>[];
}

export interface UploadBatchResponse {
  batch_id: string;
  source_dir: string;
  files_count: number;
  files: string[];
}

export interface DirectoryInspectResponse {
  source_dir: string;
  resolved_path: string;
  exists: boolean;
  xml_count: number;
  files: string[];
}

export interface LakeTableInfo {
  table_name: string;
  file_path: string;
  empresa_ref: string;
  descricao: string;
  source_run_id: string;
  source_node_id: string;
  source_kind: string;
  row_count: number;
  columns: string[];
  published_at: string;
}

export interface SavedQuery {
  query_id: string;
  titulo: string;
  descricao: string;
  autor: string;
  empresa_ref: string;
  sql: string;
  tags: string[];
  created_at: string;
  updated_at: string;
}

export interface LakeCatalogResponse {
  lake_dir: string;
  tables: LakeTableInfo[];
  queries: SavedQuery[];
}

export interface RunLakeQueryResponse {
  lake_dir: string;
  columns: string[];
  rows: Record<string, unknown>[];
  row_count: number;
  truncated: boolean;
  duration_ms: number;
}

export interface DetectProfileResponse {
  profile: CompanyProfile;
  detected_signals: string[];
}

// ── Explorador SPED (Spec 0002) ─────────────────────────────────────────────

export type SpedAlertSeverity = 'error' | 'warning' | 'info';

export interface SpedAlert {
  linha: number;
  reg: string;
  codigo: string;
  severidade: SpedAlertSeverity;
  titulo: string;
  explicacao: string;
}

export interface SpedRegisterCount {
  reg: string;
  nome: string;
  quantidade: number;
}

export interface SpedBlockSummary {
  bloco: string;
  nome: string;
  descricao: string;
  linha_abertura: number | null;
  total_linhas: number;
  registros: SpedRegisterCount[];
  frase: string;
  alertas: number;
}

export interface SpedFileSummary {
  sped_id: string;
  arquivo: string;
  layout_nome: string;
  layout_versao: string;
  cod_ver: string;
  empresa: string;
  cnpj: string;
  periodo_inicio: string;
  periodo_fim: string;
  total_linhas: number;
  blocos: SpedBlockSummary[];
  total_alertas: number;
  alertas_por_codigo: Record<string, number>;
  sha256: string;
}

export interface SpedTreeNode {
  linha: number;
  reg: string;
  nivel: number;
  linha_pai: number | null;
  nome: string;
  rotulo: string;
  filhos: number;
  alertas: number;
  alertas_abaixo: number;
}

export interface SpedTreePage {
  sped_id: string;
  pai: number | null;
  total: number;
  offset: number;
  limit: number;
  nos: SpedTreeNode[];
}

export interface SpedFieldValue {
  posicao: number;
  nome: string;
  titulo: string;
  explicacao: string;
  valor_bruto: string;
  valor_formatado: string;
  significado: string;
  pessoal: boolean;
}

export interface SpedRecordDetail {
  sped_id: string;
  linha: number;
  reg: string;
  nome: string;
  descricao: string;
  nivel: number;
  bloco: string;
  caminho: SpedTreeNode[];
  campos: SpedFieldValue[];
  linha_bruta: string;
  alertas: SpedAlert[];
  mapeado: boolean;
}

export interface SpedSearchHit {
  linha: number;
  reg: string;
  rotulo: string;
  caminho: number[];
}

export interface SpedSearchResult {
  sped_id: string;
  consulta: string;
  total: number;
  resultados: SpedSearchHit[];
}

export interface SpedUploadResponse {
  source_path: string;
  arquivo: string;
  tamanho_bytes: number;
}

// ── Linhagem e funil (Spec 0003) ────────────────────────────────────────────

export type LineageStatus = 'seguiu' | 'separado' | 'resumido' | 'nao_chegou' | 'sem_dados';

export interface LineageStep {
  node_id: string;
  label: string;
  node_type: NodeType;
  status: LineageStatus;
  motivo: string;
  regra_id: string;
  detalhes: Record<string, unknown>;
}

export interface LineageResponse {
  run_id: string;
  chave: Record<string, unknown>;
  origem: Record<string, unknown>;
  passos: LineageStep[];
}

export interface ExclusionReason {
  motivo: string;
  regra_id: string;
  quantidade: number;
}

export interface PyWebViewDesktopApi {
  get_app_info: () => Promise<{ desktop: boolean; appName: string; version: string }>;
  select_xml_folder: () => Promise<{ cancelled: boolean; path?: string; xml_count?: number }>;
  select_xml_files: () => Promise<{
    cancelled: boolean;
    batch_id?: string;
    source_dir?: string;
    files_count?: number;
    files?: string[];
    error?: string;
  }>;
  save_text_file: (
    defaultFilename: string,
    content: string,
    kind: 'html' | 'md' | 'csv' | 'json' | 'query',
  ) => Promise<{ saved: boolean; path?: string }>;
  open_flow_file: () => Promise<{ cancelled: boolean; path?: string; content?: string }>;
}

declare global {
  interface Window {
    pywebview?: {
      api?: PyWebViewDesktopApi;
    };
  }
}
