import React, { useCallback, useEffect, useState } from 'react';
import {
  Download,
  FileText,
  Palette,
  Play,
  ShieldCheck,
} from 'lucide-react';
import { FlowCanvas } from './components/Canvas/FlowCanvas';
import { DossierModal } from './components/DossierModal/DossierModal';
import { NodeInspector } from './components/Inspector/NodeInspector';
import { ThemeDrawer } from './components/ThemeDrawer/ThemeDrawer';
import { fiscowApi } from './services/api';
import { useTheme } from './theme/ThemeProvider';
import type {
  DossierResult,
  GraphDefinition,
  NodeExecutionSummary,
} from './types/fiscow';

export const App: React.FC = () => {
  const { theme } = useTheme();
  const [graph, setGraph] = useState<GraphDefinition | null>(null);
  const [runId, setRunId] = useState<string | null>(null);
  const [summaries, setSummaries] = useState<Record<string, NodeExecutionSummary>>({});
  const [dossier, setDossier] = useState<DossierResult | null>(null);
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);

  const [loadingFlow, setLoadingFlow] = useState(true);
  const [running, setRunning] = useState(false);
  const [recompilingDossier, setRecompilingDossier] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [themeDrawerOpen, setThemeDrawerOpen] = useState(false);
  const [dossierModalOpen, setDossierModalOpen] = useState(false);

  useEffect(() => {
    setLoadingFlow(true);
    fiscowApi
      .getDefaultFlow()
      .then((defaultGraph) => {
        setGraph(defaultGraph);
        if (defaultGraph.nodes.length > 0) {
          setSelectedNodeId(defaultGraph.nodes[0].id);
        }
        setError(null);
      })
      .catch((err) => {
        setError(
          err instanceof Error
            ? `Não foi possível conectar à API local (${err.message}). Inicie o backend FastAPI na porta 8000.`
            : 'Erro ao carregar fluxo padrão.',
        );
      })
      .finally(() => setLoadingFlow(false));
  }, []);

  const handleRunFlow = useCallback(async () => {
    if (!graph) return;
    setRunning(true);
    setError(null);
    try {
      const response = await fiscowApi.runFlow(graph, theme);
      setRunId(response.run_id);
      setSummaries(response.nodes);
      setDossier(response.dossier ?? null);
      if (!selectedNodeId && response.execution_order.length > 0) {
        setSelectedNodeId(response.execution_order[0]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao executar o fluxo.');
    } finally {
      setRunning(false);
    }
  }, [graph, theme, selectedNodeId]);

  const handleRecompileDossier = useCallback(async () => {
    if (!runId) return;
    setRecompilingDossier(true);
    try {
      const updated = await fiscowApi.compileDossierWithTheme(runId, theme);
      setDossier(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao recompilar o Dossiê.');
    } finally {
      setRecompilingDossier(false);
    }
  }, [runId, theme]);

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

  const handleUpdateNodeMeta = useCallback(
    (
      nodeId: string,
      patch: {
        descricao_simples?: string;
        dispositivo_legal?: string;
        vigencia_inicio?: string;
        fonte?: string;
      },
    ) => {
      setGraph((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          nodes: prev.nodes.map((node) => {
            if (node.id !== nodeId) return node;
            return {
              ...node,
              descricao_simples: patch.descricao_simples ?? node.descricao_simples,
              base_legal: {
                ...node.base_legal,
                dispositivo_legal:
                  patch.dispositivo_legal ?? node.base_legal.dispositivo_legal,
                vigencia_inicio:
                  patch.vigencia_inicio !== undefined
                    ? patch.vigencia_inicio
                    : node.base_legal.vigencia_inicio,
                fonte: patch.fonte !== undefined ? patch.fonte : node.base_legal.fonte,
              },
            };
          }),
        };
      });
    },
    [],
  );

  const handleExportGraphJson = () => {
    if (!graph) return;
    const blob = new Blob([JSON.stringify(graph, null, 2)], {
      type: 'application/json;charset=utf-8',
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${graph.graph_id}.json`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const selectedNode = graph?.nodes.find((n) => n.id === selectedNodeId) ?? null;

  return (
    <div className="flex h-screen flex-col bg-brand-background text-brand-text">
      {/* Barra Superior */}
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-brand-border bg-brand-surface px-4 py-2.5">
        <div className="flex items-center gap-3">
          <img
            src={theme.logoFullUrl}
            alt={theme.logoAlt}
            className="hidden h-9 w-auto object-contain sm:block"
          />
          <img
            src={theme.logoCompactUrl}
            alt={theme.logoAlt}
            className="block h-9 w-9 object-contain sm:hidden"
          />
          <div className="border-l border-brand-border pl-3">
            <div className="flex items-center gap-2">
              <span className="text-sm font-extrabold tracking-tight text-brand-secondary">
                {theme.appName}
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-status-approved-bg px-2 py-0.5 text-[10px] font-bold text-status-approved">
                <ShieldCheck className="h-3 w-3" />
                100% Local · Zero IA
              </span>
            </div>
            <p className="text-[11px] text-brand-muted">{theme.subtitle}</p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleRunFlow}
            disabled={running || !graph}
            className="inline-flex items-center gap-1.5 rounded-xl bg-brand-primary px-4 py-2 text-xs font-bold text-brand-surface shadow-sm transition hover:opacity-95 disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5 fill-current" />
            {running ? 'Executando...' : 'Executar Fluxo'}
          </button>

          <button
            type="button"
            onClick={() => setDossierModalOpen(true)}
            disabled={!dossier}
            className="inline-flex items-center gap-1.5 rounded-xl border border-brand-border bg-brand-background px-3 py-2 text-xs font-semibold text-brand-secondary transition hover:border-brand-primary disabled:opacity-45"
          >
            <FileText className="h-3.5 w-3.5 text-brand-primary" />
            Ver Dossiê
          </button>

          <button
            type="button"
            onClick={handleExportGraphJson}
            disabled={!graph}
            title="Exportar definição do fluxo em JSON (Git-friendly)"
            className="inline-flex items-center gap-1.5 rounded-xl border border-brand-border bg-brand-surface px-3 py-2 text-xs font-semibold text-brand-secondary transition hover:border-brand-primary disabled:opacity-45"
          >
            <Download className="h-3.5 w-3.5" />
            Fluxo JSON
          </button>

          <button
            type="button"
            onClick={() => setThemeDrawerOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-brand-border bg-brand-surface px-3 py-2 text-xs font-semibold text-brand-secondary transition hover:border-brand-primary"
          >
            <Palette className="h-3.5 w-3.5 text-brand-primary" />
            Aparência &amp; Marca
          </button>
        </div>
      </header>

      {error && (
        <div className="border-b border-status-excluded/30 bg-status-excluded-bg px-4 py-2 text-xs font-medium text-status-excluded">
          {error}
        </div>
      )}

      {/* Área Principal: Canvas Superior + Inspector Inferior */}
      <main className="flex min-h-0 flex-1 flex-col">
        <section className="relative h-[52%] min-h-[280px] border-b border-brand-border">
          {loadingFlow ? (
            <div className="flex h-full items-center justify-center text-sm text-brand-muted">
              Carregando fluxo didático de exemplo...
            </div>
          ) : graph ? (
            <>
              <div className="pointer-events-none absolute left-4 top-3 z-10 rounded-xl border border-brand-border bg-brand-surface/90 px-3 py-1.5 backdrop-blur-sm">
                <div className="text-xs font-bold text-brand-secondary">{graph.name}</div>
                <div className="text-[11px] text-brand-muted">
                  {runId
                    ? `Sessão DuckDB ativa: ${runId}`
                    : 'Fluxo de exemplo pré-carregado com 5 XMLs sintéticos'}
                </div>
              </div>
              <FlowCanvas
                graph={graph}
                summaries={summaries}
                selectedNodeId={selectedNodeId}
                onSelectNode={setSelectedNodeId}
                onMoveNode={handleMoveNode}
              />
            </>
          ) : (
            <div className="flex h-full items-center justify-center p-6 text-center text-sm text-brand-muted">
              Inicie a API local com{' '}
              <code className="mx-1 rounded bg-brand-surface px-2 py-0.5 border border-brand-border">
                uvicorn app.main:app --reload
              </code>{' '}
              e recarregue a página.
            </div>
          )}
        </section>

        <section className="min-h-0 flex-1">
          <NodeInspector
            runId={runId}
            node={selectedNode}
            summary={selectedNode ? summaries[selectedNode.id] : undefined}
            onUpdateNodeMeta={handleUpdateNodeMeta}
          />
        </section>
      </main>

      <ThemeDrawer open={themeDrawerOpen} onClose={() => setThemeDrawerOpen(false)} />

      <DossierModal
        open={dossierModalOpen}
        dossier={dossier}
        recompiling={recompilingDossier}
        onRecompileWithCurrentTheme={handleRecompileDossier}
        onClose={() => setDossierModalOpen(false)}
      />
    </div>
  );
};

export default App;
