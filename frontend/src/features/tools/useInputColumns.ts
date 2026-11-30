/**
 * Colunas que chegam a uma ferramenta (Spec 0009, H3).
 *
 * 1. Se a última execução do fluxo já passou pelas etapas anteriores, lê só o esquema gravado.
 * 2. Senão (ou ao pedir "Carregar colunas"), executa apenas as etapas anteriores numa pasta
 *    temporária — por isso é sob demanda: em arquivos grandes pode levar alguns segundos.
 */
import { useCallback, useEffect, useState } from 'react';
import { fiscowApi } from '../../services/api';
import type { ColumnInfo, GraphDefinition, NodeDefinition, NodeExecutionSummary } from '../../types/fiscow';

export interface InputColumnsState {
  colunas: ColumnInfo[] | null;
  origem: 'ultima_execucao' | 'previa' | null;
  loading: boolean;
  error: string | null;
  carregar: () => void;
}

export function useInputColumns(
  node: NodeDefinition,
  graph: GraphDefinition | null,
  runId: string | null,
  summaries: Record<string, NodeExecutionSummary>,
): InputColumnsState {
  const [colunas, setColunas] = useState<ColumnInfo[] | null>(null);
  const [origem, setOrigem] = useState<InputColumnsState['origem']>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const parents = (graph?.edges ?? []).filter((e) => e.target === node.id).map((e) => e.source);
  const parentsKey = parents.join(',');
  const executados = parents.length > 0 && parents.every((p) => summaries[p]);

  // Última execução: barato (só o esquema)
  useEffect(() => {
    setColunas(null);
    setOrigem(null);
    setError(null);
    if (!runId || !executados) return;
    let cancelled = false;
    fiscowApi
      .getInputSchemaFromRun(runId, node.id, parentsKey.split(','))
      .then((s) => {
        if (cancelled) return;
        setColunas(s.colunas);
        setOrigem(s.origem);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [node.id, runId, parentsKey, executados]);

  const carregar = useCallback(() => {
    if (!graph) return;
    setLoading(true);
    setError(null);
    fiscowApi
      .previewInputSchema(graph, node.id)
      .then((s) => {
        setColunas(s.colunas);
        setOrigem(s.origem);
      })
      .catch((err: unknown) => setError(err instanceof Error ? err.message : 'Não foi possível ler as colunas.'))
      .finally(() => setLoading(false));
  }, [graph, node.id]);

  return { colunas, origem, loading, error, carregar };
}
