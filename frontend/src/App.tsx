import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  Database,
  Download,
  FilePlus2,
  FileText,
  FolderOpen,
  Moon,
  Play,
  Sparkles,
  Sun,
} from 'lucide-react';
import { FlowCanvas } from './components/Canvas/FlowCanvas';
import { NodePalette } from './components/Canvas/NodePalette';
import {
  CompanyProfileModal,
  SECTOR_OPTIONS,
} from './components/CompanyProfile/CompanyProfileModal';
import { DataLakeModal } from './components/DataLake/DataLakeModal';
import { DossierModal } from './components/DossierModal/DossierModal';
import { DataPreviewDrawer } from './components/Inspector/DataPreviewDrawer';
import { NodeConfigPanel } from './components/Inspector/NodeConfigPanel';
import { fiscowApi } from './services/api';
import { useTheme } from './theme/ThemeProvider';
import type {
  CompanyProfile,
  DossierResult,
  GraphDefinition,
  LegalRulePack,
  NodeDefinition,
  NodeExecutionSummary,
  NodeType,
} from './types/fiscow';

const LAKE_DIR_STORAGE_KEY = 'fiscow.lake_dir.v1';

const DEFAULT_COMPANY_PROFILE: CompanyProfile = {
  razao_social: '',
  cnpj: '',
  uf_sede: 'SP',
  ramo_atividade: 'industria',
  regime_tributario: 'lucro_real',
  caracteristicas: ['usa_materiais_intermediarios', 'opera_interestadual', 'possui_frete_insumos'],
};

function createNodeTemplate(type: NodeType, index: number, x: number, y: number): NodeDefinition {
  const id = `${type}_${Date.now().toString(36)}_${index}`;
  if (type === 'ingest_nfe_xml') {
    return {
      id,
      type,
      label: `Importar XML ${index}`,
      descricao_simples: 'Ingestão de XMLs de NF-e com check-up automático de Data Quality.',
      base_legal: { dispositivo_legal: 'Ajuste SINIEF nº 07/2005 (NF-e)' },
      config: { source_dir: 'fixtures/nfe' },
      position: { x, y },
    };
  }
  if (type === 'audit_filter') {
    return {
      id,
      type,
      label: `Filtro Auditável ${index}`,
      descricao_simples: 'Separa registros aprovados e grava os descartados na Trilha de Exclusões.',
      base_legal: { dispositivo_legal: '' },
      config: {
        conditions: [
          {
            campo: 'status_nfe',
            operador: 'eq',
            valor: 'AUTORIZADA',
            motivo_exclusao: 'NF-e não autorizada na SEFAZ',
          },
        ],
      },
      position: { x, y },
    };
  }
  if (type === 'legal_rule_apply') {
    return {
      id,
      type,
      label: `Regra Fiscal ${index}`,
      descricao_simples: 'Aplica pacote declarativo YAML para conferência de alíquotas e créditos.',
      base_legal: { dispositivo_legal: 'Pacote YAML versionado' },
      config: { rule_pack: 'exemplo_revisao_icms' },
      position: { x, y },
    };
  }
  if (type === 'group_aggregate') {
    return {
      id,
      type,
      label: `Agrupar ${index}`,
      descricao_simples: 'Agrupa e totaliza valores fiscais por CFOP, UF, NCM ou situação.',
      base_legal: { dispositivo_legal: '' },
      config: { group_by: ['cfop', 'uf_dest'] },
      position: { x, y },
    };
  }
  if (type === 'sql_transform') {
    return {
      id,
      type,
      label: `Consulta SQL ${index}`,
      descricao_simples: 'Transforma os dados da etapa anterior com consulta SQL DuckDB.',
      base_legal: { dispositivo_legal: '' },
      config: {
        sql: 'SELECT cfop, uf_dest, COUNT(*) AS itens, ROUND(SUM(v_icms), 2) AS total_icms FROM input GROUP BY cfop, uf_dest ORDER BY cfop',
      },
      position: { x, y },
    };
  }
  if (type === 'export_csv') {
    return {
      id,
      type,
      label: `Exportar CSV ${index}`,
      descricao_simples: 'Prepara planilha CSV compatível com Excel em Português.',
      base_legal: { dispositivo_legal: '' },
      config: { filename: 'revisao_fiscal.csv', delimiter: ';' },
      position: { x, y },
    };
  }
  if (type === 'dossier_export') {
    return {
      id,
      type,
      label: `Dossiê ${index}`,
      descricao_simples: 'Compila a memória de cálculo e trilha de auditoria em HTML e Markdown.',
      base_legal: { dispositivo_legal: 'CTN art. 195 — Memória de cálculo auditável' },
      config: { title: 'Dossiê de Revisão Fiscal' },
      position: { x, y },
    };
  }
  return {
    id,
    type: 'note',
    label: 'Anotação',
    descricao_simples: 'Escreva aqui observações sobre a regra tributária ou premissas do lote.',
    base_legal: { dispositivo_legal: '' },
    config: {},
    position: { x, y },
  };
}

export const App: React.FC = () => {
  const { theme, isDark, toggleColorMode } = useTheme();
  const [graph, setGraph] = useState<GraphDefinition | null>(null);
  const [rulePacks, setRulePacks] = useState<LegalRulePack[]>([]);
  const [runId, setRunId] = useState<string | null>(null);
  const [summaries, setSummaries] = useState<Record<string, NodeExecutionSummary>>({});
  const [dossier, setDossier] = useState<DossierResult | null>(null);

  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [dataDrawerOpen, setDataDrawerOpen] = useState(false);
  const [dossierModalOpen, setDossierModalOpen] = useState(false);
  const [companyModalOpen, setCompanyModalOpen] = useState(false);
  const [lakeModalOpen, setLakeModalOpen] = useState(false);

  const [lakeDir, setLakeDir] = useState<string>(() => {
    try {
      return window.localStorage.getItem(LAKE_DIR_STORAGE_KEY) ?? '';
    } catch {
      return '';
    }
  });

  const [loadingFlow, setLoadingFlow] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusNotice, setStatusNotice] = useState<string | null>(null);

  const flowFileInputRef = useRef<HTMLInputElement | null>(null);

  const handleChangeLakeDir = useCallback((nextDir: string) => {
    setLakeDir(nextDir);
    try {
      window.localStorage.setItem(LAKE_DIR_STORAGE_KEY, nextDir);
    } catch {
      // ignora erro de armazenamento
    }
  }, []);

  const loadExampleFlow = useCallback(async () => {
    setLoadingFlow(true);
    setError(null);
    try {
      const [defaultGraph, packs] = await Promise.all([
        fiscowApi.getDefaultFlow(),
        fiscowApi.getRulePacks(),
      ]);
      setGraph({
        ...defaultGraph,
        company_profile: defaultGraph.company_profile ?? DEFAULT_COMPANY_PROFILE,
      });
      setRulePacks(packs);
      setRunId(null);
      setSummaries({});
      setDossier(null);
      setSelectedNodeId(defaultGraph.nodes[0]?.id ?? null);
    } catch (err) {
      setError(
        err instanceof Error
          ? `Não foi possível conectar ao motor local (${err.message}).`
          : 'Erro ao carregar fluxo padrão.',
      );
    } finally {
      setLoadingFlow(false);
    }
  }, []);

  useEffect(() => {
    void loadExampleFlow();
  }, [loadExampleFlow]);

  const handleRunFlow = useCallback(async () => {
    if (!graph) return;
    setRunning(true);
    setError(null);
    setStatusNotice(null);
    try {
      const response = await fiscowApi.runFlow(graph, theme);
      setRunId(response.run_id);
      setSummaries(response.nodes);
      setDossier(response.dossier ?? null);
      setDataDrawerOpen(true);
      if (!selectedNodeId && response.execution_order.length > 0) {
        setSelectedNodeId(response.execution_order[0]);
      }
      setStatusNotice(`Fluxo concluído (${response.run_id})`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao executar o fluxo.');
    } finally {
      setRunning(false);
    }
  }, [graph, theme, selectedNodeId]);

  const handlePublishToLake = useCallback(
    async (nodeId: string, kind: 'approved' | 'excluded') => {
      if (!runId || !graph) return;
      const node = graph.nodes.find((n) => n.id === nodeId);
      const tableName = `${nodeId}_${kind}`;
      setError(null);
      try {
        const info = await fiscowApi.publishTableToLake({
          run_id: runId,
          node_id: nodeId,
          kind,
          table_name: tableName,
          empresa_ref: graph.company_profile?.razao_social ?? '',
          descricao: `Publicado da caixa "${node?.label ?? nodeId}" (${kind})`,
          lake_dir: lakeDir || undefined,
        });
        setStatusNotice(
          `Tabela "${info.table_name}" (${info.row_count} linhas) publicada no Data Lake!`,
        );
        setLakeModalOpen(true);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Erro ao publicar tabela no Data Lake.');
      }
    },
    [runId, graph, lakeDir],
  );

  const handleAddNode = useCallback((type: NodeType, x?: number, y?: number) => {
    setGraph((prev) => {
      if (!prev) return prev;
      const count = prev.nodes.length + 1;
      const posX = x ?? 80 + ((count - 1) % 4) * 230;
      const posY = y ?? 110 + Math.floor((count - 1) / 4) * 130;
      const newNode = createNodeTemplate(type, count, posX, posY);
      setSelectedNodeId(newNode.id);
      return {
        ...prev,
        nodes: [...prev.nodes, newNode],
      };
    });
  }, []);

  const handleNewEmptyFlow = useCallback(() => {
    const fresh: GraphDefinition = {
      graph_id: `fluxo_${Date.now().toString(36)}`,
      name: 'Novo Fluxo Fiscal',
      description: 'Fluxo criado do zero no Fiscow.',
      company_profile: { ...DEFAULT_COMPANY_PROFILE },
      nodes: [createNodeTemplate('ingest_nfe_xml', 1, 80, 130)],
      edges: [],
    };
    setGraph(fresh);
    setRunId(null);
    setSummaries({});
    setDossier(null);
    setDataDrawerOpen(false);
    setSelectedNodeId(fresh.nodes[0].id);
    setStatusNotice('Novo fluxo iniciado. Use a barra à esquerda para adicionar caixas.');
  }, []);

  const handleMoveNode = useCallback((nodeId: string, x: number, y: number) => {
    setGraph((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        nodes: prev.nodes.map((node) =>
          node.id === nodeId ? { ...node, position: { x, y } } : node,
        ),
      };
    });
  }, []);

  const handleConnectNodes = useCallback((sourceId: string, targetId: string) => {
    setGraph((prev) => {
      if (!prev) return prev;
      const alreadyExists = prev.edges.some(
        (e) => e.source === sourceId && e.target === targetId,
      );
      if (alreadyExists) return prev;
      return {
        ...prev,
        edges: [
          ...prev.edges,
          {
            id: `e_${sourceId}_${targetId}_${Date.now().toString(36)}`,
            source: sourceId,
            target: targetId,
          },
        ],
      };
    });
  }, []);

  const handleRemoveEdge = useCallback((edgeId: string) => {
    setGraph((prev) => {
      if (!prev) return prev;
      return { ...prev, edges: prev.edges.filter((e) => e.id !== edgeId) };
    });
  }, []);

  const handleRemoveNode = useCallback((nodeId: string) => {
    setGraph((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        nodes: prev.nodes.filter((n) => n.id !== nodeId),
        edges: prev.edges.filter((e) => e.source !== nodeId && e.target !== nodeId),
      };
    });
    setSelectedNodeId((curr) => (curr === nodeId ? null : curr));
  }, []);

  const handleUpdateNode = useCallback(
    (nodeId: string, updater: (prev: NodeDefinition) => NodeDefinition) => {
      setGraph((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          nodes: prev.nodes.map((n) => (n.id === nodeId ? updater(n) : n)),
        };
      });
    },
    [],
  );

  const handleSaveFlow = async () => {
    if (!graph) return;
    const content = JSON.stringify(graph, null, 2);
    const filename = `${graph.graph_id}.fiscow.json`;
    const desktopApi = window.pywebview?.api;
    if (desktopApi) {
      const res = await desktopApi.save_text_file(filename, content, 'json');
      if (res.saved && res.path) setStatusNotice(`Fluxo salvo em ${res.path}`);
      return;
    }
    const blob = new Blob([content], { type: 'application/json;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.click();
    URL.revokeObjectURL(url);
  };

  const applyLoadedFlowJson = (rawText: string) => {
    try {
      const parsed = JSON.parse(rawText) as GraphDefinition;
      if (!parsed.nodes || !parsed.edges) {
        throw new Error('Arquivo JSON inválido para fluxo Fiscow.');
      }
      setGraph({
        ...parsed,
        company_profile: parsed.company_profile ?? DEFAULT_COMPANY_PROFILE,
      });
      setRunId(null);
      setSummaries({});
      setDossier(null);
      setSelectedNodeId(parsed.nodes[0]?.id ?? null);
      setStatusNotice(`Fluxo "${parsed.name}" carregado.`);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao ler arquivo de fluxo.');
    }
  };

  const handleLoadFlow = async () => {
    const desktopApi = window.pywebview?.api;
    if (desktopApi) {
      const res = await desktopApi.open_flow_file();
      if (!res.cancelled && res.content) {
        applyLoadedFlowJson(res.content);
      }
      return;
    }
    flowFileInputRef.current?.click();
  };

  const selectedNode = graph?.nodes.find((n) => n.id === selectedNodeId) ?? null;
  const activeProfile = graph?.company_profile ?? DEFAULT_COMPANY_PROFILE;
  const activeSectorMeta =
    SECTOR_OPTIONS.find((s) => s.value === activeProfile.ramo_atividade) ?? SECTOR_OPTIONS[0];
  const SectorIcon = activeSectorMeta.icon;
  const firstXmlNode = graph?.nodes.find((n) => n.type === 'ingest_nfe_xml');
  const activeXmlSourceDir = String(firstXmlNode?.config.source_dir ?? 'fixtures/nfe');

  return (
    <div className="flex h-screen flex-col bg-brand-background text-brand-text">
      {/* Barra Superior Compacta */}
      <header className="flex h-12 shrink-0 items-center justify-between gap-2 border-b border-brand-border bg-brand-surface px-3">
        <div className="flex min-w-0 items-center gap-2.5">
          <div className="flex items-center gap-2">
            <img
              src={theme.logoCompactUrl}
              alt={theme.logoAlt}
              className="h-7 w-7 shrink-0 object-contain"
            />
            <span className="text-[15px] font-extrabold lowercase tracking-tight text-brand-secondary">
              {theme.appName}
            </span>
          </div>

          <span className="h-4 w-px bg-brand-border" />

          {graph && (
            <input
              type="text"
              value={graph.name}
              onChange={(e) =>
                setGraph((prev) => (prev ? { ...prev, name: e.target.value } : prev))
              }
              aria-label="Nome do fluxo atual"
              className="min-w-[140px] max-w-[260px] truncate rounded bg-transparent px-1.5 py-0.5 text-xs font-semibold text-brand-text hover:bg-brand-background focus:bg-brand-background focus:outline-none"
            />
          )}

          {statusNotice && (
            <span className="hidden truncate rounded-full border border-brand-border bg-brand-background px-2.5 py-0.5 text-[11px] text-brand-muted 2xl:inline-block">
              {statusNotice}
            </span>
          )}
        </div>

        <div className="flex shrink-0 items-center gap-1.5">
          <button
            type="button"
            onClick={toggleColorMode}
            title={isDark ? 'Alternar para Modo Claro' : 'Alternar para Modo Escuro'}
            className="rounded-lg border border-brand-border bg-brand-background p-1.5 text-brand-muted transition hover:border-brand-primary hover:text-brand-secondary"
          >
            {isDark ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
          </button>

          <button
            type="button"
            onClick={() => setCompanyModalOpen(true)}
            title="Configurar ramo, regime e características da empresa auditada"
            className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border bg-brand-background px-2.5 py-1.5 text-xs font-semibold text-brand-secondary transition hover:border-brand-primary"
          >
            <SectorIcon className="h-3.5 w-3.5 text-brand-primary" />
            <span className="hidden lg:inline">{activeSectorMeta.shortLabel}</span>
          </button>

          <button
            type="button"
            onClick={() => setLakeModalOpen(true)}
            title="Abrir Data Lake Parquet e biblioteca de consultas SQL compartilháveis"
            className="inline-flex items-center gap-1 rounded-lg border border-brand-border bg-brand-background px-2.5 py-1.5 text-xs font-semibold text-brand-secondary transition hover:border-brand-primary"
          >
            <Database className="h-3.5 w-3.5 text-brand-primary" />
            <span className="hidden md:inline">Data Lake</span>
          </button>

          <button
            type="button"
            onClick={handleNewEmptyFlow}
            title="Criar novo fluxo em branco"
            className="inline-flex items-center gap-1 rounded-lg border border-brand-border bg-brand-background px-2 py-1.5 text-xs font-semibold text-brand-secondary transition hover:border-brand-primary"
          >
            <FilePlus2 className="h-3.5 w-3.5 text-brand-muted" />
            <span className="hidden xl:inline">Novo</span>
          </button>

          <button
            type="button"
            onClick={() => void loadExampleFlow()}
            title="Carregar fluxo didático de exemplo (5 XMLs)"
            className="inline-flex items-center gap-1 rounded-lg border border-brand-border bg-brand-background px-2 py-1.5 text-xs font-semibold text-brand-secondary transition hover:border-brand-primary"
          >
            <Sparkles className="h-3.5 w-3.5 text-brand-primary" />
            <span className="hidden xl:inline">Exemplo</span>
          </button>

          <button
            type="button"
            onClick={() => void handleRunFlow()}
            disabled={running || !graph}
            className="inline-flex items-center gap-1.5 rounded-lg bg-brand-primary px-3.5 py-1.5 text-xs font-bold text-brand-background shadow-sm transition hover:opacity-95 disabled:opacity-45"
          >
            <Play className="h-3.5 w-3.5 fill-current" />
            {running ? 'Executando...' : 'Executar fluxo'}
          </button>

          <button
            type="button"
            onClick={() => void handleSaveFlow()}
            disabled={!graph}
            title="Salvar fluxo (.fiscow.json)"
            className="inline-flex items-center gap-1 rounded-lg border border-brand-border bg-brand-background px-2 py-1.5 text-xs font-semibold text-brand-secondary transition hover:border-brand-primary disabled:opacity-40"
          >
            <Download className="h-3.5 w-3.5 text-brand-muted" />
            <span className="hidden xl:inline">Salvar</span>
          </button>

          <button
            type="button"
            onClick={() => void handleLoadFlow()}
            title="Carregar fluxo (.fiscow.json)"
            className="inline-flex items-center gap-1 rounded-lg border border-brand-border bg-brand-background px-2 py-1.5 text-xs font-semibold text-brand-secondary transition hover:border-brand-primary"
          >
            <FolderOpen className="h-3.5 w-3.5 text-brand-muted" />
            <span className="hidden xl:inline">Carregar</span>
          </button>
          <input
            ref={flowFileInputRef}
            type="file"
            accept=".json,.fiscow.json,application/json"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) void file.text().then(applyLoadedFlowJson);
              e.target.value = '';
            }}
            className="hidden"
          />

          <button
            type="button"
            onClick={() => setDossierModalOpen(true)}
            disabled={!dossier}
            className="inline-flex items-center gap-1 rounded-lg border border-brand-primary/50 bg-brand-background px-2.5 py-1.5 text-xs font-semibold text-brand-primary transition hover:bg-brand-primary hover:text-brand-background disabled:opacity-35"
          >
            <FileText className="h-3.5 w-3.5" />
            <span>Dossiê</span>
          </button>
        </div>
      </header>

      {error && (
        <div className="shrink-0 border-b border-status-excluded/40 bg-status-excluded-bg px-4 py-1.5 text-xs font-medium text-status-excluded">
          {error}
        </div>
      )}

      {/* Corpo Principal: Paleta Esquerda + Canvas Central/Gaveta de Dados + Inspetor Direito */}
      <div className="flex min-h-0 flex-1">
        <NodePalette
          onAddNode={(type) => handleAddNode(type)}
          onToggleDataDrawer={() => setDataDrawerOpen((v) => !v)}
          dataDrawerOpen={dataDrawerOpen}
          canDeleteSelected={Boolean(selectedNodeId)}
          onDeleteSelected={() => {
            if (selectedNodeId) handleRemoveNode(selectedNodeId);
          }}
        />

        <main className="flex min-w-0 flex-1 flex-col">
          <div className="relative min-h-0 flex-1">
            {loadingFlow ? (
              <div className="flex h-full items-center justify-center text-xs text-brand-muted">
                Carregando estúdio Fiscow...
              </div>
            ) : graph ? (
              <FlowCanvas
                graph={graph}
                summaries={summaries}
                isRunning={running}
                selectedNodeId={selectedNodeId}
                onSelectNode={setSelectedNodeId}
                onDoubleClickNode={(nodeId) => {
                  setSelectedNodeId(nodeId);
                  if (runId) setDataDrawerOpen(true);
                }}
                onMoveNode={handleMoveNode}
                onConnectNodes={handleConnectNodes}
                onRemoveEdge={handleRemoveEdge}
                onRemoveNode={handleRemoveNode}
                onDropNewNode={(type, x, y) => handleAddNode(type, x, y)}
              />
            ) : null}
          </div>

          {graph && (
            <DataPreviewDrawer
              open={dataDrawerOpen}
              onToggle={() => setDataDrawerOpen((v) => !v)}
              runId={runId}
              nodes={graph.nodes}
              selectedNodeId={selectedNodeId}
              summaries={summaries}
              onSelectNode={setSelectedNodeId}
              onPublishToLake={(nid, kind) => void handlePublishToLake(nid, kind)}
            />
          )}
        </main>

        {selectedNode && (
          <NodeConfigPanel
            node={selectedNode}
            runId={runId}
            summary={summaries[selectedNode.id]}
            rulePacks={rulePacks}
            hasDossier={Boolean(dossier)}
            onClose={() => setSelectedNodeId(null)}
            onUpdateNode={handleUpdateNode}
            onOpenDataForNode={(nodeId) => {
              setSelectedNodeId(nodeId);
              setDataDrawerOpen(true);
            }}
            onOpenDossier={() => setDossierModalOpen(true)}
          />
        )}
      </div>

      <CompanyProfileModal
        open={companyModalOpen}
        profile={activeProfile}
        xmlSourceDir={activeXmlSourceDir}
        onChange={(nextProfile) =>
          setGraph((prev) => (prev ? { ...prev, company_profile: nextProfile } : prev))
        }
        onClose={() => setCompanyModalOpen(false)}
      />

      <DataLakeModal
        open={lakeModalOpen}
        lakeDir={lakeDir}
        companyName={activeProfile.razao_social}
        onChangeLakeDir={handleChangeLakeDir}
        onClose={() => setLakeModalOpen(false)}
      />

      <DossierModal
        open={dossierModalOpen}
        dossier={dossier}
        onClose={() => setDossierModalOpen(false)}
      />
    </div>
  );
};

export default App;
