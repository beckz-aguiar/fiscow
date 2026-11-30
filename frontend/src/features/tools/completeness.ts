/**
 * Conferência rápida (sem dados) de configurações incompletas das ferramentas genéricas (Spec 0009).
 * Alimenta o selo "Configurar" no canvas. A validação completa (colunas e tipos) é do backend.
 */
import type { NodeDefinition } from '../../types/fiscow';

type Cfg = Record<string, unknown>;
const list = (v: unknown): Cfg[] => (Array.isArray(v) ? (v as Cfg[]) : []);
const str = (v: unknown): string => (typeof v === 'string' ? v.trim() : '');

export function toolIssues(node: NodeDefinition): string[] {
  const c = node.config as Cfg;
  switch (node.type) {
    case 'formula': {
      const fs = list(c.formulas);
      if (!fs.length) return ['Adicione pelo menos uma fórmula.'];
      return fs.flatMap((f, i) => [
        ...(str(f.coluna) ? [] : [`Fórmula ${i + 1}: informe o nome da coluna.`]),
        ...(str(f.expressao) ? [] : [`Fórmula ${i + 1}: escreva a expressão.`]),
      ]);
    }
    case 'select_columns':
      return list(c.colunas).length ? [] : ['Carregue as colunas e escolha quais manter.'];
    case 'sort_rows': {
      const crits = list(c.ordenacao);
      if (!crits.length) return ['Escolha pelo menos uma coluna para ordenar.'];
      return crits.some((k) => !str(k.coluna)) ? ['Há um critério de ordenação sem coluna.'] : [];
    }
    case 'rank_rows':
      return [
        ...(str(c.coluna) ? [] : ['Escolha a coluna de classificação.']),
        ...(str(c.nome_coluna) ? [] : ['Informe o nome da coluna de posição.']),
      ];
    case 'data_cleaning':
      return list(c.operacoes).length ? [] : ['Adicione pelo menos um tratamento.'];
    case 'group_aggregate': {
      if (!Array.isArray(c.agregacoes)) return [];
      const aggs = list(c.agregacoes);
      if (!aggs.length) return ['Adicione pelo menos um cálculo.'];
      return aggs.some((a) => !str(a.nome) || !str(a.operacao)) ? ['Há um cálculo incompleto.'] : [];
    }
    default:
      return [];
  }
}
