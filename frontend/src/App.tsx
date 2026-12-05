import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ChevronDown,
  Database,
  Download,
  FilePlus2,
  FileCheck,
  FileText,
  FolderInput,
  FolderOpen,
  FolderTree,
  Route,
  HelpCircle,
  Compass,
  Menu,
  Moon,
  Play,
  Redo2,
  Sparkles,
  Sun,
  Undo2,
} from 'lucide-react';
import { FlowCanvas } from './components/Canvas/FlowCanvas';
import { NodePalette } from './components/Canvas/NodePalette';
import {
  CompanyProfileModal,
  SECTOR_OPTIONS,
} from './components/CompanyProfile/CompanyProfileModal';
import { CowGuide } from './components/CowGuide/CowGuide';
import { DataLakeModal } from './components/DataLake/DataLakeModal';
import { DossierModal } from './components/DossierModal/DossierModal';
import { DataPreviewDrawer } from './components/Inspector/DataPreviewDrawer';
import { NodeConfigPanel } from './components/Inspector/NodeConfigPanel';
import { GuiasPage, type GuiaFocus } from './features/guias/GuiasPage';
import type { Endereco } from './features/navigation/addresses';
import { CadastrosPage } from './features/cadastros/CadastrosPage';
import { ConfirmarFechamento } from './features/fechamento/ConfirmarFechamento';
import { RegrasTributariasPage, type RegraFocus } from './features/regras/RegrasTributariasPage';
import { DinheiroView } from './features/dinheiro/DinheiroView';
import { useMode } from './features/mode/ModeContext';
import { FlowTabsBar, type FlowSnapshot, type FlowTab } from './features/flows/FlowTabsBar';
import { copyNodes, pasteNodes, removeNodes, type NodeClipboard } from './features/editor/clipboard';
import { connectionProblem, GRAPH_SCHEMA_VERSION, withSchemaVersion } from './features/editor/connections';
import { isTextInput, useGraphHistory } from './features/editor/useGraphHistory';
import { TrailCards, TrailsModal } from './features/onboarding/TrailsModal';
import { VariasEntradas } from './features/parquet/ParquetSource';
import { ModeChooserDialog, ModeToggle } from './features/mode/ModeChooser';
import { GuiaPassoAPasso, guiaJaVisto } from './features/tour/GuiaPassoAPasso';
import { PrivacyBadge } from './features/privacy/PrivacyBadge';
import { SpedExplorerModal } from './features/sped/SpedExplorerModal';
import type { TrailTemplate } from './content/templates';
import { fiscowApi } from './services/api';
import { FAMILIAS, useTheme } from './theme/ThemeProvider';
import { useFecharAoClicarFora } from './hooks/useFecharAoClicarFora';
import { ingestTemplate, isIngest } from './features/input/ingest';
import { faixasDaBarra, useLarguraJanela } from './hooks/useLarguraJanela';
import type {
  CompanyProfile,
  DossierResult,
  GraphDefinition,
  LegalRulePack,
  NodeDefinition,
  NodeExecutionSummary,
  NodeType,
  ParquetConjunto,
  RaioXResponse,
} from './types/fiscow';

const LAKE_DIR_STORAGE_KEY = 'fiscow.lake_dir.v1';
const COW_GUIDE_STORAGE_KEY = 'fiscow.cow_guide.v1';

const DEFAULT_COMPANY_PROFILE: CompanyProfile = {
  razao_social: '',
  cnpj: '',
  uf_sede: 'SP',
  ramo_atividade: 'industria',
  regime_tributario: 'lucro_real',
  caracteristicas: ['usa_materiais_intermediarios', 'opera_interestadual', 'possui_frete_insumos'],
};

/** O que conta como alteração de um fluxo: nome, caixinhas (com a configuração) e ligações. */
function assinaturaFluxo(g: GraphDefinition): string {
  return JSON.stringify({ nome: g.name, nodes: g.nodes, edges: g.edges });
}

function createNodeTemplate(type: NodeType, index: number, x: number, y: number): NodeDefinition {
  const id = `${type}_${Date.now().toString(36)}_${index}`;
  if (isIngest(type)) {
    return { id, type, ...ingestTemplate(type, index), position: { x, y } };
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
  // Ferramentas genéricas (Spec 0009): começam sem configuração; o selo "Configurar" avisa
  const GENERICAS: Partial<Record<NodeType, { label: string; descricao: string; config: Record<string, unknown> }>> = {
    formula: { label: 'Fórmula', descricao: 'Cria ou recalcula colunas com fórmulas.', config: { formulas: [] } },
    select_columns: { label: 'Selecionar colunas', descricao: 'Escolhe, ordena, renomeia e converte colunas.', config: { colunas: [], manter_novas: true } },
    sort_rows: { label: 'Ordenar', descricao: 'Ordena as linhas por uma ou mais colunas.', config: { ordenacao: [] } },
    rank_rows: {
      label: 'Ranking',
      descricao: 'Dá a posição de cada linha pelo valor de uma coluna.',
      config: { coluna: '', direcao: 'desc', nome_coluna: 'posicao', grupos: [], empate: 'competicao' },
    },
    data_cleaning: { label: 'Limpeza de dados', descricao: 'Aplica os tratamentos de limpeza escolhidos.', config: { operacoes: [] } },
    union: { label: 'Unir tabelas', descricao: 'Junta as linhas das tabelas ligadas a ela, pelo nome das colunas.', config: { coluna_origem: false } },
  };
  const generica = GENERICAS[type];
  if (generica) {
    return {
      id,
      type,
      label: `${generica.label} ${index}`,
      descricao_simples: generica.descricao,
      base_legal: { dispositivo_legal: '' },
      config: generica.config,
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
  if (type === 'lake_publish') {
    return {
      id,
      type,
      label: `Tabela tratada ${index}`,
      descricao_simples:
        'Grava o resultado da etapa anterior no Data Lake com a rota de tratamento (de onde veio e o que foi feito).',
      base_legal: { dispositivo_legal: '' },
      config: { table_name: `tabela_tratada_${index}`, descricao: '' },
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

/**
 * Avisa o aplicativo desktop que o estúdio está pronto: a tela de inicialização (Spec 0008, H4)
 * só sai quando há algo útil na janela. Usa a API local; no navegador o aviso é inofensivo.
 */
function signalDesktopReady(): void {
  void fiscowApi.appReady().catch(() => undefined);
}

export const App: React.FC = () => {
  const { theme, isDark, toggleColorMode, familia, setFamilia } = useTheme();
  const [graph, setGraph] = useState<GraphDefinition | null>(null);
  const [rulePacks, setRulePacks] = useState<LegalRulePack[]>([]);
  const [runId, setRunId] = useState<string | null>(null);
  const [summaries, setSummaries] = useState<Record<string, NodeExecutionSummary>>({});
  const [dossier, setDossier] = useState<DossierResult | null>(null);
  const [dossierThemePreset, setDossierThemePreset] = useState<string | null>(null);
  const [recompilingDossier, setRecompilingDossier] = useState(false);

  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [dataDrawerOpen, setDataDrawerOpen] = useState(false);
  const [dossierModalOpen, setDossierModalOpen] = useState(false);
  const [companyModalOpen, setCompanyModalOpen] = useState(false);
  const [lakeModalOpen, setLakeModalOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  // Ferramenta sendo arrastada sobre a tela "Por onde começar?"
  const [soltandoFerramenta, setSoltandoFerramenta] = useState(false);
  // Arquivos soltos sobre uma caixinha no canvas: o painel dela faz a troca
  const [arquivosSoltos, setArquivosSoltos] = useState<{ nodeId: string; files: File[]; id: number } | null>(null);
  const [trailsOpen, setTrailsOpen] = useState(false);
  /** Janela "Trazer vários de uma vez" (Spec 0024). */
  const [variasOpen, setVariasOpen] = useState(false);
  // Guias de fluxo (Spec 0008, H7): a guia ativa usa o estado vivo abaixo; as outras guardam o seu
  const [flowTabs, setFlowTabs] = useState<FlowTab[]>([{ id: 'fluxo_1', snapshot: null }]);
  const [activeFlowId, setActiveFlowId] = useState('fluxo_1');
  // Alterações não salvas (para perguntar antes de fechar o Fiscow): a "assinatura" de cada guia na
  // última vez em que foi salva ou aberta de um arquivo
  const [salvos, setSalvos] = useState<Record<string, string>>({});
  const activeFlowIdRef = useRef(activeFlowId);
  activeFlowIdRef.current = activeFlowId;
  const marcarSalvo = useCallback((g: GraphDefinition | null) => {
    if (!g) return;
    setSalvos((s) => ({ ...s, [activeFlowIdRef.current]: assinaturaFluxo(g) }));
  }, []);
  const flowTabSeq = useRef(1);
  const history = useGraphHistory(graph, setGraph, activeFlowId);
  const largura = useLarguraJanela();
  const dossierSecoesRef = useRef<string[] | null>(null);
  const clipboardRef = useRef<{ clip: NodeClipboard; pastes: number } | null>(null);
  const [activeTab, setActiveTab] = useState<'estudio' | 'guias' | 'regras' | 'cadastros'>('estudio');
  // Endereços regras/... e guias/... (Spec 0017): cada abertura cria um foco novo
  const [regraFocus, setRegraFocus] = useState<RegraFocus | null>(null);
  const [guiaFocus, setGuiaFocus] = useState<GuiaFocus | null>(null);
  // Duas visões da mesma análise (Spec 0017, H3): Essencial abre em Dinheiro; Especialista em Processo
  const { mode, needsChoice } = useMode();
  const [visao, setVisao] = useState<'processo' | 'dinheiro'>(mode === 'essencial' ? 'dinheiro' : 'processo');
  // Guia passo a passo (0.3.8): abre sozinho na primeira vez, depois da escolha do modo
  const [guiaAberto, setGuiaAberto] = useState(false);
  const abrirGuia = useCallback(() => {
    // O passeio percorre o Estúdio (ferramentas, canvas, Executar): começa por ele
    setActiveTab('estudio');
    setVisao('processo');
    setGuiaAberto(true);
  }, []);
  useEffect(() => {
    if (!needsChoice && !guiaJaVisto()) abrirGuia();
  }, [needsChoice, abrirGuia]);
  const abrirEndereco = useCallback((e: Endereco) => {
    if (e.area === 'regras') {
      setRegraFocus({ packId: e.packId, ruleId: e.ruleId });
      setActiveTab('regras');
    } else {
      setGuiaFocus({ sped: e.sped, registro: e.registro, campo: e.campo });
      setActiveTab('guias');
    }
  }, []);
  const [spedExplorer, setSpedExplorer] = useState<{ open: boolean; source: string }>({
    open: false,
    source: 'exemplo',
  });
  // Exibir CPF completo vale só para a sessão atual (Spec 0001, H4)
  const [revealPersonal, setRevealPersonal] = useState(false);

  const [cowGuideEnabled, setCowGuideEnabled] = useState<boolean>(() => {
    try {
      const saved = window.localStorage.getItem(COW_GUIDE_STORAGE_KEY);
      return saved === null ? true : saved === 'true';
    } catch {
      return true;
    }
  });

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
  const menuContainerRef = useRef<HTMLDivElement | null>(null);

  // Fecha o menu ao clicar fora (inclusive no canvas) ou com Esc
  useFecharAoClicarFora(menuOpen, menuContainerRef, () => setMenuOpen(false));

  const handleToggleCowGuide = useCallback((next?: boolean) => {
    setCowGuideEnabled((prev) => {
      const resolved = next !== undefined ? next : !prev;
      try {
        window.localStorage.setItem(COW_GUIDE_STORAGE_KEY, String(resolved));
      } catch {
        // ignora erro de armazenamento
      }
      return resolved;
    });
  }, []);

  const handleChangeLakeDir = useCallback((nextDir: string) => {
    setLakeDir(nextDir);
    try {
      window.localStorage.setItem(LAKE_DIR_STORAGE_KEY, nextDir);
    } catch {
      // ignora erro de armazenamento
    }
  }, []);

  // Garante que o Dossiê acompanhe SEMPRE o tema Claro / Escuro ativo (corrige o bug do dark mode)
  useEffect(() => {
    if (!runId || !dossier || dossierThemePreset === theme.presetId) return;
    let cancelled = false;
    setRecompilingDossier(true);
    fiscowApi
      .compileDossierWithTheme(runId, theme, dossier.title, dossierSecoesRef.current)
      .then((updated) => {
        if (!cancelled) {
          setDossier(updated);
          setDossierThemePreset(theme.presetId);
        }
      })
      .catch(() => {
        // mantém versão anterior se falhar
      })
      .finally(() => {
        if (!cancelled) setRecompilingDossier(false);
      });
    return () => {
      cancelled = true;
    };
  }, [runId, dossier, dossierThemePreset, theme]);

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
      setDossierThemePreset(null);
      setSelectedNodeId(defaultGraph.nodes[0]?.id ?? null);
      marcarSalvo({ ...defaultGraph, company_profile: defaultGraph.company_profile ?? DEFAULT_COMPANY_PROFILE });
    } catch (err) {
      setError(
        err instanceof Error
          ? `Não foi possível conectar ao motor local (${err.message}).`
          : 'Erro ao carregar fluxo padrão.',
      );
    } finally {
      setLoadingFlow(false);
    }
  }, [marcarSalvo]);

  useEffect(() => {
    void loadExampleFlow().finally(signalDesktopReady);
  }, [loadExampleFlow]);

  const handleRunFlow = useCallback(async () => {
    if (!graph) return;
    setRunning(true);
    setError(null);
    setStatusNotice(null);
    try {
      const response = await fiscowApi.runFlow(graph, theme, lakeDir || undefined);
      setRunId(response.run_id);
      setSummaries(response.nodes);
      setDossier(response.dossier ?? null);
      setDossierThemePreset(response.dossier ? theme.presetId : null);
      setDataDrawerOpen(true);
      if (!selectedNodeId && response.execution_order.length > 0) {
        setSelectedNodeId(response.execution_order[0]);
      }
      setStatusNotice('Fluxo concluído.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao executar o fluxo.');
    } finally {
      setRunning(false);
    }
  }, [graph, theme, selectedNodeId, lakeDir]);

  const handleOpenDossier = useCallback(async () => {
    if (!dossier) return;
    setDossierModalOpen(true);
    if (runId && dossierThemePreset !== theme.presetId) {
      setRecompilingDossier(true);
      try {
        const updated = await fiscowApi.compileDossierWithTheme(runId, theme, dossier.title, dossierSecoesRef.current);
        setDossier(updated);
        setDossierThemePreset(theme.presetId);
      } finally {
        setRecompilingDossier(false);
      }
    }
  }, [dossier, runId, dossierThemePreset, theme]);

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
          descricao: `Publicado da ferramenta "${node?.label ?? nodeId}" (${kind})`,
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

  const handleDeleteRunData = useCallback(async () => {
    if (!runId) return;
    setError(null);
    try {
      const res = await fiscowApi.deleteRunData(runId);
      setRunId(null);
      setSummaries({});
      setDossier(null);
      setDossierThemePreset(null);
      setDataDrawerOpen(false);
      setStatusNotice(
        res.upload_batches_removed > 0
          ? 'Dados da análise apagados, inclusive os arquivos enviados. Envie-os de novo para executar outra vez.'
          : 'Dados da análise apagados.',
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Não foi possível apagar os dados.');
    }
  }, [runId]);

  const handlePickTrail = useCallback(
    async (trail: TrailTemplate) => {
      setError(null);
      try {
        const base = trail.id === 'conferir_icms' ? await fiscowApi.getDefaultFlow() : undefined;
        const profile = graph?.company_profile ?? DEFAULT_COMPANY_PROFILE;
        const next = trail.build(profile, base);
        setGraph(next);
        setRunId(null);
        setSummaries({});
        setDossier(null);
        setDossierThemePreset(null);
        setDataDrawerOpen(false);
        setSelectedNodeId(next.nodes[0]?.id ?? null);
        setStatusNotice(`Trilha "${trail.titulo}" carregada. Clique em Executar fluxo.`);
        if (trail.abreExploradorSped) setSpedExplorer({ open: true, source: 'exemplo' });
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Não foi possível carregar a trilha.');
      }
    },
    [graph],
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

  /** Uma caixa "Arquivos Parquet" por entrada, empilhadas na coluna de entradas (Spec 0024). */
  const handleCriarCaixasParquet = useCallback((entradas: ParquetConjunto[]) => {
    setGraph((prev) => {
      if (!prev || entradas.length === 0) return prev;
      const coluna = prev.nodes.filter((n) => n.position.x < 200);
      let y = coluna.length ? Math.max(...coluna.map((n) => n.position.y)) + 130 : 80;
      const novas = entradas.map((e, i) => {
        const node = createNodeTemplate('ingest_parquet', prev.nodes.length + i + 1, 60, y);
        y += 120;
        return { ...node, label: e.nome, config: { source_path: e.caminho } };
      });
      setSelectedNodeId(novas[0].id);
      return { ...prev, nodes: [...prev.nodes, ...novas] };
    });
    setVariasOpen(false);
    setActiveTab('estudio');
    setVisao('processo');
    setStatusNotice(
      entradas.length === 1
        ? '1 caixinha Parquet criada. Ligue-a às ferramentas e clique em Executar fluxo.'
        : `${entradas.length} caixinhas Parquet criadas. Ligue-as às ferramentas e clique em Executar fluxo.`,
    );
  }, []);

  const handleNewEmptyFlow = useCallback(() => {
    const fresh: GraphDefinition = {
      schema_version: GRAPH_SCHEMA_VERSION,
      graph_id: `fluxo_${Date.now().toString(36)}`,
      name: 'Novo Fluxo Fiscal',
      description: 'Fluxo criado do zero no Fiscow.',
      company_profile: { ...DEFAULT_COMPANY_PROFILE },
      nodes: [],
      edges: [],
    };
    setGraph(fresh);
    setRunId(null);
    setSummaries({});
    setDossier(null);
    setDossierThemePreset(null);
    setDataDrawerOpen(false);
    setSelectedNodeId(null);
    setStatusNotice('Novo fluxo iniciado.');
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
    if (graph) {
      const problema = connectionProblem(graph, sourceId, targetId);
      if (problema) {
        setError(problema);
        return;
      }
    }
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
  }, [graph]);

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

  /** Salva um texto pelo diálogo do Windows (desktop) ou como download (navegador). */
  const saveTextFile = async (filename: string, content: string, notice: string) => {
    const desktopApi = window.pywebview?.api;
    if (desktopApi) {
      const res = await desktopApi.save_text_file(filename, content, 'json');
      if (res.saved && res.path) setStatusNotice(`${notice} em ${res.path}`);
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

  const handleDownloadManifest = async () => {
    if (!runId) return;
    try {
      const manifest = await fiscowApi.getRunManifest(runId);
      await saveTextFile(`${runId}.manifesto.json`, JSON.stringify(manifest, null, 2), 'Manifesto salvo');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Não foi possível obter o manifesto.');
    }
  };

  const handleSaveFlow = async () => {
    if (!graph) return;
    const content = JSON.stringify(withSchemaVersion(graph), null, 2);
    const filename = `${graph.graph_id}.fiscow.json`;
    const desktopApi = window.pywebview?.api;
    if (desktopApi) {
      const res = await desktopApi.save_text_file(filename, content, 'json');
      if (res.saved && res.path) {
        setStatusNotice(`Fluxo salvo em ${res.path}`);
        marcarSalvo(graph);
      }
      return;
    }
    marcarSalvo(graph);
    const blob = new Blob([content], { type: 'application/json;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.click();
    URL.revokeObjectURL(url);
  };

  const pendentes = useMemo(() => {
    const lista: string[] = [];
    for (const t of flowTabs) {
      const g = t.id === activeFlowId ? graph : (t.snapshot?.graph ?? null);
      if (g && g.nodes.length > 0 && salvos[t.id] !== assinaturaFluxo(g)) lista.push(g.name || 'Fluxo sem nome');
    }
    return lista;
  }, [flowTabs, activeFlowId, graph, salvos]);
  const ativoPendente =
    graph && graph.nodes.length > 0 && salvos[activeFlowId] !== assinaturaFluxo(graph) ? graph.name || 'Fluxo sem nome' : null;
  const temPendencias = pendentes.length > 0;
  useEffect(() => {
    const avisar = () => void window.pywebview?.api?.definir_alteracoes_pendentes?.(temPendencias);
    avisar();
    // A ponte do desktop pode ficar pronta depois da interface
    window.addEventListener('pywebviewready', avisar);
    // No navegador (desenvolvimento), o próprio navegador pergunta antes de sair
    const antesDeSair = (e: BeforeUnloadEvent) => {
      if (!temPendencias || window.pywebview) return;
      e.preventDefault();
      e.returnValue = '';
    };
    window.addEventListener('beforeunload', antesDeSair);
    return () => {
      window.removeEventListener('pywebviewready', avisar);
      window.removeEventListener('beforeunload', antesDeSair);
    };
  }, [temPendencias]);

  const handleSaveFlowRef = useRef(handleSaveFlow);
  handleSaveFlowRef.current = handleSaveFlow;

  const applyLoadedFlowJson = async (rawText: string) => {
    try {
      const raw = JSON.parse(rawText) as GraphDefinition;
      if (!raw.nodes || !raw.edges) {
        throw new Error('Arquivo JSON inválido para fluxo Fiscow.');
      }
      // Fluxos de versões anteriores passam pela migração do formato (Spec 0016)
      const { graph: parsed, avisos } = await fiscowApi.migrateFlow(raw);
      const aberto = { ...parsed, company_profile: parsed.company_profile ?? DEFAULT_COMPANY_PROFILE };
      setGraph(aberto);
      // Migrado de um formato antigo, só conta como salvo depois de salvar de novo
      if (!avisos.length) marcarSalvo(aberto);
      setRunId(null);
      setSummaries({});
      setDossier(null);
      setDossierThemePreset(null);
      setSelectedNodeId(parsed.nodes[0]?.id ?? null);
      setStatusNotice(
        avisos.length
          ? `Fluxo "${parsed.name}" carregado e atualizado para o formato novo. ${avisos.join(' ')} Salve o fluxo para guardar a atualização.`
          : `Fluxo "${parsed.name}" carregado.`,
      );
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
        void applyLoadedFlowJson(res.content);
      }
      return;
    }
    flowFileInputRef.current?.click();
  };

  // Atalhos de teclado do Estúdio (Spec 0007, H6). Em campos de texto valem os atalhos do campo.
  const anyModalOpen = dossierModalOpen || companyModalOpen || lakeModalOpen || trailsOpen;
  useEffect(() => {
    if (activeTab !== 'estudio') return;
    const onKey = (e: KeyboardEvent) => {
      if (anyModalOpen || isTextInput(e.target)) return;
      const mod = e.ctrlKey || e.metaKey;
      const key = e.key.toLowerCase();
      const temTextoSelecionado = Boolean(window.getSelection()?.toString());
      if (mod && key === 'z' && !e.shiftKey) {
        e.preventDefault();
        history.undo();
      } else if (mod && (key === 'y' || (key === 'z' && e.shiftKey))) {
        e.preventDefault();
        history.redo();
      } else if (mod && (key === 'c' || key === 'x') && selectedNodeId && graph && !temTextoSelecionado) {
        const clip = copyNodes(graph, [selectedNodeId]);
        if (!clip) return;
        e.preventDefault();
        clipboardRef.current = { clip, pastes: 0 };
        if (key === 'x') {
          setGraph(removeNodes(graph, [selectedNodeId]));
          setSelectedNodeId(null);
          setStatusNotice('Ferramenta recortada. Ctrl+V cola.');
        } else {
          setStatusNotice('Ferramenta copiada. Ctrl+V cola.');
        }
      } else if (mod && key === 'v' && clipboardRef.current && graph) {
        e.preventDefault();
        clipboardRef.current.pastes += 1;
        const res = pasteNodes(graph, clipboardRef.current.clip, clipboardRef.current.pastes);
        setGraph(res.graph);
        setSelectedNodeId(res.created[0] ?? null);
      } else if (mod && key === 'd' && selectedNodeId && graph) {
        const clip = copyNodes(graph, [selectedNodeId]);
        if (!clip) return;
        e.preventDefault();
        const res = pasteNodes(graph, clip);
        setGraph(res.graph);
        setSelectedNodeId(res.created[0] ?? null);
      } else if (mod && key === 's') {
        e.preventDefault();
        void handleSaveFlowRef.current();
      } else if (e.key === 'Escape' && selectedNodeId) {
        setSelectedNodeId(null);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [activeTab, anyModalOpen, graph, history, selectedNodeId]);

  // ── Guias de fluxo: salvar/restaurar o estado completo de cada fluxo aberto ──
  const flowsLocked = running || recompilingDossier;
  /** Raio-X pronto (subiu, viu): abre o fluxo montado numa guia nova, já executado. */
  const handleRaioXPronto = (res: RaioXResponse) => {
    history.flush();
    const current = captureActiveFlow();
    flowTabSeq.current += 1;
    const id = `fluxo_${flowTabSeq.current}`;
    setFlowTabs((tabs) => [
      ...tabs.map((t) => (t.id === activeFlowId ? { ...t, snapshot: current } : t)),
      { id, snapshot: null },
    ]);
    setActiveFlowId(id);
    setGraph(res.graph);
    setRunId(res.run.run_id);
    setSummaries(res.run.nodes);
    setDossier(null);
    setDossierThemePreset(null);
    setSelectedNodeId(null);
    setDataDrawerOpen(false);
    setVisao('dinheiro');
    setStatusNotice('Raio-X pronto. O fluxo que gerou o gráfico está na visão Processo.');
  };
  const captureActiveFlow = (): FlowSnapshot => ({
    graph,
    runId,
    summaries,
    dossier,
    dossierThemePreset,
    selectedNodeId,
    dataDrawerOpen,
  });
  const restoreFlow = (snap: FlowSnapshot) => {
    setGraph(snap.graph);
    setRunId(snap.runId);
    setSummaries(snap.summaries);
    setDossier(snap.dossier);
    setDossierThemePreset(snap.dossierThemePreset);
    setSelectedNodeId(snap.selectedNodeId);
    setDataDrawerOpen(snap.dataDrawerOpen);
  };
  const handleSelectFlowTab = (id: string) => {
    if (id === activeFlowId || flowsLocked) return;
    const target = flowTabs.find((t) => t.id === id);
    if (!target?.snapshot) return;
    history.flush();
    const current = captureActiveFlow();
    setFlowTabs((tabs) => tabs.map((t) => (t.id === activeFlowId ? { ...t, snapshot: current } : t)));
    restoreFlow(target.snapshot);
    setActiveFlowId(id);
  };
  const handleNewFlowTab = () => {
    if (flowsLocked) return;
    history.flush();
    const current = captureActiveFlow();
    flowTabSeq.current += 1;
    const id = `fluxo_${flowTabSeq.current}`;
    setFlowTabs((tabs) => [
      ...tabs.map((t) => (t.id === activeFlowId ? { ...t, snapshot: current } : t)),
      { id, snapshot: null },
    ]);
    setActiveFlowId(id);
    handleNewEmptyFlow();
  };
  const handleCloseFlowTab = (id: string) => {
    if (flowTabs.length <= 1 || flowsLocked) return;
    const idx = flowTabs.findIndex((t) => t.id === id);
    const closing = id === activeFlowId ? graph : flowTabs[idx]?.snapshot?.graph;
    if (
      closing &&
      closing.nodes.length > 0 &&
      !window.confirm(`Fechar o fluxo "${closing.name}"? O que não foi salvo (.fiscow.json) será perdido.`)
    ) {
      return;
    }
    if (id === activeFlowId) {
      const neighbor = flowTabs[idx + 1] ?? flowTabs[idx - 1];
      if (neighbor?.snapshot) restoreFlow(neighbor.snapshot);
      setActiveFlowId(neighbor.id);
    }
    setFlowTabs((tabs) => tabs.filter((t) => t.id !== id));
  };

  // Seções escolhidas para o Dossiê (Spec 0008, H9): salvas na caixa "Gerar relatório" do fluxo
  const dossierNode = graph?.nodes.find((n) => n.type === 'dossier_export') ?? null;
  const dossierSecoes = Array.isArray(dossierNode?.config.secoes)
    ? (dossierNode?.config.secoes as string[])
    : null;
  dossierSecoesRef.current = dossierSecoes;

  const selectedNode = graph?.nodes.find((n) => n.id === selectedNodeId) ?? null;
  const activeProfile = graph?.company_profile ?? DEFAULT_COMPANY_PROFILE;
  const activeSectorMeta =
    SECTOR_OPTIONS.find((s) => s.value === activeProfile.ramo_atividade) ?? SECTOR_OPTIONS[0];
  const SectorIcon = activeSectorMeta.icon;
  const firstXmlNode = graph?.nodes.find((n) => n.type === 'ingest_nfe_xml');
  const activeXmlSourceDir = String(firstXmlNode?.config.source_dir ?? 'fixtures/nfe');

  // Faixas de largura da barra superior (Spec 0024): nada se sobrepõe em telas menores
  const { duasFaixas, compacto, estreito } = faixasDaBarra(largura);

  /** Nome do fluxo, Processo / Dinheiro, Desfazer / Refazer e aviso: na barra ou numa 2ª faixa. */
  const controlesEstudio = (
    <>
      {graph && (
        <input
          type="text"
          value={graph.name}
          onChange={(e) =>
            setGraph((prev) => (prev ? { ...prev, name: e.target.value } : prev))
          }
          aria-label="Nome do fluxo atual"
          className="min-w-[100px] max-w-[320px] shrink truncate rounded bg-transparent px-1.5 py-0.5 text-xs font-semibold text-brand-text hover:bg-brand-background focus:bg-brand-background focus:outline-none"
        />
      )}
      {activeTab === 'estudio' && (
        <div role="radiogroup" aria-label="Visão da análise" data-tour="visao" className="flex rounded-lg border border-brand-border p-0.5">
          {(
            [
              ['processo', 'Processo', 'Como os dados foram tratados (as etapas do fluxo)'],
              ['dinheiro', 'Dinheiro', 'Para onde foi cada real, com que regra e se está certo'],
            ] as const
          ).map(([id, rotulo, dica]) => (
            <button
              key={id}
              type="button"
              role="radio"
              aria-checked={visao === id}
              title={dica}
              onClick={() => setVisao(id)}
              className={`rounded-md px-2.5 py-1 text-xs font-semibold ${
                visao === id ? 'bg-brand-primary text-brand-on-primary' : 'text-brand-muted hover:text-brand-secondary'
              }`}
            >
              {rotulo}
            </button>
          ))}
        </div>
      )}
      {graph && activeTab === 'estudio' && visao === 'processo' && (
        <div className="flex items-center" role="group" aria-label="Histórico de edição">
          <button
            type="button"
            onClick={history.undo}
            disabled={!history.canUndo}
            title="Desfazer (Ctrl+Z)"
            aria-label="Desfazer"
            className="rounded-md p-1.5 text-brand-muted hover:bg-brand-background hover:text-brand-secondary disabled:opacity-30"
          >
            <Undo2 className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={history.redo}
            disabled={!history.canRedo}
            title="Refazer (Ctrl+Y)"
            aria-label="Refazer"
            className="rounded-md p-1.5 text-brand-muted hover:bg-brand-background hover:text-brand-secondary disabled:opacity-30"
          >
            <Redo2 className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {statusNotice && (
        <span className="inline-block min-w-0 max-w-[420px] truncate rounded-full border border-brand-border bg-brand-background px-2.5 py-0.5 text-[11px] text-brand-muted">
          {statusNotice}
        </span>
      )}
    </>
  );

  return (
    <div className="flex h-screen flex-col bg-brand-background text-brand-text">
      {/* Barra Superior Limpa: Marca + Menu Agrupado à esquerda | Apenas Tema, Executar e Dossiê à direita */}
      <header className="flex h-12 shrink-0 items-center justify-between gap-2 border-b border-brand-border bg-brand-surface px-2 sm:gap-3 sm:px-3">
        <div className="flex min-w-0 flex-1 items-center gap-1.5 sm:gap-2.5">
          <div className="flex shrink-0 items-center gap-2">
            <img
              src={theme.logoCompactUrl}
              alt={theme.logoAlt}
              className="h-7 w-7 shrink-0 object-contain"
            />
            {!estreito && (
              <span className="text-[15px] font-extrabold lowercase tracking-tight text-brand-secondary">
                {theme.appName}
              </span>
            )}
          </div>

          {/* Menu Agrupado */}
          <div className="relative shrink-0" ref={menuContainerRef} data-tour="menu">
            <button
              type="button"
              onClick={() => setMenuOpen((v) => !v)}
              aria-expanded={menuOpen}
              aria-haspopup="menu"
              className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-semibold text-brand-secondary transition focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary/50 ${
                menuOpen ? 'bg-brand-background' : 'hover:bg-brand-background'
              }`}
            >
              <Menu className="h-3.5 w-3.5 text-brand-primary" />
              <span>Menu</span>
              <ChevronDown className="h-3 w-3 text-brand-muted" />
            </button>

            {menuOpen && (
              <div className="absolute left-0 top-10 z-50 w-64 overflow-hidden rounded-xl border border-brand-border bg-brand-surface py-1.5 shadow-2xl">
                <div className="px-3 py-1 text-[10px] font-bold uppercase tracking-wider text-brand-muted">
                  Fluxo
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setMenuOpen(false);
                    handleNewEmptyFlow();
                  }}
                  className="flex w-full items-center gap-2.5 px-3 py-2 text-left text-xs text-brand-text hover:bg-brand-background"
                >
                  <FilePlus2 className="h-3.5 w-3.5 text-brand-muted" />
                  Novo fluxo em branco
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setMenuOpen(false);
                    void loadExampleFlow();
                  }}
                  className="flex w-full items-center gap-2.5 px-3 py-2 text-left text-xs text-brand-text hover:bg-brand-background"
                >
                  <Sparkles className="h-3.5 w-3.5 text-brand-primary" />
                  Carregar exemplo (5 XMLs)
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setMenuOpen(false);
                    setTrailsOpen(true);
                  }}
                  className="flex w-full items-center gap-2.5 px-3 py-2 text-left text-xs text-brand-text hover:bg-brand-background"
                >
                  <Route className="h-3.5 w-3.5 text-brand-primary" />
                  Trilhas prontas...
                </button>
                <button
                  type="button"
                  disabled={!graph}
                  onClick={() => {
                    setMenuOpen(false);
                    setVariasOpen(true);
                  }}
                  className="flex w-full items-center gap-2.5 px-3 py-2 text-left text-xs text-brand-text hover:bg-brand-background disabled:opacity-40"
                >
                  <FolderInput className="h-3.5 w-3.5 text-brand-primary" />
                  Trazer vários arquivos de uma vez...
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setMenuOpen(false);
                    void handleLoadFlow();
                  }}
                  className="flex w-full items-center gap-2.5 px-3 py-2 text-left text-xs text-brand-text hover:bg-brand-background"
                >
                  <FolderOpen className="h-3.5 w-3.5 text-brand-muted" />
                  Abrir fluxo (.fiscow.json)
                </button>
                <button
                  type="button"
                  disabled={!graph}
                  onClick={() => {
                    setMenuOpen(false);
                    void handleSaveFlow();
                  }}
                  className="flex w-full items-center gap-2.5 px-3 py-2 text-left text-xs text-brand-text hover:bg-brand-background disabled:opacity-40"
                >
                  <Download className="h-3.5 w-3.5 text-brand-muted" />
                  Salvar fluxo (.fiscow.json)
                </button>
                <button
                  type="button"
                  disabled={!runId}
                  title="Registro da execução: hash de cada arquivo lido, versões das regras, o fluxo e a versão do Fiscow"
                  onClick={() => {
                    setMenuOpen(false);
                    void handleDownloadManifest();
                  }}
                  className="flex w-full items-center gap-2.5 px-3 py-2 text-left text-xs text-brand-text hover:bg-brand-background disabled:opacity-40"
                >
                  <FileCheck className="h-3.5 w-3.5 text-brand-muted" />
                  Baixar manifesto da execução
                </button>

                <div className="my-1.5 border-t border-brand-border" />
                <div className="px-3 py-1 text-[10px] font-bold uppercase tracking-wider text-brand-muted">
                  Aparência
                </div>
                <div role="radiogroup" aria-label="Paleta de cores" className="grid gap-1 px-3 pb-1.5 pt-0.5">
                  {FAMILIAS.map((f) => (
                    <button
                      key={f.id}
                      type="button"
                      role="radio"
                      aria-checked={familia === f.id}
                      onClick={() => setFamilia(f.id)}
                      className={`flex items-center gap-2 rounded-lg border px-2 py-1.5 text-left text-xs ${
                        familia === f.id ? 'border-brand-primary font-semibold text-brand-text' : 'border-brand-border text-brand-muted hover:text-brand-text'
                      }`}
                    >
                      <span aria-hidden className="flex overflow-hidden rounded">
                        {(f.id === 'grafite-lima' ? ['#18181B', '#A3E635'] : ['#3A2214', '#4F7A1C']).map((c) => (
                          <span key={c} className="h-3.5 w-3.5" style={{ background: c }} />
                        ))}
                      </span>
                      {f.rotulo}
                    </button>
                  ))}
                </div>

                <div className="my-1.5 border-t border-brand-border" />
                <div className="px-3 py-1 text-[10px] font-bold uppercase tracking-wider text-brand-muted">
                  Auditoria &amp; Dados
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setMenuOpen(false);
                    setCompanyModalOpen(true);
                  }}
                  className="flex w-full items-center justify-between px-3 py-2 text-left text-xs text-brand-text hover:bg-brand-background"
                >
                  <span className="inline-flex items-center gap-2.5">
                    <SectorIcon className="h-3.5 w-3.5 text-brand-primary" />
                    Perfil Fiscal da Empresa
                  </span>
                  <span className="rounded bg-brand-background px-1.5 py-0.5 text-[10px] text-brand-muted border border-brand-border">
                    {activeSectorMeta.shortLabel}
                  </span>
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setMenuOpen(false);
                    setLakeModalOpen(true);
                  }}
                  className="flex w-full items-center gap-2.5 px-3 py-2 text-left text-xs text-brand-text hover:bg-brand-background"
                >
                  <Database className="h-3.5 w-3.5 text-brand-primary" />
                  Data Lake &amp; Queries SQL
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setMenuOpen(false);
                    const spedNode = graph?.nodes.find((n) => n.type === 'ingest_sped');
                    setSpedExplorer({
                      open: true,
                      source: String(spedNode?.config.source_path ?? 'exemplo'),
                    });
                  }}
                  className="flex w-full items-center gap-2.5 px-3 py-2 text-left text-xs text-brand-text hover:bg-brand-background"
                >
                  <FolderTree className="h-3.5 w-3.5 text-brand-primary" />
                  Explorador SPED (árvore)
                </button>

                <div className="my-1.5 border-t border-brand-border" />
                <button
                  type="button"
                  onClick={() => {
                    handleToggleCowGuide();
                    setMenuOpen(false);
                  }}
                  className="flex w-full items-center justify-between px-3 py-2 text-left text-xs text-brand-text hover:bg-brand-background"
                >
                  <span className="inline-flex items-center gap-2.5">
                    <HelpCircle className="h-3.5 w-3.5 text-brand-primary" />
                    Guia da Vaquinha
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                      cowGuideEnabled
                        ? 'bg-status-approved-bg text-status-approved'
                        : 'bg-brand-background text-brand-muted border border-brand-border'
                    }`}
                  >
                    {cowGuideEnabled ? 'Ativo' : 'Oculto'}
                  </span>
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setMenuOpen(false);
                    abrirGuia();
                  }}
                  className="flex w-full items-center gap-2.5 px-3 py-2 text-left text-xs text-brand-text hover:bg-brand-background"
                >
                  <Compass className="h-3.5 w-3.5 text-brand-primary" />
                  Guia passo a passo
                </button>
              </div>
            )}
          </div>

          {/* Abas principais, na ordem: Menu → Guias SPED → Estúdio (Spec 0008, H6) */}
          <nav
            role="tablist"
            aria-label="Áreas do Fiscow"
            data-tour="areas"
            className={`flex items-center gap-0.5 overflow-x-auto [scrollbar-width:none] [&::-webkit-scrollbar]:hidden ${
              estreito ? 'min-w-0' : 'shrink-0'
            }`}
          >
            {(
              [
                { id: 'guias', label: 'Guias SPED', curto: 'Guias' },
                { id: 'regras', label: 'Regras tributárias', curto: 'Regras' },
                { id: 'cadastros', label: 'Cadastros SPED', curto: 'Cadastros' },
                { id: 'estudio', label: 'Estúdio', curto: 'Estúdio' },
              ] as const
            ).map((tab) => (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={activeTab === tab.id}
                aria-label={tab.label}
                title={compacto ? tab.label : undefined}
                onClick={() => {
                  setActiveTab(tab.id);
                  // Regras e alíquotas podem ter sido editadas em Regras tributárias
                  if (tab.id === 'estudio') void fiscowApi.getRulePacks().then(setRulePacks);
                }}
                className={`shrink-0 whitespace-nowrap rounded-lg px-2 py-1.5 text-xs font-semibold transition focus:outline-none sm:px-2.5 focus-visible:ring-2 focus-visible:ring-brand-primary/50 ${
                  activeTab === tab.id
                    ? 'bg-brand-primary/10 text-brand-primary'
                    : 'text-brand-muted hover:bg-brand-background hover:text-brand-secondary'
                }`}
              >
                {compacto ? tab.curto : tab.label}
              </button>
            ))}
          </nav>

          {!duasFaixas && <span className="h-4 w-px shrink-0 bg-brand-border" />}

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

          {!duasFaixas && controlesEstudio}
        </div>

        {/* Direita: apenas Tema Claro/Escuro, Executar Fluxo e Dossiê */}
        <div className="flex shrink-0 items-center gap-1.5 sm:gap-2">
          <div data-tour="modo">
            <ModeToggle curto={estreito} />
          </div>
          <PrivacyBadge
            compacto={compacto}
            revealPersonal={revealPersonal}
            onToggleReveal={setRevealPersonal}
            canDelete={Boolean(runId)}
            onDeleteRunData={() => void handleDeleteRunData()}
          />
          <button
            type="button"
            onClick={toggleColorMode}
            aria-label={isDark ? 'Alternar para Modo Claro' : 'Alternar para Modo Escuro'}
            title={isDark ? 'Alternar para Modo Claro' : 'Alternar para Modo Escuro'}
            className="rounded-lg border border-brand-border bg-brand-background p-1.5 text-brand-muted transition hover:border-brand-primary hover:text-brand-secondary"
          >
            {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          <button
            type="button"
            data-tour="executar"
            onClick={() => void handleRunFlow()}
            disabled={running || !graph}
            aria-label={running ? 'Executando...' : 'Executar fluxo'}
            title={estreito ? 'Executar fluxo' : undefined}
            className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg bg-brand-primary py-1.5 text-xs font-bold text-brand-on-primary shadow-sm transition hover:opacity-95 disabled:opacity-45 ${
              estreito ? 'px-2.5' : 'px-3.5'
            }`}
          >
            <Play className="h-3.5 w-3.5 fill-current" />
            {!estreito && (running ? 'Executando...' : compacto ? 'Executar' : 'Executar fluxo')}
          </button>

          <button
            type="button"
            data-tour="dossie"
            onClick={() => void handleOpenDossier()}
            disabled={!dossier}
            aria-label="Dossiê"
            title={compacto ? 'Dossiê: o relatório final' : undefined}
            className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg border border-brand-primary/50 bg-brand-background py-1.5 text-xs font-semibold text-brand-primary transition hover:bg-brand-primary hover:text-brand-on-primary disabled:opacity-35 ${
              compacto ? 'px-2' : 'px-3'
            }`}
          >
            <FileText className="h-3.5 w-3.5" />
            {!compacto && <span>Dossiê</span>}
          </button>
        </div>
      </header>

      {/* 2ª faixa (Spec 0024): em janelas menores, os controles do Estúdio descem para cá */}
      {duasFaixas && activeTab === 'estudio' && (
        <div
          role="toolbar"
          aria-label="Fluxo e visão"
          className="flex h-10 shrink-0 items-center gap-2 overflow-x-auto border-b border-brand-border bg-brand-surface px-3 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden"
        >
          {controlesEstudio}
        </div>
      )}

      {error && (
        <div className="shrink-0 border-b border-status-excluded/40 bg-status-excluded-bg px-4 py-1.5 text-xs font-medium text-status-excluded">
          {error}
        </div>
      )}

      {/* Abas de consulta: Guias SPED (como preencher o arquivo) e Regras tributárias (quanto o
          imposto deveria ser, editáveis e usadas no Estúdio) — Spec 0017, H7 */}
      {activeTab === 'guias' ? (
        <main className="min-h-0 flex-1">
          <GuiasPage focus={guiaFocus} />
        </main>
      ) : activeTab === 'regras' ? (
        <main className="min-h-0 flex-1">
          <RegrasTributariasPage focus={regraFocus} />
        </main>
      ) : activeTab === 'cadastros' ? (
        <main className="min-h-0 flex-1">
          <CadastrosPage lakeDir={lakeDir} onAbrirLake={() => setLakeModalOpen(true)} />
        </main>
      ) : visao === 'dinheiro' ? (
        /* Visão Dinheiro: o caminho do dinheiro em Sankey (Spec 0017) */
        <main className="min-h-0 flex-1">
          <DinheiroView
            runId={runId}
            onPronto={handleRaioXPronto}
            onAbrirRegra={(packId, ruleId) => abrirEndereco({ area: 'regras', packId, ruleId })}
            onVerNoProcesso={(nodeId) => {
              setVisao('processo');
              setSelectedNodeId(nodeId);
            }}
            onAbrirGuia={(sped, registro, campo) => abrirEndereco({ area: 'guias', sped, registro, campo })}
            focoNodeId={
              graph?.nodes.find((n) => n.id === selectedNodeId)?.type === 'legal_rule_apply' ? selectedNodeId : null
            }
          />
        </main>
      ) : (
      /* Corpo Principal: Paleta Esquerda + Canvas Central/Gaveta de Dados + Inspetor Direito */
      <div className="flex min-h-0 flex-1">
        <NodePalette
          onAddNode={(type) => handleAddNode(type)}
          onToggleDataDrawer={() => setDataDrawerOpen((v) => !v)}
          dataDrawerOpen={dataDrawerOpen}
          canDeleteSelected={Boolean(selectedNodeId)}
          onDeleteSelected={() => {
            if (selectedNodeId) handleRemoveNode(selectedNodeId);
          }}
          selectedType={selectedNode?.type ?? null}
          onTrazerVarios={graph ? () => setVariasOpen(true) : undefined}
        />

        <main className="flex min-w-0 flex-1 flex-col">
          <FlowTabsBar
            tabs={flowTabs}
            activeId={activeFlowId}
            activeName={graph?.name ?? ''}
            locked={flowsLocked}
            onSelect={handleSelectFlowTab}
            onNew={handleNewFlowTab}
            onClose={handleCloseFlowTab}
          />
          <div className="relative min-h-0 flex-1" data-tour="canvas">
            {loadingFlow ? (
              <div className="flex h-full items-center justify-center text-xs text-brand-muted">
                Carregando estúdio Fiscow...
              </div>
            ) : graph && graph.nodes.length === 0 ? (
              <div
                className="relative flex h-full items-center justify-center overflow-y-auto p-6"
                // Arrastar uma ferramenta da barra para cá também começa o fluxo, sem trilha
                onDragOver={(e) => {
                  if (!e.dataTransfer.types.includes('application/fiscow-node-type')) return;
                  e.preventDefault();
                  e.dataTransfer.dropEffect = 'move';
                  setSoltandoFerramenta(true);
                }}
                onDragLeave={(e) => {
                  if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setSoltandoFerramenta(false);
                }}
                onDrop={(e) => {
                  const tipo = e.dataTransfer.getData('application/fiscow-node-type') as NodeType | '';
                  setSoltandoFerramenta(false);
                  if (!tipo) return;
                  e.preventDefault();
                  handleAddNode(tipo);
                }}
              >
                {soltandoFerramenta && (
                  <div
                    aria-live="polite"
                    className="pointer-events-none absolute inset-3 z-10 flex items-center justify-center rounded-2xl border-2 border-dashed border-brand-primary bg-brand-background/85 text-sm font-bold text-brand-secondary"
                  >
                    Solte para começar sem trilha
                  </div>
                )}
                <div className="w-full max-w-4xl">
                  <h2 className="text-base font-extrabold text-brand-secondary">
                    Por onde começar?
                  </h2>
                  <p className="mb-4 mt-1 text-xs text-brand-muted">
                    Escolha uma trilha pronta (com arquivos de exemplo) ou explore livremente com as suas
                    bases. Cada ferramenta faz uma tarefa; ligue uma à outra arrastando a bolinha da
                    direita para a esquerda da próxima.
                  </p>
                  <TrailCards
                    onPick={(trail) => void handlePickTrail(trail)}
                    onExplorar={(tipo) => handleAddNode(tipo)}
                  />
                </div>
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
                onDropFilesOnNode={(nodeId, files) => {
                  setSelectedNodeId(nodeId);
                  setArquivosSoltos({ nodeId, files, id: Date.now() });
                }}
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
              revealPersonal={revealPersonal}
            />
          )}
        </main>

        {selectedNode && (
          <NodeConfigPanel
            arquivosSoltos={arquivosSoltos}
            onArquivosSoltosUsados={() => setArquivosSoltos(null)}
            node={selectedNode}
            runId={runId}
            summary={summaries[selectedNode.id]}
            graph={graph}
            summaries={summaries}
            rulePacks={rulePacks}
            hasDossier={Boolean(dossier)}
            onClose={() => setSelectedNodeId(null)}
            onUpdateNode={handleUpdateNode}
            onOpenDataForNode={(nodeId) => {
              setSelectedNodeId(nodeId);
              setDataDrawerOpen(true);
            }}
            onOpenDossier={() => void handleOpenDossier()}
            onOpenSpedExplorer={(source) => setSpedExplorer({ open: true, source })}
            onOpenRegra={(packId, ruleId) => abrirEndereco({ area: 'regras', packId, ruleId })}
          />
        )}
      </div>
      )}

      {/* Vaquinha Guia flutuante no canto inferior direito */}
      <CowGuide
        enabled={cowGuideEnabled}
        bottomOffsetClass={dataDrawerOpen ? 'bottom-10' : 'bottom-12'}
        onDisable={() => handleToggleCowGuide(false)}
        onOpenProfile={() => setCompanyModalOpen(true)}
        onOpenLake={() => setLakeModalOpen(true)}
      />

      <CompanyProfileModal
        open={companyModalOpen}
        profile={activeProfile}
        xmlSourceDir={activeXmlSourceDir}
        onChange={(nextProfile) =>
          setGraph((prev) => (prev ? { ...prev, company_profile: nextProfile } : prev))
        }
        onClose={() => setCompanyModalOpen(false)}
      />

      <ConfirmarFechamento pendentes={pendentes} ativoPendente={ativoPendente} onSalvarAtivo={() => handleSaveFlow()} />

      <DataLakeModal
        open={lakeModalOpen}
        lakeDir={lakeDir}
        companyName={activeProfile.razao_social}
        onChangeLakeDir={handleChangeLakeDir}
        onClose={() => setLakeModalOpen(false)}
      />

      {variasOpen && (
        <VariasEntradas onFechar={() => setVariasOpen(false)} onCriar={handleCriarCaixasParquet} />
      )}

      <TrailsModal
        open={trailsOpen}
        onClose={() => setTrailsOpen(false)}
        onPick={(trail) => void handlePickTrail(trail)}
      />

      <SpedExplorerModal
        open={spedExplorer.open}
        sourcePath={spedExplorer.source}
        revealPersonal={revealPersonal}
        onClose={() => setSpedExplorer((prev) => ({ ...prev, open: false }))}
        onSourceChange={(source) => {
          setSpedExplorer((prev) => ({ ...prev, source }));
          if (selectedNode?.type === 'ingest_sped') {
            handleUpdateNode(selectedNode.id, (prev) => ({
              ...prev,
              config: { ...prev.config, source_path: source },
            }));
          }
        }}
      />

      <ModeChooserDialog />
      <GuiaPassoAPasso aberto={guiaAberto && !needsChoice} onFechar={() => setGuiaAberto(false)} />

      <DossierModal
        open={dossierModalOpen}
        dossier={dossier}
        loadingTheme={recompilingDossier}
        onClose={() => setDossierModalOpen(false)}
        onRequestPdf={
          runId
            ? () => fiscowApi.downloadDossierPdf(runId, theme, dossier?.title, dossierSecoes)
            : undefined
        }
        sections={dossierSecoes}
        onChangeSections={
          runId && dossierNode
            ? async (secoes) => {
                handleUpdateNode(dossierNode.id, (prev) => ({ ...prev, config: { ...prev.config, secoes } }));
                dossierSecoesRef.current = secoes;
                setRecompilingDossier(true);
                try {
                  setDossier(await fiscowApi.compileDossierWithTheme(runId, theme, dossier?.title, secoes));
                  setDossierThemePreset(theme.presetId);
                } catch (err) {
                  setError(err instanceof Error ? err.message : 'Não foi possível atualizar o Dossiê.');
                } finally {
                  setRecompilingDossier(false);
                }
              }
            : undefined
        }
      />
    </div>
  );
};

export default App;
