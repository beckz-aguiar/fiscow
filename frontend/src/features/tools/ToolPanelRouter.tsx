/**
 * Escolhe o painel padrão (Spec 0009) para a ferramenta selecionada e liga as colunas de entrada.
 * Fica num componente próprio porque usa hooks (o Inspetor retorna cedo quando nada está selecionado).
 */
import React from 'react';
import type { GraphDefinition, NodeDefinition, NodeExecutionSummary, NodeType } from '../../types/fiscow';
import { useInputColumns } from './useInputColumns';
import {
  AggregatePanel,
  CleaningPanel,
  FilterPanel,
  FormulaPanel,
  RankPanel,
  SelectPanel,
  SortPanel,
  type CampoSugerido,
} from './ToolPanels';

export const STANDARD_PANEL_TYPES: NodeType[] = [
  'formula',
  'select_columns',
  'sort_rows',
  'rank_rows',
  'data_cleaning',
  'audit_filter',
  'group_aggregate',
];

interface Props {
  node: NodeDefinition;
  graph: GraphDefinition | null;
  runId: string | null;
  summaries: Record<string, NodeExecutionSummary>;
  onUpdateNode: (nodeId: string, updater: (prev: NodeDefinition) => NodeDefinition) => void;
  filterSuggestions: { grupo: string; campos: CampoSugerido[] }[];
}

export const ToolPanelRouter: React.FC<Props> = ({ node, graph, runId, summaries, onUpdateNode, filterSuggestions }) => {
  const columns = useInputColumns(node, graph, runId, summaries);
  // Aplicar troca a configuração inteira pelo rascunho validado (o desfazer do canvas registra)
  const onApply = (config: Record<string, unknown>) => onUpdateNode(node.id, (prev) => ({ ...prev, config }));
  const props = { node, columns, onApply };
  switch (node.type) {
    case 'formula':
      return <FormulaPanel {...props} />;
    case 'select_columns':
      return <SelectPanel {...props} />;
    case 'sort_rows':
      return <SortPanel {...props} />;
    case 'rank_rows':
      return <RankPanel {...props} />;
    case 'data_cleaning':
      return <CleaningPanel {...props} />;
    case 'audit_filter':
      return <FilterPanel {...props} sugestoes={filterSuggestions} />;
    case 'group_aggregate':
      return <AggregatePanel {...props} />;
    default:
      return null;
  }
};
