export type NodeType =
  | 'ingest_nfe_xml'
  | 'ingest_sped'
  | 'ingest_database'
  | 'audit_filter'
  | 'legal_rule_apply'
  | 'group_aggregate'
  | 'formula'
  | 'select_columns'
  | 'sort_rows'
  | 'rank_rows'
  | 'data_cleaning'
  | 'sql_transform'
  | 'export_csv'
  | 'dossier_export'
  | 'lake_publish'
  | 'union'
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
  aliquota_esperada?: number | null;
  /** Conferência de consistência: usa a alíquota informada nesta coluna. */
  aliquota_do_campo?: string | null;
  tolerancia_valor: number;
  tributo?: string | null;
  campo_base?: string | null;
  campo_valor?: string | null;
  campo_aliquota?: string | null;
  /** De onde a regra foi tirada (obrigatória nos pacotes que acompanham o Fiscow). */
  fonte?: string | null;
}

export interface LegalRulePack {
  pack_id: string;
  nome: string;
  versao: string;
  tributo: string;
  descricao: string;
  campo_base: string;
  campo_valor: string;
  campo_aliquota?: string | null;
  aplica_em: string;
  regras: LegalRule[];
  editado_em?: string | null;
  origem: 'padrao' | 'editado' | 'novo';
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
  /** Porta de entrada nomeada (ferramentas com várias entradas distintas, como o Join). */
  source_handle?: string | null;
  target_handle?: string | null;
}

export interface GraphDefinition {
  graph_id: string;
  name: string;
  description: string;
  company_profile?: CompanyProfile;
  nodes: NodeDefinition[];
  edges: EdgeDefinition[];
  /** Versão do formato do fluxo salvo (Spec 0016); fluxos antigos são migrados ao abrir. */
  schema_version?: number;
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
  manifest?: RunManifest | null;
}

/** Manifesto de execução (Spec 0016): o que foi lido, com que regras e em que versão. */
export interface RunManifest {
  manifesto_versao: number;
  run_id: string;
  executado_em: string;
  fiscow_versao: string;
  schema_version: number;
  grafo_sha256: string;
  grafo: Record<string, unknown>;
  ordem_execucao: string[];
  entradas: { node_id: string; arquivo: string; sha256: string }[];
  pacotes_regras: { node_id: string; pack_id: string; versao: string; origem: string; sha256: string }[];
  etapas: { node_id: string; tipo: string; entrada: number; resultantes: number; excluidos: number }[];
  ambiente: Record<string, string>;
}

export interface MigrateFlowResponse {
  graph: GraphDefinition;
  avisos: string[];
  versao_original: number;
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
  tem_rota?: boolean;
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

// ── Rota de tratamento (Spec 0005) ──────────────────────────────────────────
export interface RotaOrigem {
  tipo: string;
  referencia: string;
  sha256: string;
  detalhes: string;
}

export interface RotaPasso {
  ordem: number;
  node_id: string;
  tipo: NodeType;
  titulo: string;
  o_que_fez: string;
  configuracao: string[];
  regras: string[];
  entradas: number;
  saidas: number;
  excluidos: number;
  duracao_ms: number;
}

export interface RotaTratamento {
  tabela: string;
  fluxo_id: string;
  fluxo_nome: string;
  run_id: string;
  gerada_em: string;
  versao_fiscow: string;
  origens: RotaOrigem[];
  passos: RotaPasso[];
  linhas: number;
  colunas: string[];
}

// ── Guias SPED (Spec 0004) ──────────────────────────────────────────────────
export type SpedKind = 'efd_icms_ipi' | 'efd_contribuicoes' | 'ecd' | 'ecf' | 'efd_reinf' | 'e_financeira';
export type GuiaFormato = 'registros' | 'eventos';
export type GuiaOrigem = 'embutido' | 'atualizado';
export type RuleSeverity = 'error' | 'warning' | 'info';

export interface GuiaResumo {
  sped: SpedKind;
  nome: string;
  /** Nome do documento oficial (ex.: "Guia Prático da EFD ICMS/IPI") */
  documento: string;
  formato: GuiaFormato;
  versao_guia: string;
  url_fonte: string;
  extraido_em: string;
  origem: GuiaOrigem;
  fonte: string;
  total_registros: number;
  total_campos: number;
  total_regras: number;
  regras_editadas: number;
  blocos: { bloco: string; nome: string; descricao: string }[];
}

export interface GuiaRegistroResumo {
  codigo: string;
  titulo: string;
  nivel: number | null;
  bloco: string;
  campos: number;
  regras: number;
}

export interface GuiaCampo {
  posicao: number;
  nome: string;
  descricao: string;
  tipo: string | null;
  tamanho: string | null;
  decimais: number | null;
  obrig_entrada: string | null;
  obrig_saida: string | null;
  regras_texto: string;
  /** Grupo XML pai (leiautes por evento) */
  grupo?: string;
}

export interface GuiaRegra {
  id: string;
  tipo: string;
  registro: string;
  campo: string;
  valores: string[];
  filho: string;
  campo_filho: string;
  registro_ref: string;
  campo_ref: string;
  origem: 'guia' | 'fiscow';
  titulo: string;
  explicacao: string;
  texto_oficial: string;
  ativa: boolean;
  severidade: RuleSeverity;
  tolerancia: number;
  editada: boolean;
}

export interface GuiaRegistro {
  codigo: string;
  titulo: string;
  descricao: string;
  validacao_registro: string;
  nivel: number | null;
  ocorrencia: string;
  campos: GuiaCampo[];
  regras: GuiaRegra[];
  /** Orientações de preenchimento (eventos da EFD-Reinf) */
  orientacoes?: string;
}

export interface RegraEdicao {
  ativa?: boolean;
  severidade?: RuleSeverity;
  tolerancia?: number;
}

export interface PyWebViewDesktopApi {
  get_app_info: () => Promise<{ desktop: boolean; appName: string; version: string }>;
  select_xml_folder: () => Promise<{ cancelled: boolean; path?: string; xml_count?: number }>;
  select_database_file?: () => Promise<{ cancelled: boolean; path?: string }>;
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
  save_binary_file: (
    defaultFilename: string,
    base64: string,
    kind: 'pdf',
  ) => Promise<{ saved: boolean; path?: string }>;
}

declare global {
  interface Window {
    pywebview?: {
      api?: PyWebViewDesktopApi;
    };
  }
}

/** Situação de um Guia frente ao Portal SPED (botão "Verificar atualizações"). */
export interface GuiaAtualizacao {
  sped: SpedKind;
  nome: string;
  documento: string;
  versao_atual: string;
  origem: GuiaOrigem;
  versao_disponivel: string | null;
  atualizar: boolean;
  erro: string | null;
}

/** Progresso de uma atualização de Guias em andamento. */
export interface GuiaUpdateJob {
  job_id: string;
  speds: SpedKind[];
  etapa: 'na_fila' | 'verificando' | 'baixando' | 'lendo' | 'validando' | 'concluido' | 'parcial' | 'erro';
  progresso: number;
  mensagem: string;
  atual: SpedKind | null;
  concluidos: SpedKind[];
  erros: Record<string, string>;
  terminado: boolean;
}

/** Uma seção do Dossiê que o usuário pode incluir ou não (Spec 0008, H9). */
export interface DossierSection {
  id: string;
  titulo: string;
  descricao: string;
}

/** Banco SQLite inspecionado (Spec 0008, H8). */
export interface SqliteInspectResponse {
  arquivo: string;
  tabelas: { nome: string; tipo: 'table' | 'view'; linhas: number; colunas: { nome: string; tipo: string }[] }[];
}

/** Ferramentas do Estúdio (Spec 0009): coluna que chega a uma ferramenta. */
export type ColumnKind = 'texto' | 'inteiro' | 'decimal' | 'moeda' | 'data' | 'logico';

export interface ColumnInfo {
  nome: string;
  tipo: ColumnKind;
}

export interface InputSchema {
  colunas: ColumnInfo[];
  origem: 'ultima_execucao' | 'previa';
}

export interface FormulaFunction {
  nome: string;
  modelo: string;
  descricao: string;
}
