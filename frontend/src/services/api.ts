import { withSchemaVersion } from '../features/editor/connections';
import type {
  AuditInspectionPage,
  BrandConfigFile,
  BrandTheme,
  DetectProfileResponse,
  DirectoryInspectResponse,
  DossierResult,
  ColumnInfo,
  DossierSection,
  FormulaFunction,
  InputSchema,
  SqliteInspectResponse,
  CsvConjunto,
  ParquetConjunto,
  ParquetListagem,
  ExclusionReason,
  GraphDefinition,
  GuiaAtualizacao,
  GuiaRegistro,
  GuiaRegistroResumo,
  GuiaRegra,
  GuiaResumo,
  GuiaUpdateJob,
  RegraEdicao,
  RotaTratamento,
  SpedKind,
  LineageResponse,
  Agrupamento,
  AnaliseLote,
  Conciliacao,
  ItemConciliado,
  AdicionarCadastrosResposta,
  Consolidacao,
  ConsolidadoPagina,
  CadastroHistorico,
  CadastrosPagina,
  CadastrosResumo,
  EntidadeCadastro,
  EnviarLakeResposta,
  FiltrosCadastro,
  MudancasPagina,
  Cenario,
  ItensDinheiro,
  ExplicacaoDiferenca,
  RaioXResponse,
  RegimeRaioX,
  RegraNaExecucao,
  Orientacao,
  SankeyLayout,
  MigrateFlowResponse,
  RunManifest,
  SpedAlert,
  SpedFileSummary,
  SpedRegistroOpcao,
  SpedRecordDetail,
  SpedSearchResult,
  SpedTreePage,
  SpedUploadResponse,
  LakeCatalogResponse,
  LakeTableInfo,
  LegalRulePack,
  RunFlowResponse,
  RunLakeQueryResponse,
  SavedQuery,
  UploadBatchResponse,
} from '../types/fiscow';

// Token de sessão da API local (Spec 0001, H2): obtido uma vez e enviado em toda chamada.
const TOKEN_HEADER = 'X-Fiscow-Token';
let sessionTokenPromise: Promise<string> | null = null;

function getSessionToken(): Promise<string> {
  if (!sessionTokenPromise) {
    sessionTokenPromise = fetch('/api/session')
      .then(async (res) => {
        if (!res.ok) throw new Error('Não foi possível iniciar a sessão local do Fiscow.');
        const body = (await res.json()) as { token: string };
        return body.token;
      })
      .catch((err: unknown) => {
        sessionTokenPromise = null;
        throw err;
      });
  }
  return sessionTokenPromise;
}

async function authFetch(url: string, init?: RequestInit): Promise<Response> {
  const headers = new Headers(init?.headers ?? {});
  headers.set(TOKEN_HEADER, await getSessionToken());
  const response = await fetch(url, { ...init, headers });
  if (response.status !== 401) return response;
  // Backend reiniciado (novo token): renova e tenta uma única vez.
  sessionTokenPromise = null;
  headers.set(TOKEN_HEADER, await getSessionToken());
  return fetch(url, { ...init, headers });
}

function filtrosQuery(f: FiltrosCadastro): string {
  const q = new URLSearchParams();
  if (f.busca) q.set('busca', f.busca);
  if (f.cnpj_estab) q.set('cnpj_estab', f.cnpj_estab);
  if (f.tipo_item) q.set('tipo_item', f.tipo_item);
  if (f.so_mudancas) q.set('so_mudancas', 'true');
  if (f.revelar) q.set('revelar', 'true');
  return q.toString();
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers ?? {});
  if (!headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
  const response = await authFetch(url, { ...init, headers });

  if (!response.ok) {
    let detail = `Erro HTTP ${response.status}`;
    try {
      const errBody = (await response.json()) as { detail?: string };
      if (errBody.detail) detail = errBody.detail;
    } catch {
      // mantém mensagem padrão
    }
    throw new Error(detail);
  }

  return (await response.json()) as T;
}

export const fiscowApi = {
  getDefaultBrandConfig: () => requestJson<BrandConfigFile>('/api/brand/default'),

  getDefaultFlow: () => requestJson<GraphDefinition>('/api/flows/default'),

  /** O estúdio terminou de carregar (troca a tela de inicialização do desktop pela janela). */
  appReady: () => requestJson<{ ok: boolean }>('/api/app/ready', { method: 'POST' }),

  getRulePacks: () => requestJson<LegalRulePack[]>('/api/rules-packs'),

  inspectSourceDir: (sourceDir: string) =>
    requestJson<DirectoryInspectResponse>(
      `/api/sources/inspect?source_dir=${encodeURIComponent(sourceDir)}`,
    ),

  uploadNfeXmls: async (files: FileList | File[]): Promise<UploadBatchResponse> => {
    const form = new FormData();
    Array.from(files).forEach((file) => {
      form.append('files', file, file.name);
    });
    const response = await authFetch('/api/uploads/nfe', {
      method: 'POST',
      body: form,
    });
    if (!response.ok) {
      let detail = `Erro HTTP ${response.status}`;
      try {
        const errBody = (await response.json()) as { detail?: string };
        if (errBody.detail) detail = errBody.detail;
      } catch {
        // mantém padrão
      }
      throw new Error(detail);
    }
    return (await response.json()) as UploadBatchResponse;
  },

  runFlow: (graph: GraphDefinition, brandTheme: BrandTheme, lakeDir?: string) =>
    requestJson<RunFlowResponse>('/api/flows/run', {
      method: 'POST',
      body: JSON.stringify({ graph: withSchemaVersion(graph), brand_theme: brandTheme, lake_dir: lakeDir?.trim() || null }),
    }),

  /** Converte um .fiscow.json antigo para o formato atual e diz o que mudou (Spec 0016). */
  migrateFlow: (raw: unknown) =>
    requestJson<MigrateFlowResponse>('/api/flows/migrate', {
      method: 'POST',
      body: JSON.stringify(raw),
    }),

  // --- Raio-X do imposto (Spec 0017) ---
  analisarLote: (sourceDir: string) =>
    requestJson<AnaliseLote>('/api/raiox/analisar', {
      method: 'POST',
      body: JSON.stringify({ source_dir: sourceDir }),
    }),

  executarRaioX: (sourceDir: string, cnpj: string, regime: RegimeRaioX, razaoSocial = '') =>
    requestJson<RaioXResponse>('/api/raiox', {
      method: 'POST',
      body: JSON.stringify({ source_dir: sourceDir, cnpj, regime, razao_social: razaoSocial }),
    }),

  getDinheiro: (runId: string, agrupamento: Agrupamento, cenario: Cenario, filtros: string) =>
    requestJson<SankeyLayout>(
      `/api/runs/${encodeURIComponent(runId)}/dinheiro?agrupamento=${agrupamento}&cenario=${cenario}&filtros=${encodeURIComponent(filtros)}`,
    ),

  getDinheiroItens: (runId: string, no: string, filtros: string) =>
    requestJson<ItensDinheiro>(
      `/api/runs/${encodeURIComponent(runId)}/dinheiro/itens?no=${encodeURIComponent(no)}&filtros=${encodeURIComponent(filtros)}`,
    ),

  getDinheiroPorque: (runId: string, no: string, filtros: string) =>
    requestJson<ExplicacaoDiferenca[]>(
      `/api/runs/${encodeURIComponent(runId)}/dinheiro/porque?no=${encodeURIComponent(no)}&filtros=${encodeURIComponent(filtros)}`,
    ),

  getConciliacao: (runId: string) =>
    requestJson<Conciliacao>(`/api/runs/${encodeURIComponent(runId)}/conciliacao`),

  getConciliacaoItens: (runId: string, chave: string, tipo: string) =>
    requestJson<ItemConciliado[]>(
      `/api/runs/${encodeURIComponent(runId)}/conciliacao/itens?chave=${encodeURIComponent(chave)}&tipo=${encodeURIComponent(tipo)}`,
    ),

  getOrientacoes: () => requestJson<Orientacao[]>('/api/raiox/orientacoes'),

  getRegraNaExecucao: (runId: string, packId: string, ruleId: string) =>
    requestJson<RegraNaExecucao>(
      `/api/runs/${encodeURIComponent(runId)}/regras/${encodeURIComponent(packId)}/${encodeURIComponent(ruleId)}`,
    ),

  getRunManifest: (runId: string) =>
    requestJson<RunManifest>(`/api/runs/${encodeURIComponent(runId)}/manifest`),

  getTableRoute: (tableName: string, lakeDir?: string) =>
    requestJson<RotaTratamento>(
      `/api/lake/tables/${encodeURIComponent(tableName)}/rota${
        lakeDir && lakeDir.trim() ? `?lake_dir=${encodeURIComponent(lakeDir.trim())}` : ''
      }`,
    ),

  // ── Guias SPED ──
  getGuias: () => requestJson<GuiaResumo[]>('/api/guias'),

  /** Consulta o Portal SPED (só quando o usuário pede). */
  checkGuiaUpdates: () => requestJson<GuiaAtualizacao[]>('/api/guias/atualizacoes'),

  startGuiaUpdate: (speds: SpedKind[]) =>
    requestJson<GuiaUpdateJob>('/api/guias/atualizacoes', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ speds }),
    }),

  getGuiaUpdateJob: (jobId: string) =>
    requestJson<GuiaUpdateJob>(`/api/guias/atualizacoes/${encodeURIComponent(jobId)}`),

  restoreGuiaBundled: (sped: SpedKind) =>
    requestJson<{ restaurado: boolean }>(`/api/guias/${sped}/atualizacao`, { method: 'DELETE' }),

  getGuiaRegistros: (sped: SpedKind, q = '') =>
    requestJson<GuiaRegistroResumo[]>(`/api/guias/${sped}/registros?q=${encodeURIComponent(q)}`),

  getGuiaRegistro: (sped: SpedKind, codigo: string) =>
    requestJson<GuiaRegistro>(`/api/guias/${sped}/registros/${encodeURIComponent(codigo)}`),

  getGuiaRegras: (sped: SpedKind) => requestJson<GuiaRegra[]>(`/api/guias/${sped}/regras`),

  saveGuiaRegras: (sped: SpedKind, edicoes: Record<string, RegraEdicao>) =>
    requestJson<GuiaRegra[]>(`/api/guias/${sped}/regras`, {
      method: 'PUT',
      body: JSON.stringify({ edicoes }),
    }),

  restoreGuiaRegras: (sped: SpedKind) =>
    requestJson<{ restaurado: boolean }>(`/api/guias/${sped}/regras`, { method: 'DELETE' }),

  saveRulePack: (pack: LegalRulePack) =>
    requestJson<LegalRulePack>(`/api/rules-packs/${encodeURIComponent(pack.pack_id)}`, {
      method: 'PUT',
      body: JSON.stringify(pack),
    }),

  restoreRulePack: (packId: string) =>
    requestJson<{ restaurado: boolean }>(`/api/rules-packs/${encodeURIComponent(packId)}`, {
      method: 'DELETE',
    }),

  inspectNodeRecords: (
    runId: string,
    nodeId: string,
    kind: 'approved' | 'excluded',
    limit = 100,
    offset = 0,
    revealPersonal = false,
  ) =>
    requestJson<AuditInspectionPage>(
      `/api/runs/${encodeURIComponent(runId)}/nodes/${encodeURIComponent(nodeId)}/records?kind=${kind}&limit=${limit}&offset=${offset}&reveal_personal=${revealPersonal}`,
    ),

  getLineage: (runId: string, key: Record<string, string | number>) => {
    const params = new URLSearchParams(
      Object.entries(key).map(([k, v]) => [k, String(v)] as [string, string]),
    );
    return requestJson<LineageResponse>(
      `/api/runs/${encodeURIComponent(runId)}/lineage?${params.toString()}`,
    );
  },

  getExclusionReasons: (runId: string, nodeId: string) =>
    requestJson<ExclusionReason[]>(
      `/api/runs/${encodeURIComponent(runId)}/nodes/${encodeURIComponent(nodeId)}/exclusion-reasons`,
    ),

  // ── Explorador SPED ──
  uploadSped: async (file: File): Promise<SpedUploadResponse> => {
    const form = new FormData();
    form.append('file', file, file.name);
    const response = await authFetch('/api/uploads/sped', { method: 'POST', body: form });
    if (!response.ok) {
      let detail = `Erro HTTP ${response.status}`;
      try {
        const errBody = (await response.json()) as { detail?: string };
        if (errBody.detail) detail = errBody.detail;
      } catch {
        // mantém padrão
      }
      throw new Error(detail);
    }
    return (await response.json()) as SpedUploadResponse;
  },

  // --- Cadastros SPED consolidados (0.3.1, Spec 0018) ---
  getCadastros: () => requestJson<CadastrosResumo>('/api/cadastros'),

  adicionarCadastros: (body: { fontes?: string[]; pasta?: string; exemplo?: boolean }) =>
    requestJson<AdicionarCadastrosResposta>('/api/cadastros/arquivos', {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  removerArquivoCadastro: (sha: string) =>
    requestJson<CadastrosResumo>(`/api/cadastros/arquivos/${encodeURIComponent(sha)}`, { method: 'DELETE' }),

  enviarCadastrosParaLake: (lakeDir?: string) =>
    requestJson<EnviarLakeResposta>('/api/cadastros/lake', {
      method: 'POST',
      body: JSON.stringify({ lake_dir: lakeDir ?? null }),
    }),

  limparCadastros: () => requestJson<CadastrosResumo>('/api/cadastros', { method: 'DELETE' }),

  listarCadastros: (entidade: EntidadeCadastro, filtros: FiltrosCadastro, offset = 0, limit = 100) =>
    requestJson<CadastrosPagina>(
      `/api/cadastros/${entidade}?${filtrosQuery(filtros)}&offset=${offset}&limit=${limit}`,
    ),

  historicoCadastro: (entidade: EntidadeCadastro, chave: string, revelar = false) =>
    requestJson<CadastroHistorico>(
      `/api/cadastros/${entidade}/historico?chave=${encodeURIComponent(chave)}&revelar=${revelar}`,
    ),

  mudancasCadastros: (
    f: { entidade?: EntidadeCadastro | ''; cnpj_estab?: string; natureza?: '' | 'mudanca' | 'divergencia'; so_fiscais?: boolean; revelar?: boolean },
    offset = 0,
    limit = 500,
  ) => {
    const q = new URLSearchParams({ offset: String(offset), limit: String(limit) });
    if (f.entidade) q.set('entidade', f.entidade);
    if (f.cnpj_estab) q.set('cnpj_estab', f.cnpj_estab);
    if (f.natureza) q.set('natureza', f.natureza);
    if (f.so_fiscais) q.set('so_fiscais', 'true');
    if (f.revelar) q.set('revelar', 'true');
    return requestJson<MudancasPagina>(`/api/cadastros/mudancas?${q.toString()}`);
  },

  exportarCadastrosCsv: async (entidade: EntidadeCadastro, filtros: FiltrosCadastro): Promise<string> => {
    const response = await authFetch(`/api/cadastros/${entidade}/csv?${filtrosQuery(filtros)}`);
    if (!response.ok) throw new Error(`Erro HTTP ${response.status}`);
    return response.text();
  },

  /** Junta os registros escolhidos numa tabela única (0.3.8); lista vazia desfaz. */
  consolidarCadastros: (registros: string[]) =>
    requestJson<Consolidacao | null>('/api/cadastros/consolidar', {
      method: 'POST',
      body: JSON.stringify({ registros }),
    }),

  /** Uma página da tabela consolidada (busca em todas as colunas; filtro por Base). */
  listarConsolidado: (busca = '', base = '', offset = 0, limit = 100, revelar = false) =>
    requestJson<ConsolidadoPagina>(
      `/api/cadastros/consolidado?${new URLSearchParams({
        busca,
        base,
        offset: String(offset),
        limit: String(limit),
        revelar: String(revelar),
      }).toString()}`,
    ),

  exportarConsolidadoCsv: async (revelar = false): Promise<string> => {
    const response = await authFetch(`/api/cadastros/consolidado/csv?revelar=${revelar}`);
    if (!response.ok) throw new Error(`Erro HTTP ${response.status}`);
    return response.text();
  },

  /** Registros que a caixinha do SPED sabe ler, pelo leiaute da escrituração (0.3.3). */
  getRegistrosDoLeiaute: (kind: 'efd_icms_ipi' | 'efd_contribuicoes') =>
    requestJson<SpedRegistroOpcao[]>(`/api/sped/layouts/${kind}/registros`),

  openSped: (sourcePath: string) =>
    requestJson<SpedFileSummary>('/api/sped/open', {
      method: 'POST',
      body: JSON.stringify({ source_path: sourcePath }),
    }),

  getSpedChildren: (spedId: string, parent: number | null, offset = 0, limit = 200) =>
    requestJson<SpedTreePage>(
      `/api/sped/${encodeURIComponent(spedId)}/nodes?offset=${offset}&limit=${limit}${
        parent === null ? '' : `&parent=${parent}`
      }`,
    ),

  getSpedRecord: (spedId: string, linha: number, revealPersonal = false) =>
    requestJson<SpedRecordDetail>(
      `/api/sped/${encodeURIComponent(spedId)}/records/${linha}?reveal_personal=${revealPersonal}`,
    ),

  getSpedAlerts: (spedId: string) =>
    requestJson<SpedAlert[]>(`/api/sped/${encodeURIComponent(spedId)}/alerts`),

  searchSped: (spedId: string, query: string) =>
    requestJson<SpedSearchResult>(
      `/api/sped/${encodeURIComponent(spedId)}/search?q=${encodeURIComponent(query)}`,
    ),

  deleteRunData: (runId: string) =>
    requestJson<{ runs_removed: number; upload_batches_removed: number }>(
      `/api/runs/${encodeURIComponent(runId)}`,
      { method: 'DELETE' },
    ),

  compileDossierWithTheme: (runId: string, brandTheme: BrandTheme, title?: string, secoes?: string[] | null) =>
    requestJson<DossierResult>(`/api/runs/${encodeURIComponent(runId)}/dossier`, {
      method: 'POST',
      body: JSON.stringify({ brand_theme: brandTheme, title, secoes: secoes ?? null }),
    }),

  getDossierSections: () => requestJson<DossierSection[]>('/api/dossier/secoes'),

  // ── Ferramentas do Estúdio (Spec 0009) ──
  /** Colunas que chegaram à ferramenta na última execução. */
  getInputSchemaFromRun: (runId: string, nodeId: string, parents: string[]) =>
    requestJson<InputSchema>(
      `/api/runs/${encodeURIComponent(runId)}/nodes/${encodeURIComponent(nodeId)}/input-schema?parents=${encodeURIComponent(parents.join(','))}`,
    ),

  /** Executa só as etapas anteriores (pasta temporária) e devolve as colunas que chegam. */
  previewInputSchema: (graph: GraphDefinition, nodeId: string) =>
    requestJson<InputSchema>('/api/tools/input-schema', {
      method: 'POST',
      body: JSON.stringify({ graph: withSchemaVersion(graph), node_id: nodeId }),
    }),

  validateTool: (nodeType: string, config: Record<string, unknown>, colunas: ColumnInfo[]) =>
    requestJson<{ erros: string[] }>('/api/tools/validate', {
      method: 'POST',
      body: JSON.stringify({ node_type: nodeType, config, colunas }),
    }),

  getFormulaFunctions: () => requestJson<FormulaFunction[]>('/api/tools/formula/funcoes'),

  /** Conecta (somente leitura) a um banco SQLite e lista as tabelas. */
  inspectSqlite: (path: string) =>
    requestJson<SqliteInspectResponse>('/api/database/sqlite/inspect', {
      method: 'POST',
      body: JSON.stringify({ path }),
    }),

  /** Arquivo ou pasta Parquet: arquivos, linhas e colunas, só pelos metadados (Spec 0024). */
  inspectParquet: (path: string) =>
    requestJson<ParquetConjunto>('/api/parquet/inspect', {
      method: 'POST',
      body: JSON.stringify({ path }),
    }),

  /** Arquivo ou pasta CSV: arquivos, linhas, colunas, separador e codificação (Spec 0024). */
  inspectCsv: (path: string, separador = 'auto', codificacao = 'auto') =>
    requestJson<CsvConjunto>('/api/csv/inspect', {
      method: 'POST',
      body: JSON.stringify({ path, separador, codificacao }),
    }),

  /** Entradas Parquet de uma pasta ou de arquivos escolhidos (várias caixas de uma vez). */
  listarParquet: (origem: { pasta?: string; arquivos?: string[] }) =>
    requestJson<ParquetListagem>('/api/parquet/listar', {
      method: 'POST',
      body: JSON.stringify(origem),
    }),

  /** Dossiê em PDF, impresso no próprio computador (Edge, sem rede). */
  downloadDossierPdf: async (
    runId: string,
    brandTheme: BrandTheme,
    title?: string,
    secoes?: string[] | null,
  ): Promise<Blob> => {
    const response = await authFetch(`/api/runs/${encodeURIComponent(runId)}/dossier/pdf`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ brand_theme: brandTheme, title, secoes: secoes ?? null }),
    });
    if (!response.ok) {
      let detail = `Erro HTTP ${response.status}`;
      try {
        const errBody = (await response.json()) as { detail?: string };
        if (errBody.detail) detail = errBody.detail;
      } catch {
        // mantém mensagem padrão
      }
      throw new Error(detail);
    }
    return response.blob();
  },

  getLakeCatalog: (lakeDir?: string) =>
    requestJson<LakeCatalogResponse>(
      lakeDir && lakeDir.trim()
        ? `/api/lake/catalog?lake_dir=${encodeURIComponent(lakeDir.trim())}`
        : '/api/lake/catalog',
    ),

  publishTableToLake: (payload: {
    run_id: string;
    node_id: string;
    kind: 'approved' | 'excluded';
    table_name: string;
    empresa_ref?: string;
    descricao?: string;
    lake_dir?: string;
  }) =>
    requestJson<LakeTableInfo>('/api/lake/tables/publish', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  deleteLakeTable: (tableName: string, lakeDir?: string) =>
    requestJson<{ deleted: boolean }>(
      `/api/lake/tables/${encodeURIComponent(tableName)}${
        lakeDir && lakeDir.trim() ? `?lake_dir=${encodeURIComponent(lakeDir.trim())}` : ''
      }`,
      { method: 'DELETE' },
    ),

  saveLakeQuery: (payload: {
    query_id?: string;
    titulo: string;
    descricao?: string;
    autor?: string;
    empresa_ref?: string;
    sql: string;
    tags?: string[];
    lake_dir?: string;
  }) =>
    requestJson<SavedQuery>('/api/lake/queries', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  deleteLakeQuery: (queryId: string, lakeDir?: string) =>
    requestJson<{ deleted: boolean }>(
      `/api/lake/queries/${encodeURIComponent(queryId)}${
        lakeDir && lakeDir.trim() ? `?lake_dir=${encodeURIComponent(lakeDir.trim())}` : ''
      }`,
      { method: 'DELETE' },
    ),

  runLakeQuery: (sql: string, lakeDir?: string, limit = 200) =>
    requestJson<RunLakeQueryResponse>('/api/lake/queries/run', {
      method: 'POST',
      body: JSON.stringify({ sql, lake_dir: lakeDir?.trim() || null, limit }),
    }),

  detectProfileFromXmls: (sourceDir: string) =>
    requestJson<DetectProfileResponse>('/api/profile/detect', {
      method: 'POST',
      body: JSON.stringify({ source_dir: sourceDir }),
    }),

  exportNodeCsvText: async (
    runId: string,
    nodeId: string,
    kind: 'approved' | 'excluded' = 'approved',
    delimiter = ';',
    revealPersonal = false,
  ): Promise<string> => {
    const res = await authFetch(
      `/api/runs/${encodeURIComponent(runId)}/nodes/${encodeURIComponent(nodeId)}/export-csv?kind=${kind}&delimiter=${encodeURIComponent(delimiter)}&reveal_personal=${revealPersonal}`,
    );
    if (!res.ok) throw new Error(`Erro ao exportar CSV (HTTP ${res.status})`);
    return res.text();
  },
};
