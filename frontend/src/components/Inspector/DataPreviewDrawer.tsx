import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Copy,
  Database,
  Search,
  Table2,
  X,
  XCircle,
} from 'lucide-react';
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
  'icms_esperado',
  'diferenca_icms',
  'situacao_fiscal',
  'regra_id',
  'chave_nfe',
  'arquivo',
];

function defaultColumnWidth(col: string): number {
  if (col === 'motivo_exclusao') return 290;
  if (col === 'chave_nfe') return 245;
  if (col === 'x_prod' || col === 'razao_emit' || col === 'razao_dest') return 210;
  if (col === 'arquivo' || col === 'dispositivo_legal') return 200;
  if (col === 'regra_id' || col === 'situacao_fiscal') return 155;
  if (col.startsWith('v_') || col.includes('icms') || col.includes('total_')) return 120;
  if (col === 'cfop' || col === 'uf_emit' || col === 'uf_dest' || col === 'n_item') return 86;
  return 130;
}

function isNumericColumn(col: string): boolean {
  return (
    col.startsWith('v_') ||
    col.startsWith('total_') ||
    col.includes('icms_esperado') ||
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
      column.includes('icms_esperado') ||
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
}) => {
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

  // Interatividade da tabela: busca, ordenação, largura das colunas, linha selecionada e altura
  const [searchTerm, setSearchTerm] = useState('');
  const [sortCol, setSortCol] = useState<string | null>(null);
  const [sortDir, setSortDir] = useState<SortDir>('asc');
  const [colWidths, setColWidths] = useState<Record<string, number>>({});
  const [selectedRowIdx, setSelectedRowIdx] = useState<number | null>(null);
  const [copiedNotice, setCopiedNotice] = useState<string | null>(null);
  const [drawerHeight, setDrawerHeight] = useState<number>(300);

  const resizeRef = useRef<{ col: string; startX: number; startW: number } | null>(null);
  const drawerResizeRef = useRef<{ startY: number; startH: number } | null>(null);

  useEffect(() => {
    if (tab === 'quality' && !dq) {
      setTab('approved');
    }
  }, [tab, dq]);

  useEffect(() => {
    setSelectedRowIdx(null);
    setSortCol(null);
  }, [activeNodeId, tab, runId]);

  useEffect(() => {
    if (!open || !runId || !activeNodeId || tab === 'quality') {
      setPage(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    fiscowApi
      .inspectNodeRecords(runId, activeNodeId, tab, 200, 0)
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
  }, [open, runId, activeNodeId, tab]);

  // Listeners globais de mouse para redimensionar colunas e altura da gaveta
  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      if (resizeRef.current) {
        const { col, startX, startW } = resizeRef.current;
        const delta = e.clientX - startX;
        const nextW = Math.min(540, Math.max(70, startW + delta));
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

  const processedRows = useMemo(() => {
    if (!page) return [];
    const term = searchTerm.trim().toLowerCase();
    let list = page.rows;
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
  }, [page, searchTerm, sortCol, sortDir]);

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

  const handleCopyCell = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedNotice(`Copiado: "${text.slice(0, 42)}${text.length > 42 ? '…' : ''}"`);
      window.setTimeout(() => setCopiedNotice(null), 2200);
    } catch {
      // ignora se clipboard não permitido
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
          {runId ? `Execução: ${runId}` : 'Execute o fluxo para visualizar os registros'}
        </span>
      </div>
    );
  }

  return (
    <section
      style={{ height: `${drawerHeight}px` }}
      className="flex shrink-0 flex-col border-t border-brand-border bg-brand-surface select-none"
    >
      {/* Alça superior para redimensionar altura da gaveta */}
      <div
        onMouseDown={(e) => {
          drawerResizeRef.current = { startY: e.clientY, startH: drawerHeight };
        }}
        title="Arraste para ajustar a altura da tabela"
        className="h-1.5 w-full cursor-row-resize bg-transparent transition hover:bg-brand-primary/40"
      />

      {/* Barra superior interativa */}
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
          {tab !== 'quality' && (
            <div className="relative">
              <Search className="pointer-events-none absolute left-2 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-brand-muted" />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Filtrar linhas..."
                className="w-40 rounded-md border border-brand-border bg-brand-background py-1 pl-7 pr-6 text-xs text-brand-text placeholder:text-brand-muted focus:border-brand-primary focus:outline-none sm:w-52"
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
              className="inline-flex items-center gap-1 rounded-md border border-brand-primary/50 bg-brand-background px-2.5 py-1 text-xs font-semibold text-brand-primary hover:bg-brand-primary hover:text-brand-background"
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
            <span className="text-brand-muted">Base ICMS</span>
            <strong className="font-mono text-brand-secondary">
              {fmtBrl(summary.metrics.total_bc_icms)}
            </strong>
          </div>
          <div className="flex items-center justify-between rounded-md border border-brand-border bg-brand-surface px-2.5 py-1">
            <span className="text-brand-muted">ICMS Nota</span>
            <strong className="font-mono text-brand-secondary">
              {fmtBrl(summary.metrics.total_icms_destacado)}
            </strong>
          </div>
          <div className="flex items-center justify-between rounded-md border border-brand-border bg-brand-surface px-2.5 py-1">
            <span className="text-brand-muted">ICMS Regra</span>
            <strong className="font-mono text-brand-secondary">
              {fmtBrl(summary.metrics.total_icms_esperado)}
            </strong>
          </div>
          <div className="flex items-center justify-between rounded-md border border-brand-border bg-brand-surface px-2.5 py-1">
            <span className="text-brand-muted">Diferença</span>
            <strong className="font-mono text-status-warning">
              {fmtBrl(summary.metrics.total_diferenca_icms)}
            </strong>
          </div>
        </div>
      )}

      {/* Área da Tabela Interativa */}
      <div className="flex-1 overflow-auto select-text">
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
            explorar os registros desta caixa.
          </div>
        ) : loading ? (
          <div className="flex h-full items-center justify-center text-xs text-brand-muted">
            Carregando tabela...
          </div>
        ) : processedRows.length > 0 ? (
          <table className="w-max min-w-full table-fixed border-collapse text-[11.5px]">
            <thead className="sticky top-0 z-10 bg-brand-background shadow-[0_1px_0_0_var(--brand-border)]">
              <tr>
                <th className="w-10 border-r border-brand-border/60 px-2 py-2 text-center font-mono text-[10px] font-semibold text-brand-muted">
                  #
                </th>
                {orderedCols.map((col) => {
                  const width = colWidths[col] ?? defaultColumnWidth(col);
                  const isSorted = sortCol === col;
                  const numeric = isNumericColumn(col);
                  return (
                    <th
                      key={col}
                      style={{ width: `${width}px`, minWidth: `${width}px` }}
                      className="group relative border-r border-brand-border/60 px-2.5 py-2 font-semibold uppercase tracking-wide text-brand-muted last:border-r-0"
                    >
                      <button
                        type="button"
                        onClick={() => handleHeaderClick(col)}
                        className={`flex w-full items-center gap-1 text-[10.5px] transition hover:text-brand-secondary ${
                          numeric ? 'justify-end' : 'justify-between'
                        }`}
                        title="Clique para ordenar · Arraste a borda direita para redimensionar"
                      >
                        <span className="truncate">{col}</span>
                        {isSorted ? (
                          sortDir === 'asc' ? (
                            <ArrowUp className="h-3 w-3 shrink-0 text-brand-primary" />
                          ) : (
                            <ArrowDown className="h-3 w-3 shrink-0 text-brand-primary" />
                          )
                        ) : (
                          <ArrowUpDown className="h-3 w-3 shrink-0 opacity-0 transition group-hover:opacity-60" />
                        )}
                      </button>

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
              {processedRows.map((row, idx) => {
                const isSelected = selectedRowIdx === idx;
                return (
                  <tr
                    key={idx}
                    onClick={() => setSelectedRowIdx(isSelected ? null : idx)}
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
                        return (
                          <td
                            key={col}
                            onDoubleClick={() => void handleCopyCell(formatted)}
                            className="truncate border-r border-brand-border/40 px-2.5 py-1.5 last:border-r-0"
                          >
                            <span
                              className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                                ok
                                  ? 'bg-status-approved-bg text-status-approved'
                                  : 'bg-status-warning-bg text-status-warning'
                              }`}
                            >
                              {formatted}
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
              })}
            </tbody>
          </table>
        ) : (
          <div className="flex h-full items-center justify-center text-xs text-brand-muted">
            {searchTerm
              ? `Nenhuma linha encontrada para "${searchTerm}".`
              : tab === 'approved'
                ? 'Nenhum registro aprovado nesta caixa.'
                : 'Nenhum registro excluído nesta caixa.'}
          </div>
        )}
      </div>

      {/* Rodapé informativo */}
      <div className="flex items-center justify-between border-t border-brand-border bg-brand-background px-3 py-1 text-[11px]">
        <div className="flex items-center gap-2">
          <span className="rounded bg-status-approved-bg px-2 py-0.5 font-semibold text-status-approved">
            {processedRows.length} de {page?.total ?? 0} linhas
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
          Clique no cabeçalho para ordenar · Arraste bordas para redimensionar · Duplo clique copia
        </span>
      </div>
    </section>
  );
};
