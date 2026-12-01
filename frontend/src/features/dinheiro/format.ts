/** Formatação e textos da visão Dinheiro (Spec 0017). */

export function brl(v: number | string | null | undefined): string {
  const n = typeof v === 'string' ? Number(v) : (v ?? 0);
  return n.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
}

/** R$ compacto para rótulos do gráfico: R$ 980, R$ 12,5 mil, R$ 4,2 mi. */
export function brlCompacto(v: number | string): string {
  const n = typeof v === 'string' ? Number(v) : v;
  const abs = Math.abs(n);
  if (abs >= 1e6) return `R$ ${(n / 1e6).toLocaleString('pt-BR', { maximumFractionDigits: 1 })} mi`;
  if (abs >= 1e4) return `R$ ${(n / 1e3).toLocaleString('pt-BR', { maximumFractionDigits: 1 })} mil`;
  return brl(n);
}

export function pct(parte: number, total: number): string {
  if (!total) return '0%';
  return `${((parte / total) * 100).toLocaleString('pt-BR', { maximumFractionDigits: 1 })}%`;
}

/** Situação da conferência: rótulo, ícone (nunca só cor) e cor de status do tema. */
export const SITUACAO: Record<string, { rotulo: string; icone: string; cor: string; explicacao: string }> = {
  conforme: {
    rotulo: 'Conforme',
    icone: '✓',
    cor: 'var(--status-approved)',
    explicacao: 'O imposto da nota bate com a regra (dentro da tolerância).',
  },
  a_mais: {
    rotulo: 'Imposto a mais',
    icone: '▲',
    cor: 'var(--status-warning)',
    explicacao: 'A nota destacou mais imposto do que a regra indica: pode haver crédito a recuperar.',
  },
  a_menos: {
    rotulo: 'Imposto a menos',
    icone: '▼',
    cor: 'var(--status-excluded)',
    explicacao: 'A nota destacou menos imposto do que a regra indica: pode haver valor a regularizar.',
  },
  dados_insuficientes: {
    rotulo: 'Dados insuficientes',
    icone: '?',
    cor: 'var(--brand-text-muted)',
    explicacao: 'Falta base, alíquota ou valor na nota: não deu para conferir.',
  },
  fora_vigencia: {
    rotulo: 'Fora da vigência',
    icone: '⊘',
    cor: 'var(--brand-text-muted)',
    explicacao: 'A nota foi emitida fora do período em que a regra vale.',
  },
  sem_regra: {
    rotulo: 'Sem regra',
    icone: '–',
    cor: 'var(--brand-text-muted)',
    explicacao: 'Ainda não há regra de conferência para este caso no Fiscow.',
  },
  aguardando_regime: {
    rotulo: 'Aguardando o regime',
    icone: '…',
    cor: 'var(--brand-text-muted)',
    explicacao: 'Informe o regime de PIS e COFINS da empresa para conferir.',
  },
  recolhido_das: {
    rotulo: 'Recolhido no DAS',
    icone: '≡',
    cor: 'var(--brand-text-muted)',
    explicacao: 'No Simples Nacional, PIS e COFINS são pagos na guia única (DAS).',
  },
};
