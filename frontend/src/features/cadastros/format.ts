/** Formatação dos Cadastros SPED (0.3.1, Spec 0018). */
import type { CadastroLinha, EntidadeCadastro } from '../../types/fiscow';

const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];

/** "2026-02" → "fev/2026". */
export function mesAno(competencia: string | null | undefined): string {
  if (!competencia) return '—';
  const [ano, mes] = competencia.split('-');
  const m = Number(mes);
  return m >= 1 && m <= 12 ? `${MESES[m - 1]}/${ano}` : competencia;
}

/** Todas as competências entre a primeira e a última (para mostrar os meses que faltam). */
export function intervaloCompetencias(competencias: string[]): string[] {
  if (!competencias.length) return [];
  const ordenadas = [...competencias].sort();
  const [ai, mi] = ordenadas[0].split('-').map(Number);
  const [af, mf] = ordenadas[ordenadas.length - 1].split('-').map(Number);
  const saida: string[] = [];
  for (let a = ai, m = mi; a < af || (a === af && m <= mf); m === 12 ? ((a += 1), (m = 1)) : (m += 1)) {
    saida.push(`${a}-${String(m).padStart(2, '0')}`);
    if (saida.length > 240) break;
  }
  return saida;
}

export function cnpj(valor: string | null | undefined): string {
  const d = (valor ?? '').replace(/\D/g, '');
  if (d.length === 14) return `${d.slice(0, 2)}.${d.slice(2, 5)}.${d.slice(5, 8)}/${d.slice(8, 12)}-${d.slice(12)}`;
  if (d.length === 11) return `${d.slice(0, 3)}.${d.slice(3, 6)}.${d.slice(6, 9)}-${d.slice(9)}`;
  return valor || '—';
}

/** NCM com pontos: 48191000 → 4819.10.00. */
export function ncm(valor: string | null | undefined): string {
  const d = (valor ?? '').replace(/\D/g, '');
  return d.length === 8 ? `${d.slice(0, 4)}.${d.slice(4, 6)}.${d.slice(6)}` : valor || '—';
}

export const TIPO_SPED: Record<string, string> = {
  efd_icms_ipi: 'EFD ICMS/IPI',
  efd_contribuicoes: 'EFD-Contribuições',
  'efd_icms_ipi x efd_contribuicoes': 'EFD ICMS/IPI × EFD-Contribuições',
};

export const TIPO_SPED_CURTO: Record<string, string> = {
  efd_icms_ipi: 'ICMS/IPI',
  efd_contribuicoes: 'Contribuições',
};

/** Valor de um campo pronto para a tela (NCM com pontos, documento formatado...). */
export function valorCampo(campo: string, valor: unknown, tiposItem: Record<string, string>): string {
  const v = valor === null || valor === undefined ? '' : String(valor);
  if (!v) return '—';
  if (campo === 'cod_ncm') return ncm(v);
  if (campo === 'cnpj' || campo === 'cnpj_estab') return cnpj(v);
  if (campo === 'tipo_item') return tiposItem[v] ? `${v} · ${tiposItem[v]}` : v;
  if (campo === 'aliq_icms') return `${v}%`;
  return v;
}

export interface Coluna {
  campo: string;
  titulo: string;
  largura?: string;
  termo?: string;
}

export const COLUNAS: Record<EntidadeCadastro, Coluna[]> = {
  produtos: [
    { campo: 'cod_item', titulo: 'Código', largura: 'w-24' },
    { campo: 'descr_item', titulo: 'Descrição' },
    { campo: 'cod_ncm', titulo: 'NCM', largura: 'w-28', termo: 'ncm' },
    { campo: 'tipo_item', titulo: 'Tipo do item', largura: 'w-48', termo: 'tipo_item' },
    { campo: 'unid_inv', titulo: 'Unid.', largura: 'w-14' },
    { campo: 'cest', titulo: 'CEST', largura: 'w-24' },
  ],
  participantes: [
    { campo: 'cod_part', titulo: 'Código', largura: 'w-24', termo: 'participante' },
    { campo: 'nome', titulo: 'Nome' },
    { campo: 'cnpj', titulo: 'CNPJ', largura: 'w-40' },
    { campo: 'cpf', titulo: 'CPF', largura: 'w-32', termo: 'cpf' },
    { campo: 'ie', titulo: 'IE', largura: 'w-28' },
    { campo: 'cod_mun', titulo: 'Município', largura: 'w-24' },
  ],
  estabelecimentos: [
    { campo: 'cnpj', titulo: 'CNPJ', largura: 'w-40', termo: 'estabelecimento' },
    { campo: 'nome', titulo: 'Nome' },
    { campo: 'uf', titulo: 'UF', largura: 'w-12', termo: 'uf' },
    { campo: 'ie', titulo: 'IE', largura: 'w-32' },
    { campo: 'cod_mun', titulo: 'Município', largura: 'w-24' },
  ],
};

export const ENTIDADES: { id: EntidadeCadastro; rotulo: string; singular: string }[] = [
  { id: 'produtos', rotulo: 'Produtos', singular: 'produto' },
  { id: 'participantes', rotulo: 'Participantes', singular: 'participante' },
  { id: 'estabelecimentos', rotulo: 'Estabelecimentos', singular: 'estabelecimento' },
];

/** Nome curto do cadastro (para títulos e mensagens). */
export function nomeCadastro(entidade: EntidadeCadastro, linha: Partial<CadastroLinha>): string {
  if (entidade === 'produtos') return `${linha.descr_item ?? ''} (${linha.cod_item ?? ''})`;
  if (entidade === 'participantes') return `${linha.nome ?? ''} (${linha.cod_part ?? ''})`;
  return `${linha.nome ?? ''} (${cnpj(String(linha.cnpj ?? ''))})`;
}
