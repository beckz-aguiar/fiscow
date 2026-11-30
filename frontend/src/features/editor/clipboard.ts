/**
 * Copiar / recortar / colar / duplicar caixas do canvas (Spec 0007, H6).
 *
 * As caixas copiadas ficam numa área de transferência do próprio Fiscow (funções puras, fáceis de
 * testar). Cada cópia ganha um id novo e aparece deslocada, para não ficar escondida atrás da
 * original; as ligações entre caixas copiadas juntas são mantidas.
 */
import type { GraphDefinition, EdgeDefinition, NodeDefinition } from '../../types/fiscow';

export interface NodeClipboard {
  nodes: NodeDefinition[];
  edges: EdgeDefinition[];
}

const OFFSET = 40;

export function copyNodes(graph: GraphDefinition, ids: string[]): NodeClipboard | null {
  const wanted = new Set(ids);
  const nodes = graph.nodes.filter((n) => wanted.has(n.id));
  if (!nodes.length) return null;
  const edges = graph.edges.filter((e) => wanted.has(e.source) && wanted.has(e.target));
  // Cópia profunda: editar a original depois não altera o que foi copiado
  return JSON.parse(JSON.stringify({ nodes, edges })) as NodeClipboard;
}

function uniqueId(base: string, taken: Set<string>): string {
  const root = base.replace(/_copia\d*$/, '');
  let n = 1;
  let id = `${root}_copia`;
  while (taken.has(id)) {
    n += 1;
    id = `${root}_copia${n}`;
  }
  taken.add(id);
  return id;
}

/** Cola as caixas no grafo; devolve o grafo novo e os ids criados (para selecionar). */
export function pasteNodes(
  graph: GraphDefinition,
  clip: NodeClipboard,
  times = 1,
): { graph: GraphDefinition; created: string[] } {
  const taken = new Set(graph.nodes.map((n) => n.id));
  const idMap = new Map<string, string>();
  const shift = OFFSET * Math.max(1, times);
  const nodes = clip.nodes.map((n) => {
    const id = uniqueId(n.id, taken);
    idMap.set(n.id, id);
    return {
      ...JSON.parse(JSON.stringify(n)),
      id,
      label: n.label.endsWith('(cópia)') ? n.label : `${n.label} (cópia)`,
      position: { x: n.position.x + shift, y: n.position.y + shift },
    } as NodeDefinition;
  });
  const edges = clip.edges.map((e, i) => ({
    ...e,
    id: `e_${idMap.get(e.source)}_${idMap.get(e.target)}_${i}`,
    source: idMap.get(e.source) ?? e.source,
    target: idMap.get(e.target) ?? e.target,
  }));
  return {
    graph: { ...graph, nodes: [...graph.nodes, ...nodes], edges: [...graph.edges, ...edges] },
    created: nodes.map((n) => n.id),
  };
}

export function removeNodes(graph: GraphDefinition, ids: string[]): GraphDefinition {
  const gone = new Set(ids);
  return {
    ...graph,
    nodes: graph.nodes.filter((n) => !gone.has(n.id)),
    edges: graph.edges.filter((e) => !gone.has(e.source) && !gone.has(e.target)),
  };
}
