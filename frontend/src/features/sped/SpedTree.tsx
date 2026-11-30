/**
 * Árvore pai → filho do SPED com carregamento sob demanda (Spec 0002, H2).
 * Padrão ARIA treeview: ↑/↓ movem, → expande/entra, ← recolhe/sobe, Home/End.
 */
import React, { useEffect, useMemo, useRef } from 'react';
import { AlertTriangle, ChevronDown, ChevronRight, Loader2 } from 'lucide-react';
import type { SpedTreeNode } from '../../types/fiscow';

export interface ChildrenState {
  nodes: SpedTreeNode[];
  total: number;
  loading: boolean;
}

interface VisibleRow {
  kind: 'node' | 'more';
  node?: SpedTreeNode;
  parent: number | null;
  depth: number;
  key: string;
}

interface SpedTreeProps {
  children: Map<number | null, ChildrenState>;
  expanded: Set<number>;
  selected: number | null;
  showCodes: boolean;
  onToggle: (node: SpedTreeNode) => void;
  onSelect: (node: SpedTreeNode) => void;
  onLoadMore: (parent: number | null) => void;
}

function flatten(
  childrenMap: Map<number | null, ChildrenState>,
  expanded: Set<number>,
): VisibleRow[] {
  const rows: VisibleRow[] = [];
  const walk = (parent: number | null, depth: number) => {
    const state = childrenMap.get(parent);
    if (!state) return;
    for (const node of state.nodes) {
      rows.push({ kind: 'node', node, parent, depth, key: `n${node.linha}` });
      if (expanded.has(node.linha)) walk(node.linha, depth + 1);
    }
    if (state.nodes.length < state.total) {
      rows.push({ kind: 'more', parent, depth, key: `more${parent ?? 'root'}` });
    }
  };
  walk(null, 0);
  return rows;
}

export const SpedTree: React.FC<SpedTreeProps> = ({
  children: childrenMap,
  expanded,
  selected,
  showCodes,
  onToggle,
  onSelect,
  onLoadMore,
}) => {
  const rows = useMemo(() => flatten(childrenMap, expanded), [childrenMap, expanded]);
  const itemRefs = useRef(new Map<number, HTMLDivElement>());

  useEffect(() => {
    if (selected === null) return;
    const el = itemRefs.current.get(selected);
    if (el && document.activeElement?.closest('[role="tree"]')) el.focus();
    el?.scrollIntoView?.({ block: 'nearest' });
  }, [selected]);

  const nodeRows = rows.filter((r) => r.kind === 'node');
  const indexOf = (linha: number) => nodeRows.findIndex((r) => r.node?.linha === linha);

  const handleKey = (e: React.KeyboardEvent, node: SpedTreeNode) => {
    const idx = indexOf(node.linha);
    const go = (target: number) => {
      const row = nodeRows[Math.max(0, Math.min(nodeRows.length - 1, target))];
      if (row?.node) onSelect(row.node);
    };
    switch (e.key) {
      case 'ArrowDown':
        go(idx + 1);
        break;
      case 'ArrowUp':
        go(idx - 1);
        break;
      case 'Home':
        go(0);
        break;
      case 'End':
        go(nodeRows.length - 1);
        break;
      case 'ArrowRight':
        if (node.filhos > 0 && !expanded.has(node.linha)) onToggle(node);
        else if (node.filhos > 0) go(idx + 1);
        break;
      case 'ArrowLeft':
        if (expanded.has(node.linha)) onToggle(node);
        else if (node.linha_pai !== null) {
          const parentRow = nodeRows.find((r) => r.node?.linha === node.linha_pai);
          if (parentRow?.node) onSelect(parentRow.node);
        }
        break;
      case 'Enter':
      case ' ':
        if (node.filhos > 0) onToggle(node);
        break;
      default:
        return;
    }
    e.preventDefault();
  };

  return (
    <div role="tree" aria-label="Registros do arquivo SPED" className="py-1 text-xs">
      {rows.map((row) => {
        if (row.kind === 'more') {
          const state = childrenMap.get(row.parent);
          return (
            <div key={row.key} style={{ paddingLeft: `${row.depth * 16 + 28}px` }} className="py-1">
              <button
                type="button"
                onClick={() => onLoadMore(row.parent)}
                disabled={state?.loading}
                className="text-[11px] font-semibold text-brand-primary hover:underline disabled:opacity-50"
              >
                {state?.loading
                  ? 'Carregando...'
                  : `Mostrar mais (${(state?.total ?? 0) - (state?.nodes.length ?? 0)} restantes)`}
              </button>
            </div>
          );
        }
        const node = row.node as SpedTreeNode;
        const isExpanded = expanded.has(node.linha);
        const isSelected = selected === node.linha;
        const loadingKids = isExpanded && childrenMap.get(node.linha)?.loading;
        return (
          <div
            key={row.key}
            ref={(el) => {
              if (el) itemRefs.current.set(node.linha, el);
              else itemRefs.current.delete(node.linha);
            }}
            role="treeitem"
            aria-level={row.depth + 1}
            aria-expanded={node.filhos > 0 ? isExpanded : undefined}
            aria-selected={isSelected}
            tabIndex={isSelected || (selected === null && row === rows[0]) ? 0 : -1}
            onClick={() => onSelect(node)}
            onKeyDown={(e) => handleKey(e, node)}
            style={{ paddingLeft: `${row.depth * 16 + 4}px` }}
            className={`flex cursor-pointer items-center gap-1.5 rounded-md py-1 pr-2 outline-none transition ${
              isSelected
                ? 'bg-brand-primary/15 ring-1 ring-brand-primary/40'
                : 'hover:bg-brand-background focus-visible:ring-2 focus-visible:ring-brand-primary/50'
            }`}
          >
            <button
              type="button"
              tabIndex={-1}
              aria-hidden
              onClick={(e) => {
                e.stopPropagation();
                if (node.filhos > 0) onToggle(node);
              }}
              className={`flex h-4 w-4 shrink-0 items-center justify-center text-brand-muted ${
                node.filhos > 0 ? 'hover:text-brand-primary' : 'invisible'
              }`}
            >
              {loadingKids ? (
                <Loader2 className="h-3 w-3 animate-spin" />
              ) : isExpanded ? (
                <ChevronDown className="h-3.5 w-3.5" />
              ) : (
                <ChevronRight className="h-3.5 w-3.5" />
              )}
            </button>
            <code className="shrink-0 rounded border border-brand-border bg-brand-background px-1 font-mono text-[10px] font-bold text-brand-secondary">
              {node.reg}
            </code>
            <span className="min-w-0 truncate text-brand-text">
              {node.rotulo}
              {showCodes && (
                <span className="ml-1.5 font-mono text-[10px] text-brand-muted">linha {node.linha}</span>
              )}
            </span>
            <span className="ml-auto flex shrink-0 items-center gap-1">
              {node.filhos > 0 && (
                <span className="text-[10px] text-brand-muted">
                  {node.filhos.toLocaleString('pt-BR')}
                </span>
              )}
              {node.alertas > 0 && (
                <span
                  title={`${node.alertas} alerta(s) neste registro`}
                  className="inline-flex items-center gap-0.5 rounded bg-status-excluded-bg px-1 text-[10px] font-bold text-status-excluded"
                >
                  <AlertTriangle className="h-2.5 w-2.5" aria-hidden />
                  {node.alertas}
                  <span className="sr-only"> alerta(s) neste registro</span>
                </span>
              )}
              {node.alertas_abaixo > 0 && !isExpanded && (
                <span
                  title={`${node.alertas_abaixo} alerta(s) nos registros abaixo`}
                  className="rounded bg-status-warning-bg px-1 text-[10px] font-semibold text-status-warning"
                >
                  {node.alertas_abaixo} abaixo
                </span>
              )}
            </span>
          </div>
        );
      })}
    </div>
  );
};
