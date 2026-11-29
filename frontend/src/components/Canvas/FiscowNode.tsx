import React from 'react';
import { Handle, Position, type NodeProps } from '@xyflow/react';
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  FileSpreadsheet,
  FileText,
  Filter,
  Scale,
  XCircle,
} from 'lucide-react';
import type { NodeDefinition, NodeExecutionSummary, NodeType } from '../../types/fiscow';

export interface FiscowFlowNodeData extends Record<string, unknown> {
  definition: NodeDefinition;
  summary?: NodeExecutionSummary;
}

const NODE_META: Record<NodeType, { badge: string; icon: React.ReactNode }> = {
  ingest_nfe_xml: {
    badge: 'Ingestão + Data Quality',
    icon: <FileSpreadsheet className="h-4 w-4" />,
  },
  audit_filter: {
    badge: 'Filtro Auditável',
    icon: <Filter className="h-4 w-4" />,
  },
  legal_rule_apply: {
    badge: 'Regra Fiscal (YAML)',
    icon: <Scale className="h-4 w-4" />,
  },
  dossier_export: {
    badge: 'Dossiê Didático',
    icon: <FileText className="h-4 w-4" />,
  },
};

export const FiscowNode: React.FC<NodeProps> = ({ data, selected }) => {
  const nodeData = data as FiscowFlowNodeData;
  const { definition, summary } = nodeData;
  const meta = NODE_META[definition.type];
  const dqIssuesCount =
    (summary?.data_quality?.total_erros ?? 0) + (summary?.data_quality?.total_alertas ?? 0);

  return (
    <div
      className={`w-[285px] rounded-2xl border bg-brand-surface p-3.5 shadow-card transition-all ${
        selected
          ? 'border-brand-primary ring-2 ring-brand-primary/30'
          : 'border-brand-border hover:border-brand-accent'
      }`}
    >
      {definition.type !== 'ingest_nfe_xml' && (
        <Handle
          type="target"
          position={Position.Left}
          className="!h-3 !w-3 !border-2 !border-brand-surface !bg-brand-primary"
        />
      )}

      <div className="mb-2 flex items-center justify-between gap-2">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-brand-background px-2.5 py-0.5 text-[11px] font-semibold text-brand-secondary border border-brand-border">
          <span className="text-brand-primary">{meta.icon}</span>
          {meta.badge}
        </span>

        {dqIssuesCount > 0 && (
          <span
            title="Achados no Data Quality Fiscal"
            className="inline-flex items-center gap-1 rounded-full bg-status-warning-bg px-2 py-0.5 text-[11px] font-bold text-status-warning"
          >
            <AlertTriangle className="h-3 w-3" />
            {dqIssuesCount}
          </span>
        )}
      </div>

      <h3 className="text-sm font-bold leading-snug text-brand-secondary">{definition.label}</h3>

      {definition.descricao_simples && (
        <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-brand-muted">
          {definition.descricao_simples}
        </p>
      )}

      {definition.base_legal.dispositivo_legal && (
        <div className="mt-2 flex items-center gap-1.5 text-[11px] text-brand-muted">
          <BookOpen className="h-3.5 w-3.5 shrink-0 text-brand-accent" />
          <span className="truncate">{definition.base_legal.dispositivo_legal}</span>
        </div>
      )}

      <div className="mt-3 border-t border-brand-border pt-2.5">
        {summary ? (
          <div className="flex flex-wrap items-center justify-between gap-1.5 text-[11px]">
            <span className="font-medium text-brand-muted">
              Entrada: <strong className="text-brand-text">{summary.input_count}</strong>
            </span>
            <div className="flex items-center gap-1.5">
              <span className="inline-flex items-center gap-1 rounded-full bg-status-approved-bg px-2 py-0.5 font-bold text-status-approved">
                <CheckCircle2 className="h-3 w-3" />
                {summary.approved_count} passaram
              </span>
              <span
                className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 font-bold ${
                  summary.excluded_count > 0
                    ? 'bg-status-excluded-bg text-status-excluded'
                    : 'bg-brand-background text-brand-muted border border-brand-border'
                }`}
              >
                <XCircle className="h-3 w-3" />
                {summary.excluded_count} excl.
              </span>
            </div>
          </div>
        ) : (
          <div className="text-[11px] text-brand-muted">
            Clique em <strong className="text-brand-secondary">Executar Fluxo</strong> para auditar
          </div>
        )}
      </div>

      {definition.type !== 'dossier_export' && (
        <Handle
          type="source"
          position={Position.Right}
          className="!h-3 !w-3 !border-2 !border-brand-surface !bg-brand-primary"
        />
      )}
    </div>
  );
};
