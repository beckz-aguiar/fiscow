/**
 * "Entender o cálculo": cascata do ICMS de um item (Spec 0003, H5).
 * Base → × alíquota esperada → ICMS esperado → ICMS na nota → diferença, cada passo com a
 * fórmula em texto. SVG acessível (role="img" + descrição), cores com texto e não só cor.
 */
import React from 'react';
import { X } from 'lucide-react';
import { SITUACAO_TEXT } from '../../content/labels';

interface IcmsWaterfallProps {
  row: Record<string, unknown>;
  onClose: () => void;
}

const brl = (v: number) => v.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
const pct = (v: number) => `${v.toLocaleString('pt-BR', { maximumFractionDigits: 4 })}%`;

export function canExplainIcms(row: Record<string, unknown>): boolean {
  return ['v_bc_icms', 'aliquota_esperada', 'icms_esperado', 'v_icms'].every(
    (k) => typeof row[k] === 'number',
  );
}

export const IcmsWaterfall: React.FC<IcmsWaterfallProps> = ({ row, onClose }) => {
  const base = Number(row.v_bc_icms);
  const aliqEsp = Number(row.aliquota_esperada);
  const aliqNota = Number(row.p_icms ?? 0);
  const esperado = Number(row.icms_esperado);
  const nota = Number(row.v_icms);
  const diferenca = Number(row.diferenca_icms ?? nota - esperado);
  const situacao = String(row.situacao_fiscal ?? '');

  const bars = [
    { label: 'ICMS esperado', valor: esperado, kind: 'esperado' as const },
    { label: 'ICMS na nota', valor: nota, kind: 'nota' as const },
    { label: 'Diferença', valor: diferenca, kind: 'dif' as const },
  ];
  const max = Math.max(esperado, nota, Math.abs(diferenca), 0.01);
  const W = 420;
  const H = 150;
  const barW = 90;
  const scale = (v: number) => (Math.abs(v) / max) * (H - 40);

  const steps = [
    `Base de cálculo do item: ${brl(base)}.`,
    `Alíquota que a regra indica: ${pct(aliqEsp)}${row.regra_titulo ? ` (${String(row.regra_titulo)})` : ''}.`,
    `ICMS esperado = ${brl(base)} × ${pct(aliqEsp)} = ${brl(esperado)} (arredondado em centavos).`,
    `ICMS destacado na nota: ${brl(nota)}${aliqNota ? ` (alíquota na nota: ${pct(aliqNota)})` : ''}.`,
    `Diferença = ${brl(nota)} − ${brl(esperado)} = ${brl(diferenca)}.`,
  ];
  const description = steps.join(' ');

  return (
    <aside
      aria-label="Entender o cálculo do ICMS"
      className="flex h-full w-[460px] shrink-0 flex-col border-l border-brand-border bg-brand-surface"
    >
      <div className="flex items-center justify-between border-b border-brand-border px-3 py-2">
        <h3 className="text-xs font-bold text-brand-secondary">Entender o cálculo</h3>
        <button type="button" onClick={onClose} aria-label="Fechar" className="rounded p-1 text-brand-muted hover:bg-brand-background">
          <X className="h-3.5 w-3.5" />
        </button>
      </div>
      <div className="flex-1 space-y-3 overflow-y-auto p-3 text-xs">
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={description} className="w-full">
          <line x1="0" y1={H - 20} x2={W} y2={H - 20} stroke="var(--brand-border)" />
          {bars.map((bar, idx) => {
            const h = scale(bar.valor);
            const x = 30 + idx * (barW + 45);
            const y = H - 20 - h;
            const fill =
              bar.kind === 'esperado'
                ? 'var(--brand-accent)'
                : bar.kind === 'nota'
                  ? 'var(--brand-primary)'
                  : Math.abs(bar.valor) < 0.005
                    ? 'var(--status-approved)'
                    : 'var(--status-warning)';
            return (
              <g key={bar.label}>
                <rect x={x} y={y} width={barW} height={Math.max(h, 1.5)} rx={4} fill={fill} />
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
        <ol className="list-decimal space-y-1 pl-4 text-brand-text">
          {steps.map((s) => (
            <li key={s}>{s}</li>
          ))}
        </ol>
        {situacao && (
          <p className="rounded-lg border border-brand-border bg-brand-background px-3 py-2">
            <strong>Resultado: {SITUACAO_TEXT[situacao] ?? situacao}.</strong>{' '}
            {situacao === 'DIVERGENTE_A_MAIOR' &&
              'A nota destacou mais ICMS do que a regra indica. Pode haver crédito a recuperar ou erro de cadastro — confirme com seu contador.'}
            {situacao === 'DIVERGENTE_A_MENOR' &&
              'A nota destacou menos ICMS do que a regra indica. Pode haver imposto a regularizar, ou um benefício fiscal não previsto na regra.'}
            {situacao === 'CONFORME' && 'A diferença está dentro da tolerância da regra.'}
          </p>
        )}
        {typeof row.dispositivo_legal === 'string' && (
          <p className="text-[11px] text-brand-muted">Base legal: {row.dispositivo_legal}</p>
        )}
      </div>
    </aside>
  );
};
