/**
 * Caixinha "Trazer arquivo SPED" (0.3.3): nome, subtítulo e registros conforme a escrituração do
 * arquivo enviado (EFD ICMS/IPI ou EFD-Contribuições), sem nunca trocar um nome dado pelo usuário.
 */
import type { NodeDefinition, SpedFileSummary } from '../../types/fiscow';

export type EscrituracaoSped = 'efd_icms_ipi' | 'efd_contribuicoes';

export const NOME_ESCRITURACAO: Record<EscrituracaoSped, string> = {
  efd_icms_ipi: 'EFD ICMS/IPI',
  efd_contribuicoes: 'EFD-Contribuições',
};

const CURTO: Record<EscrituracaoSped, string> = {
  efd_icms_ipi: 'ICMS/IPI',
  efd_contribuicoes: 'Contribuições',
};

/** Registros mais usados de cada escrituração (aparecem primeiro na lista). */
export const REGISTROS_COMUNS: Record<EscrituracaoSped, string[]> = {
  efd_icms_ipi: ['C100', 'C170', 'C190', 'D100', 'D190', 'E110', 'H010', '0150', '0200', '9900'],
  efd_contribuicoes: ['C100', 'C170', 'A100', 'A170', 'F100', 'M100', 'M200', 'M500', 'M600', '0140', '0150', '0200'],
};

/** Nome que o Fiscow dá sozinho; o que não seguir estes padrões foi escolhido pelo usuário. */
const AUTOMATICOS = [/^SPED Fiscal \d+$/, /^SPED (ICMS\/IPI|Contribuições) \d{2}\/\d{4}$/];

export function ehNomeAutomatico(label: string): boolean {
  return AUTOMATICOS.some((re) => re.test(label.trim()));
}

export function escrituracao(config: Record<string, unknown>): EscrituracaoSped | null {
  const k = config.sped_kind;
  if (k === 'efd_icms_ipi' || k === 'efd_contribuicoes') return k;
  // O arquivo de exemplo é uma EFD ICMS/IPI
  return String(config.source_path ?? 'exemplo') === 'exemplo' ? 'efd_icms_ipi' : null;
}

/** "EFD-Contribuições · 03/2026 · 0001-95" (ou "Arquivo SPED" antes de conhecer o arquivo). */
export function subtituloSped(config: Record<string, unknown>): string {
  const k = escrituracao(config);
  if (!k) return 'Arquivo SPED';
  const partes: string[] = [NOME_ESCRITURACAO[k]];
  if (config.competencia) partes.push(String(config.competencia));
  const cnpj = String(config.cnpj ?? '').replace(/\D/g, '');
  if (cnpj.length === 14) partes.push(`${cnpj.slice(8, 12)}-${cnpj.slice(12)}`);
  return partes.join(' · ');
}

export function nomeAutomatico(k: EscrituracaoSped, competencia: string): string {
  return competencia ? `SPED ${CURTO[k]} ${competencia}` : `SPED ${CURTO[k]}`;
}

/** "DD/MM/AAAA" → "MM/AAAA". */
export function competenciaDoPeriodo(inicio: string): string {
  const m = /^\d{2}\/(\d{2})\/(\d{4})$/.exec(inicio.trim());
  return m ? `${m[1]}/${m[2]}` : '';
}

/**
 * A caixinha depois de conhecer o arquivo: escrituração, competência e estabelecimento no
 * config; nome, descrição e base legal acompanham a escrituração — o nome só enquanto for o
 * automático. Registro que a escrituração não tem volta para o C170 (existe nas duas).
 */
export function ajustarAoArquivo(
  node: NodeDefinition,
  resumo: Pick<SpedFileSummary, 'sped' | 'periodo_inicio' | 'cnpj'>,
  registrosValidos?: string[],
): NodeDefinition {
  const k: EscrituracaoSped = resumo.sped === 'efd_contribuicoes' ? 'efd_contribuicoes' : 'efd_icms_ipi';
  const competencia = competenciaDoPeriodo(resumo.periodo_inicio ?? '');
  const registro = String(node.config.registro ?? 'C170');
  const nome = NOME_ESCRITURACAO[k];
  return {
    ...node,
    label: ehNomeAutomatico(node.label) ? nomeAutomatico(k, competencia) : node.label,
    descricao_simples: `Lê o arquivo ${nome} e entrega a tabela de um registro (ex.: itens C170) com os campos nomeados.`,
    base_legal: { ...node.base_legal, dispositivo_legal: `Guia Prático da ${nome} (Portal SPED)` },
    config: {
      ...node.config,
      sped_kind: k,
      competencia,
      cnpj: resumo.cnpj ?? '',
      registro: registrosValidos && !registrosValidos.includes(registro) ? 'C170' : registro,
    },
  };
}
