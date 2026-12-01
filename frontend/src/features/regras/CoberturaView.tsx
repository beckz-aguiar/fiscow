/**
 * "O que o Fiscow confere" (0.3.1, Spec 0018): matriz de cobertura por tributo e por fonte (nota
 * fiscal ou SPED). Mostra com honestidade o nível de cada conferência — alíquota da lei, só o
 * cálculo da nota, ou ainda não — e o que falta, para ninguém achar que "conforme" quer dizer mais
 * do que diz. Cada pacote citado abre a regra em "Alíquotas e conferências".
 */
import React from 'react';
import { Calculator, CheckCircle2, MinusCircle } from 'lucide-react';
import { Term } from '../../components/Glossary/Term';

export type Nivel = 'lei' | 'calculo' | 'nao';

interface Celula {
  nivel: Nivel;
  texto: string;
  pacotes?: string[];
}

export interface LinhaCobertura {
  tributo: string;
  termo?: string;
  nfe: Celula;
  sped: Celula;
  falta: string;
}

export const NIVEIS: Record<Nivel, { rotulo: string; explica: string; icone: React.ReactNode; classe: string }> = {
  lei: {
    rotulo: 'Alíquota da lei',
    explica: 'Compara o imposto da nota com a alíquota que a lei indica para a operação.',
    icone: <CheckCircle2 className="h-3.5 w-3.5" aria-hidden />,
    classe: 'text-status-approved',
  },
  calculo: {
    rotulo: 'Cálculo da nota',
    explica: 'Confere se a conta fecha (base × alíquota informada), mas não se a alíquota é a certa.',
    icone: <Calculator className="h-3.5 w-3.5" aria-hidden />,
    classe: 'text-status-warning',
  },
  nao: {
    rotulo: 'Ainda não confere',
    explica: 'O Fiscow mostra o valor, mas não tem regra para conferi-lo.',
    icone: <MinusCircle className="h-3.5 w-3.5" aria-hidden />,
    classe: 'text-brand-muted',
  },
};

export const COBERTURA: LinhaCobertura[] = [
  {
    tributo: 'ICMS',
    termo: 'icms',
    nfe: {
      nivel: 'lei',
      texto: 'Vendas para outro estado (4%, 7% e 12%) e vendas internas pela alíquota geral dos 27 estados.',
      pacotes: ['icms_interestadual', 'icms_interno_uf'],
    },
    sped: { nivel: 'calculo', texto: 'Itens do C170: ICMS = base × alíquota informada.', pacotes: ['sped_c170_icms_consistencia'] },
    falta: 'Alíquotas próprias de cada produto (combustíveis, energia, cesta básica, bebidas), benefícios fiscais e reduções de base de cada estado.',
  },
  {
    tributo: 'ICMS-ST',
    termo: 'icms_st',
    nfe: { nivel: 'calculo', texto: 'Base ST × alíquota, menos o ICMS próprio.', pacotes: ['icms_st_consistencia_nfe'] },
    sped: { nivel: 'nao', texto: '' },
    falta: 'A margem (MVA) e a alíquota de cada produto e estado, que vêm de convênios e protocolos.',
  },
  {
    tributo: 'FCP',
    termo: 'fcp',
    nfe: { nivel: 'calculo', texto: 'Base do FCP × percentual informado.', pacotes: ['fcp_consistencia_nfe'] },
    sped: { nivel: 'nao', texto: '' },
    falta: 'O percentual de cada estado e produto (até 2 pontos, ou 4 em alguns casos).',
  },
  {
    tributo: 'DIFAL',
    termo: 'difal',
    nfe: { nivel: 'nao', texto: 'Aparece no Raio-X como informação, fora do total da nota.' },
    sped: { nivel: 'nao', texto: '' },
    falta: 'A partilha usa duas alíquotas (destino e interestadual) e regras de cada estado: ainda não há regra.',
  },
  {
    tributo: 'IPI',
    termo: 'ipi',
    nfe: { nivel: 'calculo', texto: 'Base × alíquota informada no item.', pacotes: ['ipi_consistencia_nfe'] },
    sped: { nivel: 'nao', texto: '' },
    falta: 'A alíquota de cada produto, que está na TIPI (milhares de NCMs).',
  },
  {
    tributo: 'PIS',
    termo: 'pis_cofins',
    nfe: { nivel: 'lei', texto: '0,65% (cumulativo) ou 1,65% (não cumulativo), conforme o regime.', pacotes: ['pis_nfe_cumulativo', 'pis_nfe_nao_cumulativo'] },
    sped: { nivel: 'lei', texto: 'Mesmas alíquotas nos itens do SPED.', pacotes: ['pis_cumulativo', 'pis_nao_cumulativo'] },
    falta: 'Produtos monofásicos, alíquota zero, suspensões e os créditos.',
  },
  {
    tributo: 'COFINS',
    termo: 'pis_cofins',
    nfe: { nivel: 'lei', texto: '3% (cumulativo) ou 7,6% (não cumulativo), conforme o regime.', pacotes: ['cofins_nfe_cumulativo', 'cofins_nfe_nao_cumulativo'] },
    sped: { nivel: 'lei', texto: 'Mesmas alíquotas nos itens do SPED.', pacotes: ['cofins_cumulativo', 'cofins_nao_cumulativo'] },
    falta: 'Produtos monofásicos, alíquota zero, suspensões e os créditos.',
  },
  {
    tributo: 'ISS',
    termo: 'iss',
    nfe: { nivel: 'lei', texto: 'Limites nacionais (mínimo de 2% e máximo de 5%) e base × alíquota, na NF-e conjugada.', pacotes: ['iss_nfe'] },
    sped: { nivel: 'nao', texto: 'O ISS não é informado na EFD ICMS/IPI.' },
    falta: 'A alíquota de cada município (são mais de 5.500 leis municipais) e a nota de serviço eletrônica (NFS-e).',
  },
  {
    tributo: 'Imposto de Importação',
    termo: 'imposto_importacao',
    nfe: { nivel: 'nao', texto: 'Aparece no Raio-X como tributo por fora.' },
    sped: { nivel: 'nao', texto: '' },
    falta: 'A alíquota de cada produto, que está na TEC (Tarifa Externa Comum).',
  },
  {
    tributo: 'IBS e CBS',
    termo: 'reforma_tributaria',
    nfe: { nivel: 'nao', texto: 'Aparecem no Raio-X como informação (2026 é ano de teste).' },
    sped: { nivel: 'nao', texto: '' },
    falta: 'As regras definitivas começam em 2027: veja a seção Reforma Tributária.',
  },
];

const Selo: React.FC<{ nivel: Nivel }> = ({ nivel }) => {
  const n = NIVEIS[nivel];
  return (
    <span className={`inline-flex items-center gap-1 whitespace-nowrap font-semibold ${n.classe}`} title={n.explica}>
      {n.icone} {n.rotulo}
    </span>
  );
};

const CelulaView: React.FC<{ c: Celula; onAbrirPacote: (id: string) => void }> = ({ c, onAbrirPacote }) => (
  <td className="border-b border-brand-border px-3 py-2.5 align-top">
    <Selo nivel={c.nivel} />
    {c.texto && <p className="mt-1 text-brand-text">{c.texto}</p>}
    {c.pacotes && (
      <span className="mt-1 flex flex-wrap gap-1">
        {c.pacotes.map((p) => (
          <button
            key={p}
            type="button"
            onClick={() => onAbrirPacote(p)}
            className="rounded-md border border-brand-border bg-brand-background px-1.5 py-0.5 font-mono text-[10.5px] text-brand-secondary hover:border-brand-primary"
            title="Abrir este pacote de regras"
          >
            {p}
          </button>
        ))}
      </span>
    )}
  </td>
);

export const CoberturaView: React.FC<{ onAbrirPacote: (packId: string) => void }> = ({ onAbrirPacote }) => {
  const contagem = (nivel: Nivel) => COBERTURA.filter((l) => l.nfe.nivel === nivel).length;
  return (
    <div className="mx-auto max-w-6xl space-y-4 p-5 text-xs">
      <header className="space-y-1">
        <h2 className="text-base font-bold text-brand-secondary">O que o Fiscow confere</h2>
        <p className="max-w-3xl text-brand-muted">
          Cada tributo, em cada fonte, com o nível da conferência. Nas notas fiscais, {contagem('lei')} tributos são
          conferidos pela alíquota da lei, {contagem('calculo')} pelo cálculo da nota e {contagem('nao')} ainda não têm
          regra. Uma situação <b>conforme</b> vale só para o que a regra confere.
        </p>
      </header>

      <ul aria-label="Níveis de conferência" className="flex flex-wrap gap-x-5 gap-y-1.5 rounded-xl border border-brand-border bg-brand-surface px-3 py-2">
        {(Object.keys(NIVEIS) as Nivel[]).map((n) => (
          <li key={n} className="flex items-baseline gap-1.5">
            <Selo nivel={n} />
            <span className="text-brand-muted">
              {n === 'calculo' ? (
                <>
                  <Term id="conferencia_consistencia">conferência de consistência</Term>: {NIVEIS[n].explica.toLowerCase()}
                </>
              ) : (
                NIVEIS[n].explica
              )}
            </span>
          </li>
        ))}
      </ul>

      <div className="overflow-x-auto rounded-xl border border-brand-border bg-brand-surface">
        <table className="w-full border-collapse text-left">
          <caption className="sr-only">Cobertura das conferências por tributo e por fonte de dados</caption>
          <thead>
            <tr className="text-[10.5px] uppercase tracking-wide text-brand-muted">
              <th scope="col" className="border-b border-brand-border px-3 py-2">Tributo</th>
              <th scope="col" className="border-b border-brand-border px-3 py-2">Nas notas fiscais (XML)</th>
              <th scope="col" className="border-b border-brand-border px-3 py-2">No SPED</th>
              <th scope="col" className="border-b border-brand-border px-3 py-2">O que ainda não confere</th>
            </tr>
          </thead>
          <tbody>
            {COBERTURA.map((l) => (
              <tr key={l.tributo}>
                <th scope="row" className="border-b border-brand-border px-3 py-2.5 align-top text-sm font-bold text-brand-secondary">
                  {l.termo ? <Term id={l.termo}>{l.tributo}</Term> : l.tributo}
                </th>
                <CelulaView c={l.nfe} onAbrirPacote={onAbrirPacote} />
                <CelulaView c={l.sped} onAbrirPacote={onAbrirPacote} />
                <td className="border-b border-brand-border px-3 py-2.5 align-top text-brand-muted">{l.falta}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-[11px] text-brand-muted">
        As alíquotas gerais de ICMS dos estados vêm de levantamento com a base legal de cada um (a fonte está em
        cada regra). Confirme na legislação estadual antes de usar um resultado em autuação ou pedido de
        restituição. Você pode editar qualquer pacote ou criar o seu em "Alíquotas e conferências".
      </p>
    </div>
  );
};
