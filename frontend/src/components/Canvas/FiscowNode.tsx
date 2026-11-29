import React from 'react';
import { Handle, Position, type NodeProps } from '@xyflow/react';
import {
  AlertTriangle,
  FileText,
  FileUp,
  Filter,
  Scale,
  StickyNote,
} from 'lucide-react';
import type {
  FilterCondition,
  NodeDefinition,
  NodeExecutionSummary,
  NodeType,
} from '../../types/fiscow';

export interface FiscowFlowNodeData extends Record<string, unknown> {
  definition: NodeDefinition;
  summary?: NodeExecutionSummary;
  onDoubleClickNode?: (nodeId: string) => void;
}

const NODE_STYLE: Record<
  NodeType,
  { subtitle: string; icon: React.ReactNode; accentClass: string }
> = {
  ingest_nfe_xml: {
    subtitle: 'XML NF-e',
    icon: <FileUp className="h-3.5 w-3.5" />,
    accentClass: 'border-l-brand-primary',
  },
  audit_filter: {
    subtitle: 'Filtro Auditável',
    icon: <Filter className="h-3.5 w-3.5" />,
    accentClass: 'border-l-status-warning',
  },
  legal_rule_apply: {
    subtitle: 'Regra YAML',
    icon: <Scale className="h-3.5 w-3.5" />,
    accentClass: 'border-l-brand-accent',
  },
  dossier_export: {
    subtitle: 'Dossiê',
    icon: <FileText className="h-3.5 w-3.5" />,
    accentClass: 'border-l-status-approved',
  },
  note: {
    subtitle: 'Anotação',
    icon: <StickyNote className="h-3.5 w-3.5" />,
    accentClass: 'border-l-status-warning',
  },
};

function getCompactSubtitle(definition: NodeDefinition): string {
  if (definition.type === 'ingest_nfe_xml') {
    const src = String(definition.config.source_dir ?? 'fixtures/nfe');
    const clean = src.replace(/\\/g, '/');
    const parts = clean.split('/').filter(Boolean);
    return parts.length > 2 ? `.../${parts.slice(-2).join('/')}` : clean;
  }
  if (definition.type === 'audit_filter') {
    const conds = (definition.config.conditions as FilterCondition[] | undefined) ?? [];
    return conds.length === 1 ? '1 condição' : `${conds.length} condições`;
  }
  if (definition.type === 'legal_rule_apply') {
    return String(definition.config.rule_pack ?? 'exemplo_revisao_icms');
  }
  if (definition.type === 'dossier_export') {
    return 'HTML + Markdown';
  }
  return '';
}

export const FiscowNode: React.FC<NodeProps> = ({ data, selected }) => {
  const nodeData = data as FiscowFlowNodeData;
  const { definition, summary, onDoubleClickNode } = nodeData;

  // Bloco de Anotação estilo post-it do Taxcel Studio
  if (definition.type === 'note') {
    return (
      <div
        onDoubleClick={() => onDoubleClickNode?.(definition.id)}
        className={`w-[200px] rounded-lg border px-3 py-2.5 shadow-card transition-all ${
          selected
            ? 'border-status-warning ring-2 ring-status-warning/40'
            : 'border-status-warning/40 hover:border-status-warning'
        } bg-status-warning-bg`}
      >
        <div className="mb-1 flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-status-warning">
          <StickyNote className="h-3 w-3" />
          <span className="truncate">{definition.label || 'Nota'}</span>
        </div>
        <p className="whitespace-pre-wrap text-[11px] leading-snug text-brand-text line-clamp-4">
          {definition.descricao_simples || 'Clique para escrever uma anotação...'}
        </p>
      </div>
    );
  }

  const style = NODE_STYLE[definition.type];
  const dqCount =
    (summary?.data_quality?.total_erros ?? 0) + (summary?.data_quality?.total_alertas ?? 0);
  const compactSub = getCompactSubtitle(definition);

  return (
    <div
      onDoubleClick={() => onDoubleClickNode?.(definition.id)}
      className="group relative flex flex-col items-start"
    >
      {/* Rótulo compacto flutuando logo acima da caixa (estilo Taxcel Studio) */}
      <div className="mb-1 max-w-[186px] truncate px-0.5 text-[11px] font-semibold text-brand-secondary">
        {definition.label}
      </div>

      {/* Caixa compacta */}
      <div
        className={`relative w-[186px] rounded-lg border border-l-[3px] bg-brand-surface px-2.5 py-2 shadow-card transition-all ${
          style.accentClass
        } ${
          selected
            ? 'border-brand-primary ring-2 ring-brand-primary/35'
            : 'border-brand-border hover:border-brand-accent/70'
        }`}
      >
        {definition.type !== 'ingest_nfe_xml' && (
          <Handle
            type="target"
            position={Position.Left}
            className="!-left-[6px] !h-2.5 !w-2.5 !border-2 !border-brand-surface !bg-brand-primary"
          />
        )}

        <div className="flex items-center justify-between gap-1.5">
          <div className="flex min-w-0 items-center gap-1.5">
            <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded bg-brand-background text-brand-primary border border-brand-border">
              {style.icon}
            </span>
            <div className="min-w-0">
              <div className="truncate text-[11px] font-semibold leading-tight text-brand-text">
                {style.subtitle}
              </div>
              <div className="truncate text-[10px] leading-tight text-brand-muted">
                {compactSub}
              </div>
            </div>
          </div>

          {dqCount > 0 && (
            <span
              title={`${dqCount} achado(s) de Data Quality`}
              className="inline-flex shrink-0 items-center gap-0.5 rounded bg-status-warning-bg px-1 py-0.5 text-[10px] font-bold text-status-warning"
            >
              <AlertTriangle className="h-2.5 w-2.5" />
              {dqCount}
            </span>
          )}
        </div>

        {/* Rodapé discreto com contadores de auditoria */}
        {summary && (
          <div className="mt-1.5 flex items-center justify-between border-t border-brand-border/80 pt-1 text-[10px]">
            <span className="font-semibold text-status-approved">
              ✓ {summary.approved_count}
            </span>
            <span
              className={
                summary.excluded_count > 0
                  ? 'font-semibold text-status-excluded'
                  : 'text-brand-muted'
              }
            >
              ✕ {summary.excluded_count} excl.
            </span>
          </div>
        )}

        {definition.type !== 'dossier_export' && (
          <Handle
            type="source"
            position={Position.Right}
            className="!-right-[6px] !h-2.5 !w-2.5 !border-2 !border-brand-surface !bg-brand-primary"
          />
        )}
      </div>
    </div>
  );
};
