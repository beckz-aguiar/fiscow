/**
 * "Entender esta linha" (Spec 0006, H5): abre ao clicar numa linha da tabela, com duas abas —
 * "De onde veio?" (caminho pelas caixas) e "Como foi calculado" (quando a linha tem conferência).
 */
import React, { useEffect, useState } from 'react';
import { Calculator, Route, X } from 'lucide-react';
import { CalculationView, canExplainCalculation } from './CalculationView';
import { LineageView } from './LineageView';

type Tab = 'origem' | 'calculo';

/** Chave de origem da linha: NF-e (chave + item) ou SPED (arquivo + linha). */
export function lineageKey(row: Record<string, unknown>): Record<string, string | number> | null {
  if (typeof row.chave_nfe === 'string' && typeof row.n_item === 'number') {
    return { chave_nfe: row.chave_nfe, n_item: row.n_item };
  }
  if (typeof row.arquivo === 'string' && typeof row.linha === 'number') {
    return { arquivo: row.arquivo, linha: row.linha };
  }
  return null;
}

export function rowIsExplainable(row: Record<string, unknown>): boolean {
  return lineageKey(row) !== null || canExplainCalculation(row);
}

interface RowInsightPanelProps {
  runId: string;
  row: Record<string, unknown>;
  rowLabel: string;
  onClose: () => void;
}

export const RowInsightPanel: React.FC<RowInsightPanelProps> = ({ runId, row, rowLabel, onClose }) => {
  const key = lineageKey(row);
  const hasCalc = canExplainCalculation(row);
  const [tab, setTab] = useState<Tab>(hasCalc ? 'calculo' : 'origem');

  useEffect(() => {
    if (tab === 'calculo' && !hasCalc) setTab('origem');
    if (tab === 'origem' && !key && hasCalc) setTab('calculo');
  }, [tab, hasCalc, key]);

  const tabs: { id: Tab; label: string; icon: React.ReactNode; enabled: boolean }[] = [
    { id: 'origem', label: 'De onde veio?', icon: <Route className="h-3.5 w-3.5" aria-hidden />, enabled: Boolean(key) },
    { id: 'calculo', label: 'Como foi calculado', icon: <Calculator className="h-3.5 w-3.5" aria-hidden />, enabled: hasCalc },
  ];

  return (
    <aside
      aria-label="Entender esta linha"
      className="flex h-full w-[440px] shrink-0 flex-col border-l border-brand-border bg-brand-surface"
    >
      <div className="flex items-start justify-between gap-2 border-b border-brand-border px-3 py-2">
        <div className="min-w-0">
          <h3 className="text-xs font-bold text-brand-secondary">Entender esta linha</h3>
          <p className="truncate text-[11px] text-brand-muted">{rowLabel}</p>
        </div>
        <button type="button" onClick={onClose} aria-label="Fechar painel" className="rounded p-1 text-brand-muted hover:bg-brand-background">
          <X className="h-3.5 w-3.5" />
        </button>
      </div>
      <div role="tablist" aria-label="Explicações da linha" className="flex gap-1 border-b border-brand-border px-2 pt-1.5">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={tab === t.id}
            disabled={!t.enabled}
            onClick={() => setTab(t.id)}
            title={t.enabled ? undefined : 'Não disponível para esta linha'}
            className={`inline-flex items-center gap-1.5 rounded-t-md border-b-2 px-2.5 py-1.5 text-[11.5px] font-semibold transition disabled:opacity-35 ${
              tab === t.id
                ? 'border-brand-primary text-brand-primary'
                : 'border-transparent text-brand-muted hover:text-brand-secondary'
            }`}
          >
            {t.icon}
            {t.label}
          </button>
        ))}
      </div>
      <div role="tabpanel" className="flex-1 overflow-y-auto p-3 text-xs">
        {tab === 'origem' && key && <LineageView runId={runId} rowKey={key} />}
        {tab === 'calculo' && hasCalc && <CalculationView row={row} runId={runId} />}
        {!key && !hasCalc && (
          <p className="text-brand-muted">
            Esta linha é um resumo (total de várias linhas), por isso não tem um caminho individual.
          </p>
        )}
      </div>
    </aside>
  );
};
