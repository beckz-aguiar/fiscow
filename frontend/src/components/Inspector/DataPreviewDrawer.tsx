import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useFecharAoClicarFora } from '../../hooks/useFecharAoClicarFora';
import {
  AlertTriangle,
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  CheckCircle2,
  CheckSquare,
  ChevronDown,
  ChevronUp,
  Copy,
  Database,
  Filter,
  MousePointerClick,
  Search,
  Square,
  Table2,
  X,
  XCircle,
} from 'lucide-react';
import { Term } from '../Glossary/Term';
import { columnTitle, officialColumnName, SITUACAO_TEXT } from '../../content/labels';
import { glossaryForColumn } from '../../content/glossary';
import { ApprovalFunnel } from '../../features/funnel/ApprovalFunnel';
import { isTextInput } from '../../features/editor/useGraphHistory';
import { RowInsightPanel, rowIsExplainable } from '../../features/insight/RowInsightPanel';
import { fiscowApi } from '../../services/api';
import type {
  AuditInspectionPage,
  NodeDefinition,
  NodeExecutionSummary,
} from '../../types/fiscow';

interface DataPreviewDrawerProps {
  open: boolean;
  onToggle: () => void;
  runId: string | null;
  nodes: NodeDefinition[];
  selectedNodeId: string | null;
  summaries: Record<string, NodeExecutionSummary>;
  onSelectNode: (nodeId: string) => void;
  onPublishToLake: (nodeId: string, kind: 'approved' | 'excluded') => void;
  revealPersonal: boolean;
}

/** Rótulo curto de uma linha para o cabeçalho do painel "Entender esta linha". */
function describeRow(row: Record<string, unknown>): string {
  const nota = row.numero_nf ?? row.c100_NUM_DOC ?? row.NUM_DOC;
  const item = row.n_item ?? row.NUM_ITEM;
  const prod = row.x_prod ?? row.COD_ITEM;
  const parts = [
    nota !== undefined && nota !== null ? `Nota ${String(nota)}` : null,
    item !== undefined && item !== null ? `item ${String(item)}` : null,
    prod ? String(prod) : null,
    typeof row.linha === 'number' ? `linha ${row.linha}` : null,
  ].filter(Boolean);
  return parts.length ? parts.join(' · ') : 'Linha selecionada';
}

type DataTab = 'approved' | 'excluded' | 'quality';
type SortDir = 'asc' | 'desc';

const PRIORITY_COLUMNS = [
  'motivo_exclusao',
  'numero_nf',
  'n_item',
  'status_nfe',
  'cfop',
  'uf_emit',
  'uf_dest',
  'x_prod',
  'v_bc_icms',
  'p_icms',
  'aliquota_esperada',
  'v_icms',
  'tributo',
  'base_calculo',
  'aliquota_aplicada',
  'valor_destacado',
  'valor_esperado',
  'diferenca',
  'situacao_fiscal',
  'regra_id',
  'chave_nfe',
  'arquivo',
];

/** Linhas trazidas por vez (máximo aceito pela API). Busca, filtros e ordenação são locais. */
const ROWS_PER_LOAD = 500;

/** O código oficial só aparece embaixo do nome quando diz algo a mais (Spec 0025). */
function codigoDiferente(col: string): boolean {
  const normaliza = (t: string) => t.normalize('NFD').replace(/[^a-z0-9]/gi, '').toLowerCase();
  return normaliza(columnTitle(col)) !== normaliza(officialColumnName(col));
}

function defaultColumnWidth(col: string): number {
  if (col === 'motivo_exclusao') return 290;
  if (col === 'chave_nfe') return 245;
  if (col === 'x_prod' || col === 'razao_emit' || col === 'razao_dest') return 210;
  if (col === 'arquivo' || col === 'dispositivo_legal') return 200;
  if (col === 'regra_id' || col === 'situacao_fiscal') return 155;
  if (col.startsWith('v_') || col.includes('icms') || col.includes('total_')) return 125;
  if (col === 'cfop' || col === 'uf_emit' || col === 'uf_dest' || col === 'n_item') return 96;
  return 135;
}

function isNumericColumn(col: string): boolean {
  return (
    col.startsWith('v_') ||
    col.startsWith('total_') ||
    ['base_calculo', 'valor_destacado', 'valor_esperado', 'diferenca', 'aliquota_aplicada'].includes(col) ||
    col.startsWith('VL_') ||
    col.includes('diferenca') ||
    col === 'p_icms' ||
    col === 'aliquota_esperada' ||
    col === 'qtd_registros' ||
    col === 'numero_nf' ||
    col === 'n_item'
  );
}

function orderColumns(columns: string[]): string[] {
  const rank = new Map(PRIORITY_COLUMNS.map((c, idx) => [c, idx]));
  return [...columns].sort((a, b) => {
    const ra = rank.get(a) ?? 999;
    const rb = rank.get(b) ?? 999;
    if (ra !== rb) return ra - rb;
    return a.localeCompare(b);
  });
}

function formatCellValue(column: string, value: unknown): string {
  if (value === null || value === undefined || value === '') return '—';
  if (typeof value === 'number') {
    if (
      column.startsWith('v_') ||
      column.startsWith('total_v_') ||
      ['base_calculo', 'valor_destacado', 'valor_esperado'].includes(column) ||
      column.startsWith('VL_') ||
      column.startsWith('total_VL_') ||
      column.includes('diferenca') ||
      column === 'total_v_icms'
    ) {
      return value.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
    }
    if (column === 'p_icms' || column === 'aliquota_esperada') {
      return `${value.toFixed(2).replace('.', ',')}%`;
    }
  }
  return String(value);
}

function fmtBrl(val: unknown): string {
  const n = typeof val === 'number' ? val : Number(val ?? 0);
  return n.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
}

export const DataPreviewDrawer: React.FC<DataPreviewDrawerProps> = ({
  open,
  onToggle,
  runId,
  nodes,
  selectedNodeId,
  summaries,
  onSelectNode,
  onPublishToLake,
  revealPersonal,
}) => {
  const [insightOpen, setInsightOpen] = useState(false);
  const [hintSeen, setHintSeen] = useState<boolean>(() => {
    try {
      return window.localStorage.getItem('fiscow.row_hint.v1') === '1';
    } catch {
      return false;
    }
  });
  /** Clicar numa linha abre o painel "Entender esta linha" (Spec 0006, H5). */
  const openInsight = (idx: number) => {
    setSelectedRowIdx(idx);
    setInsightOpen(true);
    // O painel precisa de altura para ser lido sem rolagem
    setDrawerHeight((h) => Math.max(h, 470));
    if (!hintSeen) {
      setHintSeen(true);
      try {
        window.localStorage.setItem('fiscow.row_hint.v1', '1');
      } catch {
        // preferência só desta sessão
      }
    }
  };
  const dataNodes = nodes.filter((n) => n.type !== 'note');
  const activeNodeId =
    selectedNodeId && dataNodes.some((n) => n.id === selectedNodeId)
      ? selectedNodeId
      : (dataNodes[0]?.id ?? null);

  const summary = activeNodeId ? summaries[activeNodeId] : undefined;
  const dq = summary?.data_quality ?? null;

  const [tab, setTab] = useState<DataTab>('approved');
  const [page, setPage] = useState<AuditInspectionPage | null>(null);
  const [loading, setLoading] = useState(false);

  // Interatividade: busca global, filtros por coluna, ordenação, resize, seleção
  const [searchTerm, setSearchTerm] = useState('');
  const [columnFilters, setColumnFilters] = useState<Record<string, string[]>>({});
  const [openFilterCol, setOpenFilterCol] = useState<string | null>(null);
  const [filterPopoverPos, setFilterPopoverPos] = useState<{ top: number; left: number } | null>(
    null,
  );
  const [colFilterSearch, setColFilterSearch] = useState('');

  const [sortCol, setSortCol] = useState<string | null>(null);
  const [sortDir, setSortDir] = useState<SortDir>('asc');
  const [colWidths, setColWidths] = useState<Record<string, number>>({});
  const [selectedRowIdx, setSelectedRowIdx] = useState<number | null>(null);
  const [copiedNotice, setCopiedNotice] = useState<string | null>(null);
  const [drawerHeight, setDrawerHeight] = useState<number>(310);

  const resizeRef = useRef<{ col: string; startX: number; startW: number } | null>(null);
  const drawerResizeRef = useRef<{ startY: number; startH: number } | null>(null);
  const popoverRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (tab === 'quality' && !dq) {
      setTab('approved');
    }
  }, [tab, dq]);

  useEffect(() => {
    setSelectedRowIdx(null);
    setSortCol(null);
    setOpenFilterCol(null);
    setInsightOpen(false);
  }, [activeNodeId, tab, runId]);

  useEffect(() => {
    setColumnFilters({});
  }, [activeNodeId, runId]);

  // Fecha o filtro de coluna ao clicar fora ou com Esc
  useFecharAoClicarFora(Boolean(openFilterCol), popoverRef, () => setOpenFilterCol(null));

  const [loadingMore, setLoadingMore] = useState(false);
  const loadedRows = page?.rows.length ?? 0;
  const totalRows = page?.total ?? 0;
  const isPartial = loadedRows < totalRows;

  const loadMore = () => {
    if (!page || !runId || !activeNodeId || tab === 'quality' || loadingMore) return;
    setLoadingMore(true);
    fiscowApi
      .inspectNodeRecords(runId, activeNodeId, tab, ROWS_PER_LOAD, page.rows.length, revealPersonal)
      .then((res) =>
        setPage((prev) =>
          prev && prev.node_id === res.node_id && prev.kind === res.kind
            ? { ...prev, total: res.total, rows: [...prev.rows, ...res.rows] }
            : prev,
        ),
      )
      .catch(() => undefined)
      .finally(() => setLoadingMore(false));
  };

  useEffect(() => {
    if (!open || !runId || !activeNodeId || tab === 'quality') {
      setPage(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    fiscowApi
      .inspectNodeRecords(runId, activeNodeId, tab, ROWS_PER_LOAD, 0, revealPersonal)
      .then((res) => {
        if (!cancelled) setPage(res);
      })
      .catch(() => {
        if (!cancelled) setPage(null);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [open, runId, activeNodeId, tab, revealPersonal]);

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      if (resizeRef.current) {
        const { col, startX, startW } = resizeRef.current;
        const delta = e.clientX - startX;
        const nextW = Math.min(540, Math.max(76, startW + delta));
        setColWidths((prev) => ({ ...prev, [col]: nextW }));
      } else if (drawerResizeRef.current) {
        const { startY, startH } = drawerResizeRef.current;
        const deltaY = startY - e.clientY;
        setDrawerHeight(Math.min(620, Math.max(190, startH + deltaY)));
      }
    };
    const handleMouseUp = () => {
      resizeRef.current = null;
      drawerResizeRef.current = null;
    };
    window.addEventListener('mousemove', handleMouseMove);
    window.addEventListener('mouseup', handleMouseUp);
    return () => {
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseup', handleMouseUp);
    };
  }, []);

  const orderedCols = useMemo(() => (page ? orderColumns(page.columns) : []), [page]);

  const uniqueValuesForOpenCol = useMemo(() => {
    if (!page || !openFilterCol) return [];
    const set = new Set<string>();
    for (const row of page.rows) {
      set.add(formatCellValue(openFilterCol, row[openFilterCol]));
    }
    return Array.from(set).sort((a, b) => a.localeCompare(b, 'pt-BR', { numeric: true }));
  }, [page, openFilterCol]);

  const filteredPopoverValues = useMemo(() => {
    const q = colFilterSearch.trim().toLowerCase();
    if (!q) return uniqueValuesForOpenCol;
    return uniqueValuesForOpenCol.filter((val) => val.toLowerCase().includes(q));
  }, [uniqueValuesForOpenCol, colFilterSearch]);

  const activeFilterCount = Object.keys(columnFilters).length;

  const processedRows = useMemo(() => {
    if (!page) return [];
    let list = page.rows;

    // Filtros específicos por coluna
    const filterEntries = Object.entries(columnFilters);
    if (filterEntries.length > 0) {
      list = list.filter((row) =>
        filterEntries.every(([col, allowed]) => {
          const val = formatCellValue(col, row[col]);
          return allowed.includes(val);
        }),
      );
    }

    // Busca global
    const term = searchTerm.trim().toLowerCase();
    if (term) {
      list = list.filter((row) =>
        Object.values(row).some((val) => String(val ?? '').toLowerCase().includes(term)),
      );
    }

    if (!sortCol) return list;
    return [...list].sort((a, b) => {
      const va = a[sortCol];
      const vb = b[sortCol];
      if (va === vb) return 0;
      if (va === null || va === undefined) return 1;
      if (vb === null || vb === undefined) return -1;
      const cmp =
        typeof va === 'number' && typeof vb === 'number'
          ? va - vb
          : String(va).localeCompare(String(vb), 'pt-BR', { numeric: true });
      return sortDir === 'asc' ? cmp : -cmp;
    });
  }, [page, columnFilters, searchTerm, sortCol, sortDir]);

  const selectedRow =
    selectedRowIdx !== null ? (processedRows[selectedRowIdx] as Record<string, unknown> | undefined) ?? null : null;
  const explainable = page ? page.rows.some((r) => rowIsExplainable(r)) : false;

  // Ctrl+C com o painel da linha aberto copia a linha inteira (com os títulos), pronta para o Excel.
  // Escuta na fase de captura para ter prioridade sobre o "copiar caixa" do canvas.
  useEffect(() => {
    if (!open || !insightOpen || !selectedRow) return;
    const onKey = (e: KeyboardEvent) => {
      if (!(e.ctrlKey || e.metaKey) || e.key.toLowerCase() !== 'c') return;
      if (isTextInput(e.target) || window.getSelection()?.toString()) return;
      e.preventDefault();
      e.stopPropagation();
      const header = orderedCols.map((c) => columnTitle(c)).join('\t');
      const values = orderedCols.map((c) => String(selectedRow[c] ?? '')).join('\t');
      void navigator.clipboard
        ?.writeText(`${header}\n${values}`)
        .then(() => {
          setCopiedNotice('Linha copiada (cole no Excel com Ctrl+V).');
          window.setTimeout(() => setCopiedNotice(null), 2200);
        })
        .catch(() => undefined);
    };
    window.addEventListener('keydown', onKey, true);
    return () => window.removeEventListener('keydown', onKey, true);
  }, [open, insightOpen, selectedRow, orderedCols]);

  const handleHeaderClick = (col: string) => {
    if (sortCol !== col) {
      setSortCol(col);
      setSortDir('asc');
    } else if (sortDir === 'asc') {
      setSortDir('desc');
    } else {
      setSortCol(null);
    }
  };

  const handleOpenColumnFilter = (col: string, event: React.MouseEvent<HTMLButtonElement>) => {
    event.stopPropagation();
    if (openFilterCol === col) {
      setOpenFilterCol(null);
      return;
    }
    const rect = event.currentTarget.getBoundingClientRect();
    const left = Math.min(window.innerWidth - 260, Math.max(12, rect.left - 140));
    const top = Math.min(window.innerHeight - 280, rect.bottom + 6);
    setFilterPopoverPos({ top, left });
    setColFilterSearch('');
    setOpenFilterCol(col);
  };

  const toggleColumnFilterValue = (col: string, value: string, allValues: string[]) => {
    setColumnFilters((prev) => {
      const current = prev[col] ?? allValues;
      const exists = current.includes(value);
      const next = exists ? current.filter((v) => v !== value) : [...current, value];
      if (next.length === allValues.length) {
        const clone = { ...prev };
        delete clone[col];
        return clone;
      }
      return { ...prev, [col]: next };
    });
  };

  const clearColumnFilter = (col: string) => {
    setColumnFilters((prev) => {
      const clone = { ...prev };
      delete clone[col];
      return clone;
    });
  };

  const handleCopyCell = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedNotice(`Copiado: "${text.slice(0, 42)}${text.length > 42 ? '…' : ''}"`);
      window.setTimeout(() => setCopiedNotice(null), 2200);
    } catch {
      // ignora
    }
  };

  if (!open) {
    return (
      <div className="flex h-9 shrink-0 items-center justify-between border-t border-brand-border bg-brand-surface px-4 text-xs">
        <button
          type="button"
          onClick={onToggle}
          className="inline-flex items-center gap-2 font-semibold text-brand-secondary hover:text-brand-primary"
        >
          <ChevronUp className="h-4 w-4 text-brand-primary" />
          <Table2 className="h-3.5 w-3.5 text-brand-primary" />
          <span>Painel de Dados &amp; Trilha de Exclusões</span>
          {summary && (
            <span className="rounded border border-brand-border bg-brand-background px-2 py-0.5 text-[11px] font-normal text-brand-muted">
              {summary.label}: {summary.approved_count} aprovados · {summary.excluded_count}{' '}
              excluídos
            </span>
          )}
        </button>

        <span className="text-[11px] text-brand-muted">
          {runId ? 'Clique para abrir a tabela' : 'Execute o fluxo para visualizar os registros'}
        </span>
      </div>
    );
  }

  return (
    <section
      // Em janelas baixas a tabela não toma o canvas inteiro (Spec 0024)
      style={{ height: `max(190px, min(${drawerHeight}px, calc(100vh - 330px)))` }}
      className="relative flex shrink-0 flex-col border-t border-brand-border bg-brand-surface select-none"
    >
      {/* Alça superior para redimensionar altura */}
      <div
        onMouseDown={(e) => {
          drawerResizeRef.current = { startY: e.clientY, startH: drawerHeight };
        }}
        title="Arraste para ajustar a altura da tabela"
        className="h-1.5 w-full cursor-row-resize bg-transparent transition hover:bg-brand-primary/40"
      />

      {/* Barra superior */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-brand-border px-3 py-1.5">
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={activeNodeId ?? ''}
            onChange={(e) => onSelectNode(e.target.value)}
            className="rounded-md border border-brand-border bg-brand-background px-2.5 py-1 text-xs font-semibold text-brand-secondary focus:border-brand-primary focus:outline-none"
          >
            {dataNodes.map((n) => (
              <option key={n.id} value={n.id}>
                {n.label}
              </option>
            ))}
          </select>

          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={() => setTab('approved')}
              className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-semibold transition ${
                tab === 'approved'
                  ? 'bg-status-approved-bg text-status-approved'
                  : 'text-brand-muted hover:bg-brand-background'
              }`}
            >
              <CheckCircle2 className="h-3.5 w-3.5" />
              Resultantes ({summary?.approved_count ?? 0})
            </button>

            <button
              type="button"
              onClick={() => setTab('excluded')}
              className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-semibold transition ${
                tab === 'excluded'
                  ? 'bg-status-excluded-bg text-status-excluded'
                  : 'text-brand-muted hover:bg-brand-background'
              }`}
            >
              <XCircle className="h-3.5 w-3.5" />
              Excluídos ({summary?.excluded_count ?? 0})
            </button>

            {dq && (
              <button
                type="button"
                onClick={() => setTab('quality')}
                className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-semibold transition ${
                  tab === 'quality'
                    ? 'bg-status-warning-bg text-status-warning'
                    : 'text-brand-muted hover:bg-brand-background'
                }`}
              >
                <AlertTriangle className="h-3.5 w-3.5" />
                Integridade ({dq.total_erros + dq.total_alertas})
              </button>
            )}
          </div>
        </div>

        <div className="flex items-center gap-1.5">
          {activeFilterCount > 0 && (
            <button
              type="button"
              onClick={() => setColumnFilters({})}
              className="inline-flex items-center gap-1 rounded-md bg-status-warning-bg px-2 py-1 text-[11px] font-semibold text-status-warning hover:opacity-90"
            >
              <X className="h-3 w-3" />
              Limpar filtros ({activeFilterCount})
            </button>
          )}

          {tab !== 'quality' && (
            <div className="relative">
              <Search className="pointer-events-none absolute left-2 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-brand-muted" />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Buscar na tabela..."
                className="w-40 rounded-md border border-brand-border bg-brand-background py-1 pl-7 pr-6 text-xs text-brand-text placeholder:text-brand-muted focus:border-brand-primary focus:outline-none sm:w-48"
              />
              {searchTerm && (
                <button
                  type="button"
                  onClick={() => setSearchTerm('')}
                  className="absolute right-1.5 top-1/2 -translate-y-1/2 text-brand-muted hover:text-brand-text"
                >
                  <X className="h-3 w-3" />
                </button>
              )}
            </div>
          )}

          {runId && activeNodeId && tab !== 'quality' && (
            <button
              type="button"
              onClick={() => onPublishToLake(activeNodeId, tab)}
              title="Salvar esta tabela como Parquet no Data Lake compartilhável"
              className="inline-flex items-center gap-1 rounded-md border border-brand-primary/50 bg-brand-background px-2.5 py-1 text-xs font-semibold text-brand-primary hover:bg-brand-primary hover:text-brand-on-primary"
            >
              <Database className="h-3.5 w-3.5" />
              <span className="hidden md:inline">Publicar no Lake</span>
            </button>
          )}

          <button
            type="button"
            onClick={onToggle}
            className="inline-flex items-center gap-1 rounded-md border border-brand-border bg-brand-background px-2 py-1 text-xs font-semibold text-brand-muted hover:text-brand-secondary"
          >
            <ChevronDown className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* KPI Strip compacto quando nó de Regra Fiscal */}
      {summary?.node_type === 'legal_rule_apply' && tab !== 'quality' && (
        <div className="grid grid-cols-4 gap-2 border-b border-brand-border bg-brand-background px-3 py-1.5 text-[11px]">
          <div className="flex items-center justify-between rounded-md border border-brand-border bg-brand-surface px-2.5 py-1">
            <span className="text-brand-muted">Base de cálculo</span>
            <strong className="font-mono text-brand-secondary">
              {fmtBrl(summary.metrics.total_base)}
            </strong>
          </div>
          <div className="flex items-center justify-between rounded-md border border-brand-border bg-brand-surface px-2.5 py-1">
            <span className="text-brand-muted">{String(summary.metrics.tributo ?? "Imposto")} na nota</span>
            <strong className="font-mono text-brand-secondary">
              {fmtBrl(summary.metrics.total_destacado)}
            </strong>
          </div>
          <div className="flex items-center justify-between rounded-md border border-brand-border bg-brand-surface px-2.5 py-1">
            <span className="text-brand-muted">{String(summary.metrics.tributo ?? "Imposto")} esperado</span>
            <strong className="font-mono text-brand-secondary">
              {fmtBrl(summary.metrics.total_esperado)}
            </strong>
          </div>
          <div className="flex items-center justify-between rounded-md border border-brand-border bg-brand-surface px-2.5 py-1">
            <span className="text-brand-muted">Diferença</span>
            <strong className="font-mono text-status-warning">
              {fmtBrl(summary.metrics.total_diferenca)}
            </strong>
          </div>
        </div>
      )}

      {runId && summary && tab !== 'quality' && (
        <ApprovalFunnel
          runId={runId}
          summary={summary}
          onShowApproved={() => {
            setTab('approved');
          }}
          onPickReason={(motivo) => {
            setTab('excluded');
            if (motivo) setColumnFilters({ motivo_exclusao: [motivo] });
          }}
        />
      )}

      {runId && tab !== 'quality' && explainable && !insightOpen && (
        <div className="flex items-center gap-2 border-b border-brand-border bg-brand-primary/10 px-3 py-1.5 text-[11px] text-brand-secondary">
          <MousePointerClick className="h-3.5 w-3.5 text-brand-primary" aria-hidden />
          <span>
            <strong>Dica:</strong> clique em qualquer linha para ver <strong>de onde ela veio</strong>
            {summary?.node_type === 'legal_rule_apply' && <> e <strong>como o imposto foi calculado</strong></>}.
          </span>
        </div>
      )}

      {/* Área da Tabela Interativa */}
      <div className="flex min-h-0 flex-1">
      <div className="min-w-0 flex-1 overflow-auto select-text">
        {tab === 'quality' && dq ? (
          <div className="space-y-2 p-3">
            {dq.issues.map((issue, idx) => (
              <div
                key={`${issue.codigo}-${idx}`}
                className={`flex items-start justify-between gap-3 rounded-lg border px-3 py-2 text-xs ${
                  issue.severidade === 'error'
                    ? 'border-status-excluded/30 bg-status-excluded-bg'
                    : 'border-status-warning/30 bg-status-warning-bg'
                }`}
              >
                <div>
                  <div
                    className={`font-bold ${
                      issue.severidade === 'error'
                        ? 'text-status-excluded'
                        : 'text-status-warning'
                    }`}
                  >
                    {issue.titulo}
                  </div>
                  <p className="mt-0.5 text-[11px] text-brand-text">{issue.descricao}</p>
                </div>
                <code className="shrink-0 rounded border border-brand-border bg-brand-surface px-2 py-0.5 text-[10px] text-brand-secondary">
                  {issue.codigo}
                </code>
              </div>
            ))}
          </div>
        ) : !runId ? (
          <div className="flex h-full items-center justify-center text-xs text-brand-muted">
            Clique em <strong className="mx-1 text-brand-secondary">Executar fluxo</strong> para
            explorar os registros desta ferramenta.
          </div>
        ) : loading ? (
          <div className="flex h-full items-center justify-center text-xs text-brand-muted">
            Carregando tabela...
          </div>
        ) : page && page.rows.length > 0 ? (
          <table className="w-max min-w-full table-fixed border-collapse text-[11.5px]">
            <thead className="sticky top-0 z-10 bg-brand-background shadow-[0_1px_0_0_var(--brand-border)]">
              <tr>
                <th className="w-10 border-r border-brand-border/60 px-2 py-2 text-center font-mono text-[10px] font-semibold text-brand-muted">
                  #
                </th>
                {orderedCols.map((col) => {
                  const width = colWidths[col] ?? defaultColumnWidth(col);
                  const isSorted = sortCol === col;
                  const hasFilter = Boolean(columnFilters[col]);
                  const numeric = isNumericColumn(col);
                  return (
                    <th
                      key={col}
                      style={{ width: `${width}px`, minWidth: `${width}px` }}
                      scope="col"
                      className={`group relative border-r border-brand-border/60 px-2 py-1.5 font-semibold tracking-wide text-brand-muted last:border-r-0 normal-case`}
                    >
                      <div className="flex items-center justify-between gap-1">
                        <button
                          type="button"
                          onClick={() => handleHeaderClick(col)}
                          className={`flex min-w-0 flex-1 items-center gap-1 text-[10.5px] transition hover:text-brand-secondary ${
                            numeric ? 'justify-end' : 'justify-start'
                          }`}
                          title={`Ordenar por "${columnTitle(col)}" (${officialColumnName(col)})`}
                        >
                          <span className="min-w-0 truncate">
                            {columnTitle(col)}
                            {codigoDiferente(col) && (
                              <span className="block truncate font-mono text-[9.5px] font-normal text-brand-muted/80">
                                {officialColumnName(col)}
                              </span>
                            )}
                          </span>
                          {isSorted ? (
                            sortDir === 'asc' ? (
                              <ArrowUp className="h-3 w-3 shrink-0 text-brand-primary" />
                            ) : (
                              <ArrowDown className="h-3 w-3 shrink-0 text-brand-primary" />
                            )
                          ) : (
                            <ArrowUpDown className="h-3 w-3 shrink-0 opacity-0 transition group-hover:opacity-55" />
                          )}
                        </button>

                        {/* "O que é esta coluna?" — explicação do glossário num ícone próprio */}
                        {glossaryForColumn(col) && <Term column={col} variant="icon" />}

                        {/* Botão de filtro na própria coluna (aparece ao passar o mouse ou quando filtrado) */}
                        <button
                          type="button"
                          onClick={(e) => handleOpenColumnFilter(col, e)}
                          title={`Filtrar coluna "${col}"`}
                          className={`shrink-0 rounded p-0.5 transition ${
                            hasFilter
                              ? 'bg-brand-primary/20 text-brand-primary opacity-100'
                              : openFilterCol === col
                                ? 'bg-brand-surface text-brand-secondary opacity-100'
                                : 'text-brand-muted opacity-0 hover:bg-brand-surface hover:text-brand-primary group-hover:opacity-100'
                          }`}
                        >
                          <Filter className="h-3 w-3" />
                        </button>
                      </div>

                      {/* Handle de redimensionamento da coluna */}
                      <div
                        onMouseDown={(e) => {
                          e.stopPropagation();
                          resizeRef.current = { col, startX: e.clientX, startW: width };
                        }}
                        title="Arraste para redimensionar coluna"
                        className="absolute right-0 top-0 h-full w-1.5 cursor-col-resize bg-transparent transition hover:bg-brand-primary"
                      />
                    </th>
                  );
                })}
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-border/70">
              {processedRows.length > 0 ? (
                processedRows.map((row, idx) => {
                  const isSelected = selectedRowIdx === idx;
                  return (
                    <tr
                      key={idx}
                      onClick={() => openInsight(idx)}
                      title="Clique para entender esta linha: de onde veio e como foi calculada"
                      className={`cursor-pointer transition-colors ${
                        isSelected
                          ? 'bg-brand-primary/15'
                          : idx % 2 === 1
                            ? 'bg-brand-background/35 hover:bg-brand-background/80'
                            : 'bg-brand-surface hover:bg-brand-background/80'
                      }`}
                    >
                      <td className="border-r border-brand-border/40 px-2 py-1.5 text-center font-mono text-[10px] text-brand-muted">
                        {idx + 1}
                      </td>
                      {orderedCols.map((col) => {
                        const formatted = formatCellValue(col, row[col]);
                        const numeric = isNumericColumn(col);
                        if (col === 'motivo_exclusao') {
                          return (
                            <td
                              key={col}
                              onDoubleClick={() => void handleCopyCell(formatted)}
                              title={`${formatted} (duplo clique para copiar)`}
                              className="truncate border-r border-brand-border/40 px-2.5 py-1.5 font-medium text-status-excluded last:border-r-0"
                            >
                              <span className="rounded bg-status-excluded-bg px-1.5 py-0.5">
                                {formatted}
                              </span>
                            </td>
                          );
                        }
                        if (col === 'situacao_fiscal') {
                          const ok = formatted === 'CONFORME';
                          const semDados = formatted === 'DADOS_INSUFICIENTES';
                          const shown = SITUACAO_TEXT[formatted] ?? formatted;
                          return (
                            <td
                              key={col}
                              title={`${formatted} (duplo clique para copiar)`}
                              onDoubleClick={() => void handleCopyCell(formatted)}
                              className="truncate border-r border-brand-border/40 px-2.5 py-1.5 last:border-r-0"
                            >
                              <span
                                className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                                  ok
                                    ? 'bg-status-approved-bg text-status-approved'
                                    : semDados
                                      ? 'border border-brand-border bg-brand-background text-brand-muted'
                                      : 'bg-status-warning-bg text-status-warning'
                                }`}
                              >
                                {shown}
                              </span>
                            </td>
                          );
                        }
                        return (
                          <td
                            key={col}
                            onDoubleClick={() => void handleCopyCell(formatted)}
                            title={`${formatted} (duplo clique para copiar)`}
                            className={`truncate border-r border-brand-border/40 px-2.5 py-1.5 text-brand-text last:border-r-0 ${
                              numeric ? 'text-right font-mono' : ''
                            } ${col === 'chave_nfe' || col === 'cfop' || col === 'ncm' ? 'font-mono' : ''}`}
                          >
                            {formatted}
                          </td>
                        );
                      })}
                    </tr>
                  );
                })
              ) : (
                <tr>
                  <td
                    colSpan={orderedCols.length + 1}
                    className="py-8 text-center text-xs text-brand-muted"
                  >
                    Nenhuma linha corresponde aos filtros ativos.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        ) : (
          <div className="flex h-full items-center justify-center text-xs text-brand-muted">
            {tab === 'approved'
              ? 'Nenhum registro aprovado nesta ferramenta.'
              : 'Nenhum registro excluído nesta ferramenta.'}
          </div>
        )}
      </div>
      {insightOpen && selectedRow && runId && (
        <RowInsightPanel
          runId={runId}
          row={selectedRow}
          rowLabel={describeRow(selectedRow)}
          onClose={() => setInsightOpen(false)}
        />
      )}
      </div>

      {/* Popover de Filtro por Coluna */}
      {openFilterCol && filterPopoverPos && (
        <div
          ref={popoverRef}
          style={{ top: `${filterPopoverPos.top}px`, left: `${filterPopoverPos.left}px` }}
          className="fixed z-50 flex w-60 flex-col overflow-hidden rounded-xl border border-brand-border bg-brand-surface shadow-2xl"
        >
          <div className="flex items-center justify-between border-b border-brand-border bg-brand-background px-3 py-2 text-[11px]">
            <span className="truncate font-bold text-brand-secondary">
              Filtrar: <code>{openFilterCol}</code>
            </span>
            <button
              type="button"
              onClick={() => setOpenFilterCol(null)}
              className="text-brand-muted hover:text-brand-text"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="border-b border-brand-border p-2">
            <input
              type="text"
              value={colFilterSearch}
              onChange={(e) => setColFilterSearch(e.target.value)}
              placeholder="Buscar valor..."
              autoFocus
              className="w-full rounded-md border border-brand-border bg-brand-background px-2 py-1 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
            />
          </div>

          <div className="max-h-44 space-y-0.5 overflow-y-auto p-1.5 text-xs">
            {filteredPopoverValues.map((val) => {
              const selectedList = columnFilters[openFilterCol] ?? uniqueValuesForOpenCol;
              const checked = selectedList.includes(val);
              return (
                <button
                  key={val}
                  type="button"
                  onClick={() =>
                    toggleColumnFilterValue(openFilterCol, val, uniqueValuesForOpenCol)
                  }
                  className="flex w-full items-center gap-2 rounded-md px-2 py-1 text-left text-[11px] text-brand-text hover:bg-brand-background"
                >
                  {checked ? (
                    <CheckSquare className="h-3.5 w-3.5 shrink-0 text-brand-primary" />
                  ) : (
                    <Square className="h-3.5 w-3.5 shrink-0 text-brand-muted" />
                  )}
                  <span className="truncate">{val}</span>
                </button>
              );
            })}
          </div>

          <div className="flex items-center justify-between border-t border-brand-border bg-brand-background px-2.5 py-1.5 text-[11px]">
            <button
              type="button"
              onClick={() => clearColumnFilter(openFilterCol)}
              className="font-semibold text-brand-primary hover:underline"
            >
              Selecionar todos
            </button>
            <button
              type="button"
              onClick={() => setColumnFilters((p) => ({ ...p, [openFilterCol]: [] }))}
              className="font-semibold text-brand-muted hover:text-brand-secondary"
            >
              Desmarcar
            </button>
          </div>
        </div>
      )}

      {/* Amostra: a tabela mostra só as linhas carregadas (Spec 0015) */}
      {page && isPartial && (
        <div
          role="status"
          className="flex flex-wrap items-center justify-between gap-2 border-t border-status-warning/40 bg-status-warning-bg px-3 py-1.5 text-[11px] text-status-warning"
        >
          <span>
            <strong>
              Mostrando as primeiras {loadedRows.toLocaleString('pt-BR')} de{' '}
              {totalRows.toLocaleString('pt-BR')} linhas.
            </strong>{' '}
            A busca, os filtros e a ordenação desta tabela valem só para as linhas carregadas. Para
            filtrar todas, use a ferramenta Filtro no fluxo ou exporte a planilha CSV.
          </span>
          <button
            type="button"
            onClick={loadMore}
            disabled={loadingMore}
            className="shrink-0 rounded border border-status-warning/50 bg-brand-surface px-2 py-0.5 font-semibold text-brand-secondary hover:bg-brand-background disabled:opacity-50"
          >
            {loadingMore
              ? 'Carregando...'
              : `Carregar mais ${Math.min(ROWS_PER_LOAD, totalRows - loadedRows).toLocaleString('pt-BR')}`}
          </button>
        </div>
      )}

      {/* Rodapé informativo */}
      <div className="flex items-center justify-between border-t border-brand-border bg-brand-background px-3 py-1 text-[11px]">
        <div className="flex items-center gap-2">
          <span
            className="rounded bg-status-approved-bg px-2 py-0.5 font-semibold text-status-approved"
            title={
              isPartial
                ? `${loadedRows} linhas carregadas de ${totalRows}; ${processedRows.length} visíveis com a busca e os filtros atuais`
                : undefined
            }
          >
            {processedRows.length} de {totalRows} linhas
            {isPartial ? ` (${loadedRows} carregadas)` : ''}
          </span>
          {page && (
            <span className="rounded border border-brand-border bg-brand-surface px-2 py-0.5 text-brand-muted">
              {page.columns.length} colunas
            </span>
          )}
          {copiedNotice && (
            <span className="inline-flex items-center gap-1 text-brand-primary">
              <Copy className="h-3 w-3" />
              {copiedNotice}
            </span>
          )}
        </div>
        <span className="hidden text-brand-muted sm:inline">
          Passe o mouse na coluna para filtrar · Clique para ordenar · Arraste bordas para
          redimensionar
        </span>
      </div>
    </section>
  );
};
