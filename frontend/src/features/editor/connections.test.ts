import { describe, expect, it } from 'vitest';
import type { GraphDefinition, NodeDefinition, NodeType } from '../../types/fiscow';
import { connectionProblem, GRAPH_SCHEMA_VERSION, withSchemaVersion } from './connections';

const node = (id: string, type: NodeType): NodeDefinition => ({
  id,
  type,
  label: id,
  descricao_simples: '',
  base_legal: { dispositivo_legal: '' },
  config: {},
  position: { x: 0, y: 0 },
});

const graph = (edges: [string, string][] = []): GraphDefinition => ({
  schema_version: GRAPH_SCHEMA_VERSION,
  graph_id: 'g',
  name: 'g',
  description: '',
  company_profile: {
    razao_social: '',
    cnpj: '',
    ramo_atividade: 'comercio_atacadista',
    regime_tributario: 'lucro_real',
    uf_sede: 'SP',
    caracteristicas: [],
  },
  nodes: [
    node('a', 'ingest_database'),
    node('b', 'ingest_database'),
    node('filtro', 'audit_filter'),
    node('uniao', 'union'),
    node('dossie', 'dossier_export'),
  ],
  edges: edges.map(([source, target], i) => ({ id: `e${i}`, source, target })),
});

describe('regras de ligação (Spec 0016)', () => {
  it('ferramenta de uma entrada recusa a segunda ligação e sugere Unir tabelas', () => {
    expect(connectionProblem(graph(), 'a', 'filtro')).toBeNull();
    expect(connectionProblem(graph([['a', 'filtro']]), 'b', 'filtro')).toContain('Unir tabelas');
  });

  it('Unir tabelas e Dossiê aceitam várias entradas', () => {
    expect(connectionProblem(graph([['a', 'uniao']]), 'b', 'uniao')).toBeNull();
    expect(connectionProblem(graph([['a', 'dossie']]), 'b', 'dossie')).toBeNull();
  });

  it('entradas de dados não recebem ligações', () => {
    expect(connectionProblem(graph(), 'a', 'b')).toContain('entrada de dados');
  });

  it('o fluxo salvo leva a versão do formato', () => {
    expect(withSchemaVersion(graph()).schema_version).toBe(GRAPH_SCHEMA_VERSION);
    expect(withSchemaVersion({ ...graph(), schema_version: 2 }).schema_version).toBe(2);
  });
});
