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
