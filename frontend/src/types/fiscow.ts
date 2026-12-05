/**
 * Tipos do contrato com o backend (Constituição Art. IV §5; Spec 0016, B-256).
 *
 * Os tipos de dados da API são GERADOS do OpenAPI do backend em `api.gen.ts`
 * (`scripts/export_openapi.py` → `frontend/openapi.json` → `npm run gen:types`). Aqui ficam só
 * apelidos com os nomes usados no frontend, uniões auxiliares e a ponte do desktop (pywebview),
 * que não passa pela API HTTP. Não edite `api.gen.ts` à mão.
 */
import type { components } from './api.gen';

type Schemas = components['schemas'];

export type NodeType = Schemas['NodeDefinition']['type'];

export type CompanySector = Schemas['CompanyProfile']['ramo_atividade'];

export type TaxRegime = Schemas['CompanyProfile']['regime_tributario'];

export type CompanyProfile = Schemas['CompanyProfile'];

export type FilterOperator = Schemas['FilterCondition']['operador'];

export type BrandTokens = Schemas['BrandTokens'];

export type StatusTokens = Schemas['StatusTokens'];

export type BrandPreset = Schemas['BrandPreset'];

export type BrandConfigFile = Schemas['BrandConfigFile'];

export type BrandTheme = Schemas['BrandTheme'];

export type LegalCitation = Schemas['LegalCitation'];

export type FilterCondition = Schemas['FilterCondition'];

export type LegalRule = Schemas['LegalRule'];

export type LegalRulePack = Schemas['LegalRulePack'];

export type NodePosition = Schemas['NodePosition'];

export type NodeDefinition = Schemas['NodeDefinition'];

export type EdgeDefinition = Schemas['EdgeDefinition'];

export type GraphDefinition = Schemas['GraphDefinition'];

export type DataQualityIssue = Schemas['DataQualityIssue'];

export type DataQualityReport = Schemas['DataQualityReport'];

export type NodeExecutionSummary = Schemas['NodeExecutionSummary'];

export type DossierResult = Schemas['DossierResult'];

export type RunFlowResponse = Schemas['RunFlowResponse'];

/** Manifesto de execução (Spec 0016): o que foi lido, com que regras e em que versão. */
export type RunManifest = Schemas['RunManifest'];

export type MigrateFlowResponse = Schemas['MigrateFlowResponse'];

export type AuditInspectionPage = Schemas['AuditInspectionPage'];

export type UploadBatchResponse = Schemas['UploadBatchResponse'];

export type DirectoryInspectResponse = Schemas['DirectoryInspectResponse'];

export type LakeTableInfo = Schemas['LakeTableInfo'];

export type SavedQuery = Schemas['SavedQuery'];

export type LakeCatalogResponse = Schemas['LakeCatalogResponse'];

export type RunLakeQueryResponse = Schemas['RunLakeQueryResponse'];

export type DetectProfileResponse = Schemas['DetectProfileResponse'];

// ── Explorador SPED (Spec 0002) ─────────────────────────────────────────────

export type SpedAlertSeverity = Schemas['SpedAlert']['severidade'];

export type SpedAlert = Schemas['SpedAlert'];

export type SpedRegisterCount = Schemas['SpedRegisterCount'];

export type SpedBlockSummary = Schemas['SpedBlockSummary'];

export type SpedFileSummary = Schemas['SpedFileSummary'];

export type SpedTreeNode = Schemas['SpedTreeNode'];

export type SpedTreePage = Schemas['SpedTreePage'];

export type SpedFieldValue = Schemas['SpedFieldValue'];

export type SpedRecordDetail = Schemas['SpedRecordDetail'];

export type SpedSearchHit = Schemas['SpedSearchHit'];

export type SpedSearchResult = Schemas['SpedSearchResult'];

export type SpedUploadResponse = Schemas['SpedUploadResponse'];

// ── Linhagem e funil (Spec 0003) ────────────────────────────────────────────

export type LineageStatus = Schemas['LineageStep']['status'];

export type LineageStep = Schemas['LineageStep'];

export type LineageResponse = Schemas['LineageResponse'];

export type ExclusionReason = Schemas['ExclusionReason'];

// ── Rota de tratamento (Spec 0005) ──────────────────────────────────────────
export type RotaOrigem = Schemas['RotaOrigem'];

export type RotaPasso = Schemas['RotaPasso'];

export type RotaTratamento = Schemas['RotaTratamento'];

// ── Guias SPED (Spec 0004) ──────────────────────────────────────────────────
export type SpedKind = Schemas['GuiaResumo']['sped'];
export type GuiaFormato = Schemas['GuiaResumo']['formato'];
export type GuiaOrigem = Schemas['GuiaResumo']['origem'];
export type RuleSeverity = Schemas['GuiaRegra']['severidade'];

export type GuiaResumo = Schemas['GuiaResumo'];

export type GuiaRegistroResumo = Schemas['GuiaRegistroResumo'];

export type GuiaCampo = Schemas['GuiaCampo'];

export type GuiaRegra = Schemas['GuiaRegra'];

export type GuiaRegistro = Schemas['GuiaRegistro'];

export type RegraEdicao = Schemas['RegraEdicao'];

// Cadastros SPED consolidados (0.3.1, Spec 0018)
export type EntidadeCadastro = 'estabelecimentos' | 'participantes' | 'produtos';
export type CadastrosResumo = Schemas['CadastrosResumo'];
export type EnviarLakeResposta = Schemas['EnviarLakeResposta'];
export type CadastroArquivo = Schemas['CadastroArquivo'];
export type CoberturaCompetencia = Schemas['CoberturaCompetencia'];
export type CadastroMudanca = Schemas['CadastroMudanca'];
export type MudancasPagina = Schemas['MudancasPagina'];
export type AdicionarCadastrosResposta = Schemas['AdicionarCadastrosResposta'];
export type RegistroDisponivel = Schemas['RegistroDisponivel'];
export type Consolidacao = Schemas['Consolidacao'];
export type ConsolidadoPagina = Schemas['ConsolidadoPagina'];
/** Uma linha da lista: campos do registro (minúsculas) + resumo da consolidação. */
export interface CadastroLinha {
  _chave: string;
  tipo: string;
  competencia: string;
  primeira: string;
  ultima: string;
  n_competencias: number;
  tipos: string[];
  n_mudancas: number;
  mudanca_fiscal: boolean;
  [campo: string]: string | number | boolean | string[] | null;
}
export interface CadastrosPagina {
  total: number;
  itens: CadastroLinha[];
}
export interface CadastroHistorico {
  versoes: Record<string, string | boolean | null>[];
  mudancas: CadastroMudanca[];
  alteracoes_0205: Record<string, string | null>[];
}
export interface FiltrosCadastro {
  busca?: string;
  cnpj_estab?: string;
  tipo_item?: string;
  so_mudancas?: boolean;
  revelar?: boolean;
}

export interface PyWebViewDesktopApi {
  /** Confirmação ao fechar com fluxos não salvos (só no desktop). */
  definir_alteracoes_pendentes?: (valor: boolean) => Promise<{ ok: boolean }>;
  confirmacao_aberta?: () => Promise<{ ok: boolean }>;
  fechar_sem_salvar?: () => Promise<{ ok: boolean }>;
  get_app_info: () => Promise<{ desktop: boolean; appName: string; version: string }>;
  select_xml_folder: () => Promise<{ cancelled: boolean; path?: string; xml_count?: number }>;
  select_database_file?: () => Promise<{ cancelled: boolean; path?: string }>;
  select_sped_files?: () => Promise<{ cancelled: boolean; paths?: string[] }>;
  select_sped_folder?: () => Promise<{ cancelled: boolean; path?: string; txt_count?: number }>;
  /** Arquivos e pasta Parquet (Spec 0024). */
  select_parquet_files?: (multiplos?: boolean) => Promise<{ cancelled: boolean; paths?: string[] }>;
  select_parquet_folder?: () => Promise<{ cancelled: boolean; path?: string }>;
  /** Arquivo e pasta CSV (Spec 0024). */
  select_csv_file?: () => Promise<{ cancelled: boolean; path?: string }>;
  select_csv_folder?: () => Promise<{ cancelled: boolean; path?: string }>;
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
export type GuiaAtualizacao = Schemas['GuiaAtualizacao'];

/** Progresso de uma atualização de Guias em andamento. */
export type GuiaUpdateJob = Schemas['GuiaUpdateJob'];

/** Uma seção do Dossiê que o usuário pode incluir ou não (Spec 0008, H9). */
export type DossierSection = Schemas['DossierSection'];

/** Banco SQLite inspecionado (Spec 0008, H8). */
export type SqliteInspectResponse = Schemas['SqliteInspectResponse'];
export type ParquetConjunto = Schemas['ParquetConjunto'];
export type ParquetListagem = Schemas['ParquetListagem'];
export type CsvConjunto = Schemas['CsvConjunto'];

/** Ferramentas do Estúdio (Spec 0009): coluna que chega a uma ferramenta. */
export type ColumnKind = Schemas['ColunaInfo']['tipo'];

export type ColumnInfo = Schemas['ColunaInfo'];

export type InputSchema = Schemas['EsquemaEntrada'];

export type FormulaFunction = Schemas['FuncaoFormula'];

// --- Raio-X do imposto (Spec 0017) ---
export type SankeyLayout = Schemas['SankeyLayout'];
export type SankeyNo = Schemas['SankeyNo'];
export type SankeyFaixa = Schemas['SankeyFaixa'];
export type RegraRef = Schemas['RegraRef'];
export type Agrupamento = SankeyLayout['agrupamento'];
export type Cenario = SankeyLayout['cenario'];
export type AnaliseLote = Schemas['AnaliseLote'];
export type SpedRegistroOpcao = Schemas['SpedRegistroOpcao'];
// Conciliação XML × SPED (Spec 0019)
export type Conciliacao = Schemas['Conciliacao'];
export type NotaConciliada = Schemas['NotaConciliada'];
export type ItemConciliado = Schemas['ItemConciliado'];
export type RegimeRaioX = Schemas['RaioXRequest']['regime'];
export type RaioXResponse = Schemas['RaioXResponse'];
export type ItensDinheiro = Schemas['ItensDinheiro'];
export type ItemDinheiro = Schemas['ItemDinheiro'];
export type ExplicacaoDiferenca = Schemas['ExplicacaoDiferenca'];
export type RegraNaExecucao = Schemas['RegraNaExecucao'];
export type Orientacao = Schemas['Orientacao'];
