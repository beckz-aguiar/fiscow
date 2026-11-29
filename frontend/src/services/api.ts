import type {
  AuditInspectionPage,
  BrandConfigFile,
  BrandTheme,
  DetectProfileResponse,
  DirectoryInspectResponse,
  DossierResult,
  GraphDefinition,
  LakeCatalogResponse,
  LakeTableInfo,
  LegalRulePack,
  RunFlowResponse,
  RunLakeQueryResponse,
  SavedQuery,
  UploadBatchResponse,
} from '../types/fiscow';

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
    ...init,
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

  return (await response.json()) as T;
}

export const fiscowApi = {
  getDefaultBrandConfig: () => requestJson<BrandConfigFile>('/api/brand/default'),

  getDefaultFlow: () => requestJson<GraphDefinition>('/api/flows/default'),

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
    const response = await fetch('/api/uploads/nfe', {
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

  runFlow: (graph: GraphDefinition, brandTheme: BrandTheme) =>
    requestJson<RunFlowResponse>('/api/flows/run', {
      method: 'POST',
      body: JSON.stringify({ graph, brand_theme: brandTheme }),
    }),

  inspectNodeRecords: (
    runId: string,
    nodeId: string,
    kind: 'approved' | 'excluded',
    limit = 100,
    offset = 0,
  ) =>
    requestJson<AuditInspectionPage>(
      `/api/runs/${encodeURIComponent(runId)}/nodes/${encodeURIComponent(nodeId)}/records?kind=${kind}&limit=${limit}&offset=${offset}`,
    ),

  compileDossierWithTheme: (runId: string, brandTheme: BrandTheme, title?: string) =>
    requestJson<DossierResult>(`/api/runs/${encodeURIComponent(runId)}/dossier`, {
      method: 'POST',
      body: JSON.stringify({ brand_theme: brandTheme, title }),
    }),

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
  ): Promise<string> => {
    const res = await fetch(
      `/api/runs/${encodeURIComponent(runId)}/nodes/${encodeURIComponent(nodeId)}/export-csv?kind=${kind}&delimiter=${encodeURIComponent(delimiter)}`,
    );
    if (!res.ok) throw new Error(`Erro ao exportar CSV (HTTP ${res.status})`);
    return res.text();
  },
};
