/**
 * "Como foi calculado": cascata do imposto de um item (Spec 0003, H5), para qualquer tributo
 * conferido (ICMS, PIS, COFINS). Base → × alíquota esperada → valor esperado → valor na nota →
 * diferença, cada passo com a fórmula em texto. SVG acessível, cores sempre acompanhadas de texto.
 */
import React, { useCallback, useState } from 'react';
import { SITUACAO_TEXT } from '../../content/labels';
import { ItemSankey } from '../dinheiro/ItemSankey';

const brl = (v: number) => v.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
const pct = (v: number) => `${v.toLocaleString('pt-BR', { maximumFractionDigits: 4 })}%`;

export function canExplainCalculation(row: Record<string, unknown>): boolean {
  return ['base_calculo', 'aliquota_esperada', 'valor_esperado', 'valor_destacado'].every(
    (k) => typeof row[k] === 'number',
  );
}

export const CalculationView: React.FC<{ row: Record<string, unknown>; runId?: string }> = ({ row, runId }) => {
  // Sankey do item (Spec 0017, H8) no lugar das barras, quando o fluxo lê notas fiscais
  const [sankeyOk, setSankeyOk] = useState(true);
  const indisponivel = useCallback(() => setSankeyOk(false), []);
  const chave = typeof row.chave_nfe === 'string' ? row.chave_nfe : null;
  const nItem = typeof row.n_item === 'number' ? row.n_item : null;
  const usarSankey = Boolean(runId && chave && nItem !== null && sankeyOk);
  const tributo = String(row.tributo ?? 'Imposto');
  const base = Number(row.base_calculo);
  const aliqEsp = Number(row.aliquota_esperada);
  const aliqNota = row.aliquota_aplicada == null ? null : Number(row.aliquota_aplicada);
  const esperado = Number(row.valor_esperado);
  const nota = Number(row.valor_destacado);
  const diferenca = Number(row.diferenca ?? nota - esperado);
  const situacao = String(row.situacao_fiscal ?? '');

  if (situacao === 'DADOS_INSUFICIENTES') {
    const faltando = [
      row.base_calculo == null && 'base de cálculo',
      row.aliquota_esperada == null && 'alíquota',
      row.valor_destacado == null && `valor do ${tributo} na nota`,
    ].filter(Boolean) as string[];
    return (
      <div className="space-y-3">
        <p className="rounded-lg border border-brand-border bg-brand-background px-3 py-2">
          <strong>Resultado: {SITUACAO_TEXT[situacao]}.</strong> Não deu para conferir este item
          porque {faltando.length ? `falta ${faltando.join(', ')}` : 'falta uma informação'} no
          documento. O Fiscow não trata o campo vazio como zero: o item fica fora dos totais da
          conferência. Confira o documento de origem (ex.: item isento ou com CST que não informa
          a base).
        </p>
        {typeof row.dispositivo_legal === 'string' && (
          <p className="text-[11px] text-brand-muted">Base legal: {row.dispositivo_legal}</p>
        )}
      </div>
    );
  }

  const bars = [
    { label: `${tributo} esperado`, valor: esperado, fill: 'var(--brand-accent)' },
    { label: `${tributo} na nota`, valor: nota, fill: 'var(--brand-primary)' },
    {
      label: 'Diferença',
      valor: diferenca,
      fill: Math.abs(diferenca) < 0.005 ? 'var(--status-approved)' : 'var(--status-warning)',
    },
  ];
  const max = Math.max(esperado, nota, Math.abs(diferenca), 0.01);
  const W = 420;
  const H = 150;
  const barW = 90;
  const scale = (v: number) => (Math.abs(v) / max) * (H - 40);

  const steps = [
    `Base de cálculo do item: ${brl(base)}.`,
    `Alíquota que a regra indica: ${pct(aliqEsp)}${row.regra_titulo ? ` (${String(row.regra_titulo)})` : ''}.`,
    `${tributo} esperado = ${brl(base)} × ${pct(aliqEsp)} = ${brl(esperado)} (arredondado em centavos).`,
    `${tributo} destacado na nota: ${brl(nota)}${aliqNota != null && !Number.isNaN(aliqNota) ? ` (alíquota informada: ${pct(aliqNota)})` : ''}.`,
    `Diferença = ${brl(nota)} − ${brl(esperado)} = ${brl(diferenca)}.`,
  ];

  return (
    <div className="space-y-3">
      {usarSankey && runId && chave && nItem !== null ? (
        <ItemSankey runId={runId} chave={chave} nItem={nItem} onIndisponivel={indisponivel} />
      ) : (
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={steps.join(' ')} className="w-full">
        <line x1="0" y1={H - 20} x2={W} y2={H - 20} stroke="var(--brand-border)" />
        {bars.map((bar, idx) => {
          const h = scale(bar.valor);
          const x = 30 + idx * (barW + 45);
          const y = H - 20 - h;
          return (
            <g key={bar.label}>
              <rect x={x} y={y} width={barW} height={Math.max(h, 1.5)} rx={4} fill={bar.fill} />
              <text x={x + barW / 2} y={y - 5} textAnchor="middle" fontSize="11" fontWeight="700" fill="var(--brand-text-primary)">
                {brl(bar.valor)}
              </text>
              <text x={x + barW / 2} y={H - 6} textAnchor="middle" fontSize="10.5" fill="var(--brand-text-muted)">
                {bar.label}
              </text>
            </g>
          );
        })}
      </svg>
      )}
      <ol className="list-decimal space-y-1 pl-4 text-brand-text">
        {steps.map((s) => (
          <li key={s}>{s}</li>
        ))}
      </ol>
      {situacao && (
        <p className="rounded-lg border border-brand-border bg-brand-background px-3 py-2">
          <strong>Resultado: {SITUACAO_TEXT[situacao] ?? situacao}.</strong>{' '}
          {situacao === 'DIVERGENTE_A_MAIOR' &&
            `A nota destacou mais ${tributo} do que a regra indica. Pode haver crédito a recuperar ou erro de cadastro — confirme com seu contador.`}
          {situacao === 'DIVERGENTE_A_MENOR' &&
            `A nota destacou menos ${tributo} do que a regra indica. Pode haver imposto a regularizar, ou um benefício fiscal não previsto na regra.`}
          {situacao === 'CONFORME' && 'A diferença está dentro da tolerância da regra.'}
        </p>
      )}
      {typeof row.dispositivo_legal === 'string' && (
        <p className="text-[11px] text-brand-muted">Base legal: {row.dispositivo_legal}</p>
      )}
    </div>
  );
};
