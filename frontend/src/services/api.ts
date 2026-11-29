import type {
  AuditInspectionPage,
  BrandConfigFile,
  BrandTheme,
  DirectoryInspectResponse,
  DossierResult,
  GraphDefinition,
  LegalRulePack,
  RunFlowResponse,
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
};
