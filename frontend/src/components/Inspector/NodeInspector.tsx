import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  Database,
  Scale,
  XCircle,
} from 'lucide-react';
import { fiscowApi } from '../../services/api';
import type {
  AuditInspectionPage,
  NodeDefinition,
  NodeExecutionSummary,
} from '../../types/fiscow';

interface NodeInspectorProps {
  runId: string | null;
  node: NodeDefinition | null;
  summary?: NodeExecutionSummary;
  onUpdateNodeMeta: (
    nodeId: string,
    patch: {
      descricao_simples?: string;
      dispositivo_legal?: string;
      vigencia_inicio?: string;
      fonte?: string;
    },
  ) => void;
}

type InspectorTab = 'approved' | 'excluded' | 'quality' | 'legal';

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

export const NodeInspector: React.FC<NodeInspectorProps> = ({
  runId,
  node,
  summary,
  onUpdateNodeMeta,
}) => {
  const [activeTab, setActiveTab] = useState<InspectorTab>('approved');
  const [page, setPage] = useState<AuditInspectionPage | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!node) return;
    if (activeTab === 'quality' && !summary?.data_quality) {
      setActiveTab('approved');
    }
  }, [node, summary, activeTab]);

  useEffect(() => {
    if (!runId || !node || (activeTab !== 'approved' && activeTab !== 'excluded')) {
      setPage(null);
      return;
    }

    let cancelled = false;
    setLoading(true);
    setError(null);

    fiscowApi
      .inspectNodeRecords(runId, node.id, activeTab, 100, 0)
      .then((res) => {
        if (!cancelled) setPage(res);
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Erro ao consultar registros.');
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [runId, node, activeTab]);

  if (!node) {
    return (
      <div className="flex h-full items-center justify-center p-6 text-sm text-brand-muted">
        Clique em qualquer bloco no canvas acima para inspecionar os dados aprovados, a Trilha de
        Exclusões e a fundamentação legal.
      </div>
    );
  }

  const orderedCols = page ? orderColumns(page.columns) : [];
  const dq = summary?.data_quality ?? null;

  return (
    <div className="flex h-full flex-col bg-brand-surface">
      {/* Cabeçalho e Abas */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-brand-border px-4 py-2.5">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <Database className="h-4 w-4 text-brand-primary" />
            <h2 className="truncate text-sm font-bold text-brand-secondary">{node.label}</h2>
            {summary && (
              <span className="rounded-full bg-brand-background px-2 py-0.5 text-[11px] font-medium text-brand-muted border border-brand-border">
                {summary.duration_ms} ms
              </span>
            )}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => setActiveTab('approved')}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
              activeTab === 'approved'
                ? 'bg-status-approved-bg text-status-approved ring-1 ring-status-approved/30'
                : 'text-brand-muted hover:bg-brand-background'
            }`}
          >
            <CheckCircle2 className="h-3.5 w-3.5" />
            Dados Resultantes
            {summary && (
              <span className="rounded-full bg-brand-surface px-1.5 text-[11px]">
                {summary.approved_count}
              </span>
            )}
          </button>

          <button
            type="button"
            onClick={() => setActiveTab('excluded')}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
              activeTab === 'excluded'
                ? 'bg-status-excluded-bg text-status-excluded ring-1 ring-status-excluded/30'
                : 'text-brand-muted hover:bg-brand-background'
            }`}
          >
            <XCircle className="h-3.5 w-3.5" />
            Registros Excluídos (Auditoria)
            {summary && (
              <span className="rounded-full bg-brand-surface px-1.5 text-[11px]">
                {summary.excluded_count}
              </span>
            )}
          </button>

          {dq && (
            <button
              type="button"
              onClick={() => setActiveTab('quality')}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                activeTab === 'quality'
                  ? 'bg-status-warning-bg text-status-warning ring-1 ring-status-warning/30'
                  : 'text-brand-muted hover:bg-brand-background'
              }`}
            >
              <AlertTriangle className="h-3.5 w-3.5" />
              Data Quality ({dq.total_erros + dq.total_alertas})
            </button>
          )}

          <button
            type="button"
            onClick={() => setActiveTab('legal')}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
              activeTab === 'legal'
                ? 'bg-brand-primary text-brand-surface'
                : 'text-brand-muted hover:bg-brand-background'
            }`}
          >
            <BookOpen className="h-3.5 w-3.5" />
            Cartão Didático & Base Legal
          </button>
        </div>
      </div>

      {/* Conteúdo das Abas */}
      <div className="flex-1 overflow-auto p-4">
        {(activeTab === 'approved' || activeTab === 'excluded') && (
          <>
            {!runId ? (
              <div className="rounded-xl border border-dashed border-brand-border bg-brand-background p-6 text-center text-sm text-brand-muted">
                Execute o fluxo para consultar no DuckDB local os registros desta etapa.
              </div>
            ) : loading ? (
              <div className="p-6 text-center text-sm text-brand-muted">
                Consultando trilha determinística no DuckDB...
              </div>
            ) : error ? (
              <div className="rounded-xl bg-status-excluded-bg p-4 text-sm text-status-excluded">
                {error}
              </div>
            ) : page && page.rows.length > 0 ? (
              <div className="overflow-x-auto rounded-xl border border-brand-border">
                <table className="min-w-full divide-y divide-brand-border text-xs">
                  <thead className="bg-brand-background">
                    <tr>
                      {orderedCols.map((col) => (
                        <th
                          key={col}
                          className="whitespace-nowrap px-3 py-2 text-left font-semibold uppercase tracking-wide text-brand-muted"
                        >
                          {col}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-brand-border bg-brand-surface">
                    {page.rows.map((row, rIdx) => (
                      <tr key={rIdx} className="hover:bg-brand-background/70">
                        {orderedCols.map((col) => {
                          const raw = row[col];
                          const formatted = formatCellValue(col, raw);
                          if (col === 'motivo_exclusao') {
                            return (
                              <td
                                key={col}
                                className="max-w-md px-3 py-2 font-medium text-status-excluded"
                              >
                                <span className="rounded-md bg-status-excluded-bg px-2 py-0.5">
                                  {formatted}
                                </span>
                              </td>
                            );
                          }
                          if (col === 'situacao_fiscal') {
                            const isOk = formatted === 'CONFORME';
                            return (
                              <td key={col} className="whitespace-nowrap px-3 py-2">
                                <span
                                  className={`rounded-full px-2 py-0.5 font-bold ${
                                    isOk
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
                              className="whitespace-nowrap px-3 py-2 text-brand-text"
                            >
                              {formatted}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="rounded-xl border border-dashed border-brand-border bg-brand-background p-6 text-center text-sm text-brand-muted">
                {activeTab === 'approved'
                  ? 'Nenhum registro aprovado nesta etapa.'
                  : 'Nenhum registro foi descartado nesta etapa.'}
              </div>
            )}
          </>
        )}

        {activeTab === 'quality' && dq && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
              <div className="rounded-xl border border-brand-border bg-brand-background p-3">
                <div className="text-[11px] text-brand-muted">Arquivos XML</div>
                <div className="text-lg font-bold text-brand-secondary">{dq.arquivos_lidos}</div>
              </div>
              <div className="rounded-xl border border-brand-border bg-brand-background p-3">
                <div className="text-[11px] text-brand-muted">Notas Únicas</div>
                <div className="text-lg font-bold text-brand-secondary">{dq.notas_unicas}</div>
              </div>
              <div className="rounded-xl border border-brand-border bg-brand-background p-3">
                <div className="text-[11px] text-brand-muted">Itens Lidos</div>
                <div className="text-lg font-bold text-brand-secondary">{dq.itens_lidos}</div>
              </div>
              <div className="rounded-xl border border-brand-border bg-status-excluded-bg p-3">
                <div className="text-[11px] text-status-excluded">Erros Críticos</div>
                <div className="text-lg font-bold text-status-excluded">{dq.total_erros}</div>
              </div>
              <div className="rounded-xl border border-brand-border bg-status-warning-bg p-3">
                <div className="text-[11px] text-status-warning">Alertas</div>
                <div className="text-lg font-bold text-status-warning">{dq.total_alertas}</div>
              </div>
            </div>

            <div className="space-y-2">
              {dq.issues.map((issue, idx) => (
                <div
                  key={`${issue.codigo}-${idx}`}
                  className={`rounded-xl border p-3.5 ${
                    issue.severidade === 'error'
                      ? 'border-status-excluded/30 bg-status-excluded-bg'
                      : 'border-status-warning/30 bg-status-warning-bg'
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span
                      className={`text-xs font-bold ${
                        issue.severidade === 'error'
                          ? 'text-status-excluded'
                          : 'text-status-warning'
                      }`}
                    >
                      {issue.titulo}
                    </span>
                    <code className="rounded bg-brand-surface px-2 py-0.5 text-[11px] text-brand-secondary border border-brand-border">
                      {issue.codigo}
                    </code>
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-brand-text">{issue.descricao}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'legal' && (
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="space-y-3 rounded-xl border border-brand-border bg-brand-background p-4">
              <h3 className="text-xs font-bold uppercase tracking-wide text-brand-secondary">
                Cartão Didático do Bloco (Editável)
              </h3>
              <div>
                <label className="mb-1 block text-xs font-semibold text-brand-muted">
                  Descrição em Linguagem Simples
                </label>
                <textarea
                  rows={3}
                  value={node.descricao_simples}
                  onChange={(e) =>
                    onUpdateNodeMeta(node.id, { descricao_simples: e.target.value })
                  }
                  className="w-full rounded-lg border border-brand-border bg-brand-surface p-2.5 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-brand-muted">
                  Fundamentação Legal (Lei, Decreto, Artigo)
                </label>
                <input
                  type="text"
                  value={node.base_legal.dispositivo_legal}
                  onChange={(e) =>
                    onUpdateNodeMeta(node.id, { dispositivo_legal: e.target.value })
                  }
                  className="w-full rounded-lg border border-brand-border bg-brand-surface px-2.5 py-2 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-brand-muted">
                    Vigência Início
                  </label>
                  <input
                    type="text"
                    value={node.base_legal.vigencia_inicio ?? ''}
                    onChange={(e) =>
                      onUpdateNodeMeta(node.id, { vigencia_inicio: e.target.value })
                    }
                    placeholder="AAAA-MM-DD"
                    className="w-full rounded-lg border border-brand-border bg-brand-surface px-2.5 py-2 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-brand-muted">
                    Fonte / Pacote
                  </label>
                  <input
                    type="text"
                    value={node.base_legal.fonte ?? ''}
                    onChange={(e) => onUpdateNodeMeta(node.id, { fonte: e.target.value })}
                    className="w-full rounded-lg border border-brand-border bg-brand-surface px-2.5 py-2 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
                  />
                </div>
              </div>
              <p className="text-[11px] text-brand-muted">
                Alterações feitas aqui são refletidas no arquivo JSON do fluxo e no Dossiê gerado.
              </p>
            </div>

            <div className="space-y-3 rounded-xl border border-brand-border bg-brand-background p-4">
              <div className="flex items-center gap-2">
                <Scale className="h-4 w-4 text-brand-primary" />
                <h3 className="text-xs font-bold uppercase tracking-wide text-brand-secondary">
                  Regras Declarativas Vinculadas
                </h3>
              </div>

              {summary?.applied_rules && summary.applied_rules.length > 0 ? (
                <div className="space-y-2.5">
                  {summary.applied_rules.map((rule) => (
                    <div
                      key={rule.rule_id}
                      className="rounded-lg border border-brand-border bg-brand-surface p-3"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <strong className="text-xs text-brand-secondary">{rule.titulo}</strong>
                        <span className="rounded-full bg-status-approved-bg px-2 py-0.5 text-[11px] font-bold text-status-approved">
                          Alíq. {rule.aliquota_esperada}%
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-brand-muted">{rule.descricao_simples}</p>
                      <div className="mt-2 text-[11px] text-brand-text">
                        <strong>Base Legal:</strong> {rule.dispositivo_legal} ·{' '}
                        <strong>Vigência:</strong> {rule.vigencia_inicio}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs leading-relaxed text-brand-muted">
                  Este nó não aplica pacote de alíquotas YAML diretamente. As regras declarativas de
                  cálculo aparecem detalhadas no nó de <strong>Regra Fiscal (YAML)</strong> após a
                  execução do fluxo.
                </p>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
