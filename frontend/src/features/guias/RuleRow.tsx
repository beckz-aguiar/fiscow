/** Uma regra de validação com o texto oficial e os controles editáveis (ativa, severidade, tolerância). */
import React, { useState } from 'react';
import { ChevronDown, ChevronRight } from 'lucide-react';
import type { GuiaRegra, RegraEdicao, RuleSeverity } from '../../types/fiscow';

const SEVERITY_TEXT: Record<RuleSeverity, string> = {
  error: 'Erro',
  warning: 'Alerta',
  info: 'Aviso',
};

interface RuleRowProps {
  rule: GuiaRegra;
  saving: boolean;
  onChange: (id: string, edit: RegraEdicao) => void;
}

export const RuleRow: React.FC<RuleRowProps> = ({ rule, saving, onChange }) => {
  const [open, setOpen] = useState(false);
  const [tol, setTol] = useState(String(rule.tolerancia).replace('.', ','));
  const toggleId = `regra-${rule.id}`;

  return (
    <li className={`rounded-lg border p-2.5 ${rule.ativa ? 'border-brand-border bg-brand-surface' : 'border-dashed border-brand-border bg-brand-background opacity-75'}`}>
      <div className="flex flex-wrap items-center gap-2">
        <label htmlFor={toggleId} className="inline-flex cursor-pointer items-center gap-2">
          <input
            id={toggleId}
            type="checkbox"
            role="switch"
            checked={rule.ativa}
            disabled={saving}
            onChange={(e) => onChange(rule.id, { ativa: e.target.checked })}
            className="h-4 w-4 accent-[var(--brand-primary)]"
          />
          <span className="text-xs font-semibold text-brand-secondary">{rule.titulo}</span>
        </label>
        <span className="rounded bg-brand-background px-1.5 py-0.5 font-mono text-[10px] text-brand-muted">
          {rule.origem === 'guia' ? 'Guia Prático' : 'Fiscow'}
        </span>
        {rule.editada && (
          <span className="rounded bg-status-warning-bg px-1.5 py-0.5 text-[10px] font-semibold text-status-warning">
            editada
          </span>
        )}
        <span className="ml-auto inline-flex items-center gap-1.5">
          <label className="text-[11px] text-brand-muted">
            <span className="sr-only">Severidade</span>
            <select
              value={rule.severidade}
              disabled={saving || !rule.ativa}
              onChange={(e) => onChange(rule.id, { severidade: e.target.value as RuleSeverity })}
              className="rounded border border-brand-border bg-brand-background px-1.5 py-0.5 text-[11px] text-brand-text"
            >
              {Object.entries(SEVERITY_TEXT).map(([v, t]) => (
                <option key={v} value={v}>
                  {t}
                </option>
              ))}
            </select>
          </label>
          {rule.tipo === 'soma_filhos' && (
            <label className="inline-flex items-center gap-1 text-[11px] text-brand-muted">
              tolerância R$
              <input
                value={tol}
                disabled={saving || !rule.ativa}
                onChange={(e) => setTol(e.target.value)}
                onBlur={() => {
                  const n = Number(tol.replace(',', '.'));
                  if (Number.isFinite(n) && n >= 0 && n !== rule.tolerancia) onChange(rule.id, { tolerancia: n });
                  else setTol(String(rule.tolerancia).replace('.', ','));
                }}
                inputMode="decimal"
                className="w-16 rounded border border-brand-border bg-brand-background px-1.5 py-0.5 text-right text-[11px] text-brand-text"
              />
            </label>
          )}
        </span>
      </div>
      <p className="mt-1 pl-6 text-[11.5px] leading-snug text-brand-text">{rule.explicacao}</p>
      {rule.texto_oficial && (
        <div className="mt-1 pl-6">
          <button
            type="button"
            onClick={() => setOpen((v) => !v)}
            aria-expanded={open}
            className="inline-flex items-center gap-0.5 text-[11px] font-semibold text-brand-primary hover:underline"
          >
            {open ? <ChevronDown className="h-3 w-3" aria-hidden /> : <ChevronRight className="h-3 w-3" aria-hidden />}
            Texto oficial do Guia
          </button>
          {open && (
            <blockquote className="mt-1 border-l-2 border-brand-primary/50 pl-2 text-[11px] leading-snug text-brand-muted">
              {rule.texto_oficial}
            </blockquote>
          )}
        </div>
      )}
    </li>
  );
};
