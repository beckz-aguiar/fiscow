import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Database,
  Table2,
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
      column.includes('icms_esperado') ||
      column.includes('diferenca')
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

  useEffect(() => {
    if (tab === 'quality' && !dq) {
      setTab('approved');
    }
  }, [tab, dq]);

  useEffect(() => {
    if (!open || !runId || !activeNodeId || tab === 'quality') {
      setPage(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    fiscowApi
      .inspectNodeRecords(runId, activeNodeId, tab, 100, 0)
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
            <span className="rounded bg-brand-background px-2 py-0.5 text-[11px] font-normal text-brand-muted border border-brand-border">
              {summary.label}: {summary.approved_count} aprovados · {summary.excluded_count}{' '}
              excluídos
            </span>
          )}
        </button>

        <span className="text-[11px] text-brand-muted">
          {runId ? `Sessão DuckDB: ${runId}` : 'Execute o fluxo para visualizar os registros'}
        </span>
      </div>
    );
  }

  const orderedCols = page ? orderColumns(page.columns) : [];

  return (
    <section className="flex h-[38%] min-h-[220px] shrink-0 flex-col border-t border-brand-border bg-brand-surface">
      {/* Barra superior estilo Taxcel Studio */}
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
              Dados Resultantes ({summary?.approved_count ?? 0})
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
              Excluídos / Auditoria ({summary?.excluded_count ?? 0})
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
                Data Quality ({dq.total_erros + dq.total_alertas})
              </button>
            )}
          </div>
        </div>

        <div className="flex items-center gap-1.5">
          {runId && activeNodeId && tab !== 'quality' && (
            <button
              type="button"
              onClick={() => onPublishToLake(activeNodeId, tab)}
              title="Salvar esta tabela como Parquet no Data Lake compartilhável"
              className="inline-flex items-center gap-1 rounded-md border border-brand-primary/50 bg-brand-background px-2.5 py-1 text-xs font-semibold text-brand-primary hover:bg-brand-primary hover:text-brand-background"
            >
              <Database className="h-3.5 w-3.5" />
              Publicar no Lake
            </button>
          )}
          <button
            type="button"
            onClick={onToggle}
            className="inline-flex items-center gap-1 rounded-md border border-brand-border bg-brand-background px-2.5 py-1 text-xs font-semibold text-brand-muted hover:text-brand-secondary"
          >
            <ChevronDown className="h-3.5 w-3.5" />
            Recolher
          </button>
        </div>
      </div>

      {/* KPI Strip compacto (inspiração FlowBix) quando nó de Regra Fiscal */}
      {summary?.node_type === 'legal_rule_apply' && tab !== 'quality' && (
        <div className="grid grid-cols-4 gap-2 border-b border-brand-border bg-brand-background px-3 py-1.5 text-[11px]">
          <div className="flex items-center justify-between rounded border border-brand-border bg-brand-surface px-2.5 py-1">
            <span className="text-brand-muted">Base ICMS</span>
            <strong className="text-brand-secondary">
              {fmtBrl(summary.metrics.total_bc_icms)}
            </strong>
          </div>
          <div className="flex items-center justify-between rounded border border-brand-border bg-brand-surface px-2.5 py-1">
            <span className="text-brand-muted">ICMS Nota</span>
            <strong className="text-brand-secondary">
              {fmtBrl(summary.metrics.total_icms_destacado)}
            </strong>
          </div>
          <div className="flex items-center justify-between rounded border border-brand-border bg-brand-surface px-2.5 py-1">
            <span className="text-brand-muted">ICMS Regra</span>
            <strong className="text-brand-secondary">
              {fmtBrl(summary.metrics.total_icms_esperado)}
            </strong>
          </div>
          <div className="flex items-center justify-between rounded border border-brand-border bg-brand-surface px-2.5 py-1">
            <span className="text-brand-muted">Diferença</span>
            <strong className="text-status-warning">
              {fmtBrl(summary.metrics.total_diferenca_icms)}
            </strong>
          </div>
        </div>
      )}

      {/* Conteúdo tabular / Data Quality */}
      <div className="flex-1 overflow-auto">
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
                <code className="shrink-0 rounded bg-brand-surface px-2 py-0.5 text-[10px] text-brand-secondary border border-brand-border">
                  {issue.codigo}
                </code>
              </div>
            ))}
          </div>
        ) : !runId ? (
          <div className="flex h-full items-center justify-center text-xs text-brand-muted">
            Clique em <strong className="mx-1 text-brand-secondary">Executar fluxo</strong> para
            inspecionar os registros no DuckDB local.
          </div>
        ) : loading ? (
          <div className="flex h-full items-center justify-center text-xs text-brand-muted">
            Consultando registros no DuckDB...
          </div>
        ) : page && page.rows.length > 0 ? (
          <table className="min-w-full divide-y divide-brand-border text-[11px]">
            <thead className="sticky top-0 bg-brand-background">
              <tr>
                {orderedCols.map((col) => (
                  <th
                    key={col}
                    className="whitespace-nowrap px-3 py-1.5 text-left font-semibold uppercase tracking-wide text-brand-muted"
                  >
                    {col}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-border bg-brand-surface">
              {page.rows.map((row, idx) => (
                <tr key={idx} className="hover:bg-brand-background/70">
                  {orderedCols.map((col) => {
                    const formatted = formatCellValue(col, row[col]);
                    if (col === 'motivo_exclusao') {
                      return (
                        <td key={col} className="max-w-md px-3 py-1.5 font-medium text-status-excluded">
                          <span className="rounded bg-status-excluded-bg px-1.5 py-0.5">
                            {formatted}
                          </span>
                        </td>
                      );
                    }
                    if (col === 'situacao_fiscal') {
                      const ok = formatted === 'CONFORME';
                      return (
                        <td key={col} className="whitespace-nowrap px-3 py-1.5">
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
                      <td key={col} className="whitespace-nowrap px-3 py-1.5 text-brand-text">
                        {formatted}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div className="flex h-full items-center justify-center text-xs text-brand-muted">
            {tab === 'approved'
              ? 'Nenhum registro aprovado nesta caixa.'
              : 'Nenhum registro excluído nesta caixa.'}
          </div>
        )}
      </div>

      {/* Rodapé estilo Taxcel Studio */}
      <div className="flex items-center justify-between border-t border-brand-border bg-brand-background px-3 py-1 text-[11px]">
        <div className="flex items-center gap-2">
          <span className="rounded bg-status-approved-bg px-2 py-0.5 font-semibold text-status-approved">
            {page ? `${page.rows.length} de ${page.total} linhas` : '0 linhas'}
          </span>
          {page && (
            <span className="rounded border border-brand-border bg-brand-surface px-2 py-0.5 text-brand-muted">
              {page.columns.length} colunas
            </span>
          )}
        </div>
        <span className="text-brand-muted">
          {summary ? `${summary.duration_ms} ms · Polars + DuckDB` : 'Fiscow Engine'}
        </span>
      </div>
    </section>
  );
};
