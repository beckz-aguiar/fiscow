import React, { useEffect } from 'react';
import { Handle, Position, useUpdateNodeInternals, type NodeProps } from '@xyflow/react';
import {
  AlertTriangle,
  Code2,
  Database,
  FileSpreadsheet,
  FileText,
  FileStack,
  FileUp,
  Filter,
  FolderTree,
  Layers,
  Scale,
  Server,
  StickyNote,
  X,
} from 'lucide-react';
import type {
  FilterCondition,
  NodeDefinition,
  NodeExecutionSummary,
  NodeType,
} from '../../types/fiscow';
import { NODE_TEXT } from '../../content/labels';
import { escrituracao, subtituloSped } from '../../features/sped/caixinha';
import { nodeNarrative } from '../../content/narratives';
import { useMode } from '../../features/mode/ModeContext';
import { toolDef } from '../../features/tools/catalog';
import { isIngest } from '../../features/input/ingest';
import { toolIssues } from '../../features/tools/completeness';

function toolIcon(type: NodeType): React.ReactNode {
  return toolDef(type)?.icon('h-3.5 w-3.5') ?? null;
}

export interface FiscowFlowNodeData extends Record<string, unknown> {
  definition: NodeDefinition;
  summary?: NodeExecutionSummary;
  onDoubleClickNode?: (nodeId: string) => void;
  /** Excluir só esta caixa (botão "x" que aparece ao passar o mouse). */
  onRemoveNode?: (nodeId: string) => void;
}

/** Botão "x" no canto da caixa: aparece ao passar o mouse ou ao focar com o teclado. */
const RemoveButton: React.FC<{ label: string; onRemove: () => void }> = ({ label, onRemove }) => (
  <button
    type="button"
    onClick={(e) => {
      e.stopPropagation();
      onRemove();
    }}
    onDoubleClick={(e) => e.stopPropagation()}
    aria-label={`Excluir a ferramenta "${label}"`}
    title="Excluir esta ferramenta"
    className="nodrag nopan absolute -right-2 -top-2 z-10 flex h-5 w-5 items-center justify-center rounded-full border border-brand-border bg-brand-surface text-brand-muted opacity-0 shadow-card transition hover:border-status-excluded hover:bg-status-excluded hover:text-white focus:opacity-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-status-excluded/50 group-hover:opacity-100"
  >
    <X className="h-3 w-3" aria-hidden />
  </button>
);

const NODE_STYLE: Record<
  NodeType,
  { subtitle: string; icon: React.ReactNode; accentClass: string }
> = {
  ingest_nfe_xml: {
    subtitle: 'XML NF-e',
    icon: <FileUp className="h-3.5 w-3.5" />,
    accentClass: 'border-l-brand-primary',
  },
  ingest_sped: {
    subtitle: 'Arquivo SPED',
    icon: <FolderTree className="h-3.5 w-3.5" />,
    accentClass: 'border-l-brand-primary',
  },
  ingest_database: {
    subtitle: 'Banco de dados',
    icon: <Server className="h-3.5 w-3.5" />,
    accentClass: 'border-l-brand-primary',
  },
  ingest_parquet: {
    subtitle: 'Arquivos Parquet',
    icon: <FileStack className="h-3.5 w-3.5" />,
    accentClass: 'border-l-brand-primary',
  },
  ingest_csv: {
    subtitle: 'Arquivos CSV',
    icon: <FileSpreadsheet className="h-3.5 w-3.5" />,
    accentClass: 'border-l-brand-primary',
  },
  formula: { subtitle: 'Fórmula', icon: toolIcon('formula'), accentClass: 'border-l-brand-accent' },
  select_columns: { subtitle: 'Selecionar colunas', icon: toolIcon('select_columns'), accentClass: 'border-l-brand-accent' },
  sort_rows: { subtitle: 'Ordenar', icon: toolIcon('sort_rows'), accentClass: 'border-l-status-warning' },
  rank_rows: { subtitle: 'Ranking', icon: toolIcon('rank_rows'), accentClass: 'border-l-brand-secondary' },
  union: { subtitle: 'Unir tabelas', icon: toolIcon('union'), accentClass: 'border-l-brand-accent' },
  data_cleaning: { subtitle: 'Limpeza de dados', icon: toolIcon('data_cleaning'), accentClass: 'border-l-brand-accent' },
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
  group_aggregate: {
    subtitle: 'Agrupar / Somar',
    icon: <Layers className="h-3.5 w-3.5" />,
    accentClass: 'border-l-brand-primary',
  },
  sql_transform: {
    subtitle: 'Consulta SQL',
    icon: <Code2 className="h-3.5 w-3.5" />,
    accentClass: 'border-l-brand-accent',
  },
  export_csv: {
    subtitle: 'Exportar CSV',
    icon: <FileSpreadsheet className="h-3.5 w-3.5" />,
    accentClass: 'border-l-status-approved',
  },
  lake_publish: {
    subtitle: 'Tabela tratada',
    icon: <Database className="h-3.5 w-3.5" />,
    accentClass: 'border-l-status-approved',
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
  if (definition.type === 'ingest_sped') {
    const src = String(definition.config.source_path ?? 'exemplo');
    const name =
      src === 'exemplo' ? 'arquivo de exemplo' : (src.replace(/\\/g, '/').split('/').pop() ?? src);
    return `${String(definition.config.registro ?? 'C170')} · ${name}`;
  }
  if (definition.type === 'ingest_database') {
    const db = String(definition.config.db_path ?? '').replace(/\\/g, '/').split('/').pop();
    const table = String(definition.config.table ?? '');
    return db ? `SQLite · ${db}${table ? ` · ${table}` : ''}` : 'SQLite · escolha o banco';
  }
  if (definition.type === 'ingest_parquet') {
    const src = String(definition.config.source_path ?? '').replace(/\\/g, '/');
    const nome = src.split('/').filter(Boolean).pop();
    return nome ? `Parquet · ${nome}` : 'Parquet · escolha o arquivo ou a pasta';
  }
  if (definition.type === 'ingest_csv') {
    const src = String(definition.config.source_path ?? '').replace(/\\/g, '/');
    const nome = src.split('/').filter(Boolean).pop();
    return nome ? `CSV · ${nome}` : 'CSV · escolha o arquivo ou a pasta';
  }
  if (definition.type === 'formula') {
    const fs = (definition.config.formulas as { coluna?: string }[] | undefined) ?? [];
    return fs.length ? fs.map((f) => f.coluna || '?').join(', ') : 'sem fórmulas';
  }
  if (definition.type === 'select_columns') {
    const cols = (definition.config.colunas as { manter?: boolean }[] | undefined) ?? [];
    return cols.length ? `${cols.filter((c) => c.manter !== false).length} coluna(s)` : 'colunas não escolhidas';
  }
  if (definition.type === 'sort_rows') {
    const crit = (definition.config.ordenacao as { coluna?: string; direcao?: string }[] | undefined) ?? [];
    return crit.length ? crit.map((k) => `${k.coluna || '?'} ${k.direcao === 'desc' ? '↓' : '↑'}`).join(', ') : 'sem critério';
  }
  if (definition.type === 'rank_rows') {
    const grupos = (definition.config.grupos as string[] | undefined) ?? [];
    const col = String(definition.config.coluna ?? '') || '?';
    return grupos.length ? `${col} por ${grupos.join(', ')}` : col;
  }
  if (definition.type === 'data_cleaning') {
    const ops = (definition.config.operacoes as unknown[] | undefined) ?? [];
    return `${ops.length} tratamento(s)`;
  }
  if (definition.type === 'audit_filter') {
    const conds = (definition.config.conditions as FilterCondition[] | undefined) ?? [];
    return conds.length === 1 ? '1 condição' : `${conds.length} condições`;
  }
  if (definition.type === 'legal_rule_apply') {
    return String(definition.config.rule_pack ?? 'exemplo_revisao_icms');
  }
  if (definition.type === 'group_aggregate') {
    const cols = (definition.config.group_by as string[] | undefined) ?? ['cfop', 'uf_dest'];
    return `por ${cols.join(', ')}`;
  }
  if (definition.type === 'sql_transform') {
    return 'DuckDB SELECT';
  }
  if (definition.type === 'export_csv') {
    return String(definition.config.filename ?? 'fiscow_export.csv');
  }
  if (definition.type === 'dossier_export') {
    return 'HTML + Markdown';
  }
  if (definition.type === 'lake_publish') {
    return `Lake: ${String(definition.config.table_name ?? 'tabela_tratada')}`;
  }
  return '';
}

export const FiscowNode: React.FC<NodeProps> = ({ data, selected }) => {
  const nodeData = data as FiscowFlowNodeData;
  const { definition, summary, onDoubleClickNode, onRemoveNode } = nodeData;
  const remove = onRemoveNode ? () => onRemoveNode(definition.id) : null;
  const { mode, isEssencial } = useMode();
  const updateNodeInternals = useUpdateNodeInternals();
  // A frase de resultado muda a altura da caixa: o React Flow precisa remedir as conexões
  useEffect(() => {
    updateNodeInternals(definition.id);
  }, [definition.id, summary, mode, updateNodeInternals]);

  if (definition.type === 'note') {
    return (
      <div
        onDoubleClick={() => onDoubleClickNode?.(definition.id)}
        className={`group relative w-[200px] rounded-lg border px-3 py-2.5 shadow-card transition-all ${
          selected
            ? 'border-status-warning ring-2 ring-status-warning/40'
            : 'border-status-warning/40 hover:border-status-warning'
        } bg-status-warning-bg`}
      >
        {remove && <RemoveButton label={definition.label || 'Nota'} onRemove={remove} />}
        <div className="mb-1 flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-status-warning">
          <StickyNote className="h-3 w-3" />
          <span className="truncate">{definition.label || 'Nota'}</span>
        </div>
        <p className="line-clamp-4 whitespace-pre-wrap text-[11px] leading-snug text-brand-text">
          {definition.descricao_simples || 'Clique para escrever uma anotação...'}
        </p>
      </div>
    );
  }

  const style = NODE_STYLE[definition.type];
  // Caixinha do SPED: mostra a escrituração do arquivo (0.3.3), não um tipo fixo
  const typeTitle =
    definition.type === 'ingest_sped' && escrituracao(definition.config)
      ? subtituloSped(definition.config)
      : NODE_TEXT[definition.type][mode].titulo;
  const narrative = nodeNarrative(summary);
  const dqCount =
    (summary?.data_quality?.total_erros ?? 0) + (summary?.data_quality?.total_alertas ?? 0);
  const compactSub = getCompactSubtitle(definition);
  const issues = toolIssues(definition);
  const hasOutputPort =
    definition.type !== 'dossier_export' &&
    definition.type !== 'export_csv' &&
    definition.type !== 'lake_publish';

  return (
    <div
      onDoubleClick={() => onDoubleClickNode?.(definition.id)}
      className="group relative flex flex-col items-start"
    >
      <div className="mb-1 max-w-[204px] truncate px-0.5 text-[11px] font-semibold text-brand-secondary">
        {definition.label}
      </div>

      <div
        className={`relative w-[204px] rounded-lg border border-l-[3px] bg-brand-surface px-2.5 py-2 shadow-card transition-all ${
          style.accentClass
        } ${
          selected
            ? 'border-brand-primary ring-2 ring-brand-primary/35'
            : 'border-brand-border hover:border-brand-accent/70'
        }`}
      >
        {remove && <RemoveButton label={definition.label} onRemove={remove} />}
        {!isIngest(definition.type) && (
          <Handle
            type="target"
            position={Position.Left}
            className="!-left-[5px] !top-[22px] !h-2 !w-2 !border !border-brand-surface !bg-brand-muted transition-colors group-hover:!bg-brand-primary"
          />
        )}

        <div className="flex items-center justify-between gap-1.5">
          <div className="flex min-w-0 items-center gap-1.5">
            <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded border border-brand-border bg-brand-background text-brand-primary">
              {style.icon}
            </span>
            <div className="min-w-0">
              <div className="truncate text-[11px] font-semibold leading-tight text-brand-text">
                {typeTitle}
              </div>
              <div className="truncate text-[10px] leading-tight text-brand-muted">
                {compactSub}
              </div>
            </div>
          </div>

          {issues.length > 0 && (
            <span
              title={`Configuração incompleta: ${issues.join(' ')}`}
              className="inline-flex shrink-0 items-center gap-0.5 rounded bg-status-warning-bg px-1 py-0.5 text-[10px] font-bold text-status-warning"
            >
              <AlertTriangle className="h-2.5 w-2.5" />
              Configurar
            </span>
          )}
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

        {summary && isEssencial && narrative && (
          <p
            title={narrative}
            className="mt-1.5 line-clamp-4 border-t border-brand-border/80 pt-1 text-[10.5px] leading-snug text-brand-text"
          >
            {narrative}
          </p>
        )}

        {summary && !isEssencial && (
          <div
            title={narrative ?? undefined}
            className="mt-1.5 flex items-center justify-between border-t border-brand-border/80 pt-1 text-[10px]"
          >
            <span className="font-semibold text-status-approved">✓ {summary.approved_count}</span>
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

        {hasOutputPort && (
          <Handle
            type="source"
            position={Position.Right}
            className="!-right-[5px] !top-[22px] !h-2 !w-2 !border !border-brand-surface !bg-brand-muted transition-colors group-hover:!bg-brand-primary"
          />
        )}
      </div>
    </div>
  );
};
