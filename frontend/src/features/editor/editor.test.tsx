/** Desfazer/refazer e copiar/colar caixas (Spec 0007, H6). */
import { act, renderHook } from '@testing-library/react';
import { useState } from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { GraphDefinition, NodeDefinition } from '../../types/fiscow';
import { copyNodes, pasteNodes, removeNodes } from './clipboard';
import { isTextInput, useGraphHistory } from './useGraphHistory';

const node = (id: string, x = 0): NodeDefinition => ({
  id,
  type: 'audit_filter',
  label: `Caixa ${id}`,
  descricao_simples: '',
  base_legal: { dispositivo_legal: '' },
  config: { conditions: [{ campo: 'cfop', operador: 'eq', valor: '5102' }] },
  position: { x, y: 100 },
});

const graph = (): GraphDefinition => ({
  schema_version: 2,
  graph_id: 'g1',
  name: 'Fluxo',
  description: '',
  company_profile: {} as GraphDefinition['company_profile'],
  nodes: [node('a'), node('b', 250)],
  edges: [{ id: 'e1', source: 'a', target: 'b' }],
});

describe('copiar, colar e recortar caixas', () => {
  it('cola uma cópia independente, deslocada e com id novo', () => {
    const g = graph();
    const clip = copyNodes(g, ['a']);
    expect(clip).not.toBeNull();
    const { graph: next, created } = pasteNodes(g, clip!);
    expect(created).toEqual(['a_copia']);
    const copia = next.nodes.find((n) => n.id === 'a_copia')!;
    expect(copia.position).toEqual({ x: 40, y: 140 });
    expect(copia.label).toBe('Caixa a (cópia)');
    // Editar a original não muda a cópia
    (g.nodes[0].config.conditions as { valor: string }[])[0].valor = '6102';
    expect((copia.config.conditions as { valor: string }[])[0].valor).toBe('5102');
  });

  it('colar duas vezes gera ids diferentes e mantém ligações internas', () => {
    const g = graph();
    const clip = copyNodes(g, ['a', 'b'])!;
    const um = pasteNodes(g, clip, 1);
    const dois = pasteNodes(um.graph, clip, 2);
    expect(dois.created).toEqual(['a_copia2', 'b_copia2']);
    expect(dois.graph.edges.some((e) => e.source === 'a_copia2' && e.target === 'b_copia2')).toBe(true);
  });

  it('recortar remove a caixa e as ligações dela', () => {
    const next = removeNodes(graph(), ['a']);
    expect(next.nodes.map((n) => n.id)).toEqual(['b']);
    expect(next.edges).toEqual([]);
  });
});

describe('desfazer e refazer', () => {
  afterEach(() => vi.useRealTimers());

  it('agrupa mudanças rápidas num passo só e desfaz/refaz', () => {
    vi.useFakeTimers();
    const { result } = renderHook(() => {
      const [g, setG] = useState<GraphDefinition | null>(graph());
      const h = useGraphHistory(g, setG);
      return { g, setG, h };
    });
    // Arrastar: várias posições seguidas viram um único passo
    for (const x of [10, 20, 30]) {
      act(() => result.current.setG({ ...result.current.g!, nodes: [node('a', x), node('b', 250)] }));
    }
    act(() => vi.advanceTimersByTime(400));
    expect(result.current.h.canUndo).toBe(true);
    act(() => result.current.h.undo());
    expect(result.current.g!.nodes[0].position.x).toBe(0);
    expect(result.current.h.canRedo).toBe(true);
    act(() => result.current.h.redo());
    expect(result.current.g!.nodes[0].position.x).toBe(30);
  });

  it('trocar de fluxo zera o histórico', () => {
    vi.useFakeTimers();
    const { result } = renderHook(() => {
      const [g, setG] = useState<GraphDefinition | null>(graph());
      return { g, setG, h: useGraphHistory(g, setG) };
    });
    act(() => result.current.setG({ ...graph(), graph_id: 'outro' }));
    act(() => vi.advanceTimersByTime(400));
    expect(result.current.h.canUndo).toBe(false);
  });
});

describe('histórico por guia de fluxo (Spec 0008, H7)', () => {
  afterEach(() => vi.useRealTimers());

  it('cada guia guarda o próprio desfazer', () => {
    vi.useFakeTimers();
    const { result } = renderHook(() => {
      // Como no Estúdio: trocar de guia troca a guia ativa e o grafo no mesmo passo
      const [state, setState] = useState<{ scope: string; g: GraphDefinition | null }>({ scope: 'guia_1', g: graph() });
      const setG = (g: GraphDefinition | null) => setState((s) => ({ ...s, g }));
      const h = useGraphHistory(state.g, setG, state.scope);
      return { state, setG, h, switchTo: (scope: string, g: GraphDefinition) => setState({ scope, g }) };
    });
    // Guia 1: move uma caixa
    act(() => result.current.setG({ ...result.current.state.g!, nodes: [node('a', 99), node('b', 250)] }));
    act(() => vi.advanceTimersByTime(400));
    expect(result.current.h.canUndo).toBe(true);
    const guia1 = result.current.state.g!;
    // Vai para a guia 2 (outro fluxo): começa sem histórico
    act(() => result.current.h.flush());
    act(() => result.current.switchTo('guia_2', { ...graph(), graph_id: 'g2' }));
    expect(result.current.h.canUndo).toBe(false);
    // Volta para a guia 1: o desfazer dela continua lá e funciona
    act(() => result.current.switchTo('guia_1', guia1));
    expect(result.current.h.canUndo).toBe(true);
    act(() => result.current.h.undo());
    expect(result.current.state.g!.nodes[0].position.x).toBe(0);
  });
});

describe('atalhos não atrapalham a digitação', () => {
  it('reconhece campos de texto', () => {
    const input = document.createElement('input');
    const check = document.createElement('input');
    check.type = 'checkbox';
    expect(isTextInput(input)).toBe(true);
    expect(isTextInput(document.createElement('textarea'))).toBe(true);
    expect(isTextInput(check)).toBe(false);
    expect(isTextInput(document.body)).toBe(false);
  });
});
