/**
 * Desfazer / refazer no canvas (Spec 0007, H6).
 *
 * Observa o grafo e grava um "passo" quando ele para de mudar por um instante: arrastar uma caixa
 * ou digitar o nome dela vira um único passo, e não dezenas. Trocar de fluxo (outro graph_id)
 * zera o histórico.
 *
 * Com várias guias de fluxo (Spec 0008, H7), cada guia (``scopeKey``) guarda o próprio histórico:
 * voltar a uma guia devolve o Ctrl+Z dela.
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import type { GraphDefinition } from '../../types/fiscow';

const SETTLE_MS = 350;
const LIMIT = 100;

export interface GraphHistory {
  undo: () => void;
  redo: () => void;
  /** Grava já a mudança pendente (antes de trocar de guia). */
  flush: () => void;
  canUndo: boolean;
  canRedo: boolean;
}

export function useGraphHistory(
  graph: GraphDefinition | null,
  setGraph: (next: GraphDefinition | null) => void,
  scopeKey = 'fluxo',
): GraphHistory {
  const past = useRef<GraphDefinition[]>([]);
  const future = useRef<GraphDefinition[]>([]);
  const committed = useRef<GraphDefinition | null>(null);
  const applying = useRef(false);
  const timer = useRef<number | null>(null);
  const latest = useRef<GraphDefinition | null>(graph);
  const scope = useRef(scopeKey);
  const saved = useRef(new Map<string, { past: GraphDefinition[]; future: GraphDefinition[] }>());
  const [, setTick] = useState(0);
  const bump = () => setTick((t) => t + 1);

  latest.current = graph;

  const flush = useCallback(() => {
    if (timer.current) {
      window.clearTimeout(timer.current);
      timer.current = null;
    }
    const current = latest.current;
    const prev = committed.current;
    if (prev && current && prev !== current) {
      past.current = [...past.current, prev].slice(-LIMIT);
      future.current = [];
    }
    committed.current = current;
  }, []);

  useEffect(() => {
    if (scope.current !== scopeKey) {
      // Troca de guia: guarda o histórico da guia anterior e recupera o da nova
      if (timer.current) window.clearTimeout(timer.current);
      timer.current = null;
      saved.current.set(scope.current, { past: past.current, future: future.current });
      const restored = saved.current.get(scopeKey);
      past.current = restored?.past ?? [];
      future.current = restored?.future ?? [];
      committed.current = graph;
      applying.current = false;
      scope.current = scopeKey;
      bump();
      return;
    }
    if (applying.current) {
      applying.current = false;
      committed.current = graph;
      return;
    }
    if (!graph || graph.graph_id !== committed.current?.graph_id) {
      if (timer.current) window.clearTimeout(timer.current);
      timer.current = null;
      past.current = [];
      future.current = [];
      committed.current = graph;
      bump();
      return;
    }
    if (timer.current) window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => {
      flush();
      bump();
    }, SETTLE_MS);
  }, [graph, flush, scopeKey]);

  useEffect(
    () => () => {
      if (timer.current) window.clearTimeout(timer.current);
    },
    [],
  );

  const undo = useCallback(() => {
    flush();
    const prev = past.current.pop();
    if (!prev || !latest.current) return;
    future.current = [...future.current, latest.current];
    applying.current = true;
    setGraph(prev);
    bump();
  }, [flush, setGraph]);

  const redo = useCallback(() => {
    flush();
    const next = future.current.pop();
    if (!next || !latest.current) return;
    past.current = [...past.current, latest.current];
    applying.current = true;
    setGraph(next);
    bump();
  }, [flush, setGraph]);

  return {
    undo,
    redo,
    flush,
    canUndo: past.current.length > 0 || (committed.current !== null && committed.current !== graph),
    canRedo: future.current.length > 0,
  };
}

/** O foco está num campo de texto? Lá valem os atalhos do próprio campo (copiar texto, desfazer digitação). */
export function isTextInput(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false;
  if (target.isContentEditable) return true;
  const tag = target.tagName;
  if (tag === 'TEXTAREA' || tag === 'SELECT') return true;
  if (tag !== 'INPUT') return false;
  const type = (target as HTMLInputElement).type;
  return !['checkbox', 'radio', 'button', 'submit', 'range', 'color', 'file'].includes(type);
}
