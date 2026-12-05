/**
 * Regras de ligação entre ferramentas (Spec 0016). Espelham o registro de etapas do backend
 * (`engine/nodes`): entradas de dados não recebem ligações; a maioria das ferramentas trabalha
 * com uma tabela só; "Unir tabelas" e o Dossiê aceitam várias.
 */
import type { GraphDefinition, NodeType } from '../../types/fiscow';

/** Versão do formato do fluxo salvo (igual a GRAPH_SCHEMA_VERSION do backend). */
export const GRAPH_SCHEMA_VERSION = 2;

const SEM_ENTRADA: ReadonlySet<NodeType> = new Set<NodeType>([
  'ingest_nfe_xml',
  'ingest_sped',
  'ingest_database',
  'ingest_parquet',
  'ingest_csv',
  'note',
]);
const VARIAS_ENTRADAS: ReadonlySet<NodeType> = new Set<NodeType>(['union', 'dossier_export']);

export function acceptsManyInputs(type: NodeType): boolean {
  return VARIAS_ENTRADAS.has(type);
}

/** Motivo pelo qual a ligação não pode ser feita, ou null se ela é válida. */
export function connectionProblem(graph: GraphDefinition, sourceId: string, targetId: string): string | null {
  if (sourceId === targetId) return 'Uma ferramenta não pode ser ligada a ela mesma.';
  const target = graph.nodes.find((n) => n.id === targetId);
  if (!target) return null;
  if (SEM_ENTRADA.has(target.type)) {
    return `"${target.label}" é uma entrada de dados e não recebe ligações de outras ferramentas.`;
  }
  if (VARIAS_ENTRADAS.has(target.type)) return null;
  const jaLigada = graph.edges.some((e) => e.target === targetId && e.source !== sourceId);
  if (jaLigada) {
    return `"${target.label}" trabalha com uma tabela só e já recebe uma ligação. Para juntar tabelas, ligue-as antes a uma ferramenta "Unir tabelas".`;
  }
  return null;
}

/** Garante a versão do formato ao salvar ou enviar o fluxo ao motor. */
export function withSchemaVersion(graph: GraphDefinition): GraphDefinition {
  return { ...graph, schema_version: graph.schema_version ?? GRAPH_SCHEMA_VERSION };
}
