/** Funil de aprovação: entrada → seguiram → separados por motivo (Spec 0003, H5). */
import React, { useEffect, useState } from 'react';
import { fiscowApi } from '../../services/api';
import type { ExclusionReason, NodeExecutionSummary } from '../../types/fiscow';

interface ApprovalFunnelProps {
  runId: string;
  summary: NodeExecutionSummary;
  /** Clique num motivo filtra a aba Excluídos por esse motivo. */
  onPickReason: (motivo: string | null) => void;
  onShowApproved: () => void;
}

// Tons distintos para motivos diferentes, sempre acompanhados de texto (não só cor)
const REASON_SHADES = ['opacity-90', 'opacity-70', 'opacity-55', 'opacity-40'];

export const ApprovalFunnel: React.FC<ApprovalFunnelProps> = ({
  runId,
  summary,
  onPickReason,
  onShowApproved,
}) => {
  const [reasons, setReasons] = useState<ExclusionReason[]>([]);

  useEffect(() => {
    let cancelled = false;
    if (summary.excluded_count === 0) {
      setReasons([]);
      return;
    }
    fiscowApi
      .getExclusionReasons(runId, summary.node_id)
      .then((r) => {
        if (!cancelled) setReasons(r);
      })
      .catch(() => {
        if (!cancelled) setReasons([]);
      });
    return () => {
      cancelled = true;
    };
  }, [runId, summary.node_id, summary.excluded_count]);

  if (summary.excluded_count === 0) return null;

  const total = Math.max(summary.approved_count + summary.excluded_count, 1);
  const pct = (n: number) => `${(n / total) * 100}%`;
  const int = (n: number) => n.toLocaleString('pt-BR');

  return (
    <div
      className="flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-brand-border bg-brand-background px-3 py-1.5 text-[11px]"
      aria-label="Funil de aprovação"
    >
      <span className="font-semibold text-brand-secondary">
        {int(summary.input_count)} entraram
      </span>
      <div
        className="flex h-2.5 min-w-[160px] flex-1 overflow-hidden rounded-full bg-brand-surface"
        role="img"
        aria-label={`${int(summary.approved_count)} seguiram e ${int(summary.excluded_count)} foram separados`}
      >
        <div className="h-full bg-status-approved" style={{ width: pct(summary.approved_count) }} />
        {reasons.map((r, idx) => (
          <div
            key={`${r.regra_id}-${r.motivo}`}
            className={`h-full border-l border-brand-surface bg-status-excluded ${REASON_SHADES[idx % REASON_SHADES.length]}`}
            style={{ width: pct(r.quantidade) }}
          />
        ))}
      </div>
      <button
        type="button"
        onClick={onShowApproved}
        className="inline-flex items-center gap-1 rounded-full bg-status-approved-bg px-2 py-0.5 font-semibold text-status-approved hover:underline"
      >
        ✓ {int(summary.approved_count)} seguiram
      </button>
      {reasons.map((r, idx) => (
        <button
          key={`chip-${r.regra_id}-${r.motivo}`}
          type="button"
          onClick={() => onPickReason(r.motivo)}
          title={`Mostrar só os separados por: ${r.motivo}`}
          className="inline-flex max-w-[340px] items-center gap-1 rounded-full bg-status-excluded-bg px-2 py-0.5 font-semibold text-status-excluded hover:underline"
        >
          <span aria-hidden className={`h-2 w-2 shrink-0 rounded-full bg-status-excluded ${REASON_SHADES[idx % REASON_SHADES.length]}`} />
          <span className="truncate">
            ✕ {int(r.quantidade)} · {r.motivo}
          </span>
        </button>
      ))}
    </div>
  );
};
