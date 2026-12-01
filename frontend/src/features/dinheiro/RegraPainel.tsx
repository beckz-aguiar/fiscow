/**
 * Painel da regra por cima da análise (Spec 0017, H5): mostra a regra exatamente como foi usada no
 * cálculo (cópia gravada na execução) e avisa se ela mudou depois. Não tira o usuário da análise.
 */
import React, { useEffect, useRef, useState } from 'react';
import { AlertTriangle, ExternalLink, Scale, X } from 'lucide-react';
import { fiscowApi } from '../../services/api';
import type { RegraNaExecucao } from '../../types/fiscow';

interface Props {
  runId: string;
  packId: string;
  ruleId: string;
  onFechar: () => void;
  onAbrirEmRegras: (packId: string, ruleId: string) => void;
}

const dataBR = (iso?: string | null) => (iso ? iso.split('-').reverse().join('/') : '');

export const RegraPainel: React.FC<Props> = ({ runId, packId, ruleId, onFechar, onAbrirEmRegras }) => {
  const [dados, setDados] = useState<RegraNaExecucao | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const fechar = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    let cancelado = false;
    setDados(null);
    setErro(null);
    fiscowApi
      .getRegraNaExecucao(runId, packId, ruleId)
      .then((r) => !cancelado && setDados(r))
      .catch((e: unknown) => !cancelado && setErro(e instanceof Error ? e.message : 'Não foi possível abrir a regra.'));
    return () => {
      cancelado = true;
    };
  }, [runId, packId, ruleId]);

  useEffect(() => {
    fechar.current?.focus();
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && onFechar();
    window.addEventListener('keydown', esc);
    return () => window.removeEventListener('keydown', esc);
  }, [onFechar]);

  const r = dados?.regra;
  return (
    <div className="fixed inset-0 z-40 flex justify-end bg-black/20" onClick={onFechar}>
      <aside
        role="dialog"
        aria-modal="true"
        aria-label="Regra aplicada no cálculo"
        onClick={(e) => e.stopPropagation()}
        className="flex h-full w-full max-w-md flex-col gap-3 overflow-y-auto border-l border-brand-border bg-brand-surface p-5 text-xs shadow-card"
      >
        <header className="flex items-start justify-between gap-2">
          <div className="flex items-center gap-2 text-brand-secondary">
            <Scale className="h-4 w-4 text-brand-primary" aria-hidden />
            <span className="text-[11px] font-bold uppercase tracking-wider text-brand-muted">Regra aplicada neste cálculo</span>
          </div>
          <button ref={fechar} type="button" onClick={onFechar} aria-label="Fechar" className="rounded p-1 text-brand-muted hover:text-brand-secondary">
            <X className="h-4 w-4" />
          </button>
        </header>
        {erro && <p role="alert" className="rounded-lg bg-status-excluded-bg p-3 text-status-excluded">{erro}</p>}
        {!dados && !erro && <p className="text-brand-muted">Carregando a regra...</p>}
        {dados && r && (
          <>
            <div>
              <h2 className="text-base font-extrabold text-brand-secondary">{r.titulo}</h2>
              <p className="mt-1 leading-snug text-brand-text">{r.descricao_simples}</p>
            </div>
            {dados.mudou_depois && (
              <p role="status" className="flex items-start gap-1.5 rounded-lg bg-status-warning-bg p-2.5 text-status-warning">
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />
                Esta regra mudou depois desta análise. Aqui está a versão usada no cálculo.
              </p>
            )}
            <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-2 rounded-xl border border-brand-border bg-brand-background p-3">
              <dt className="font-semibold text-brand-muted">Alíquota</dt>
              <dd className="font-bold text-brand-text">
                {r.aliquota_do_campo ? `a informada na própria linha (${r.aliquota_do_campo})` : `${String(r.aliquota_esperada).replace('.', ',')}%`}
              </dd>
              <dt className="font-semibold text-brand-muted">Base legal</dt>
              <dd className="text-brand-text">{r.dispositivo_legal}</dd>
              <dt className="font-semibold text-brand-muted">Vigência</dt>
              <dd className="text-brand-text">
                desde {dataBR(r.vigencia_inicio)}
                {r.vigencia_fim ? ` até ${dataBR(r.vigencia_fim)}` : ''}
              </dd>
              <dt className="font-semibold text-brand-muted">Fonte</dt>
              <dd className="break-words text-brand-text">{r.fonte || 'Não informada (regra criada ou editada pelo usuário)'}</dd>
              <dt className="font-semibold text-brand-muted">Tolerância</dt>
              <dd className="text-brand-text">R$ {String(r.tolerancia_valor).replace('.', ',')}</dd>
              <dt className="font-semibold text-brand-muted">Pacote</dt>
              <dd className="text-brand-text">
                {dados.pack_nome} · versão {dados.versao}
              </dd>
            </dl>
            {r.condicoes.length > 0 && (
              <div>
                <h3 className="mb-1 font-bold text-brand-secondary">Vale quando</h3>
                <ul className="space-y-1">
                  {r.condicoes.map((c, i) => (
                    <li key={i} className="rounded bg-brand-background px-2 py-1 font-mono text-[11px] text-brand-text">
                      {c.campo} {c.operador} {Array.isArray(c.valor) ? (c.valor as unknown[]).join(', ') : String(c.valor ?? '')}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            <button
              type="button"
              onClick={() => onAbrirEmRegras(dados.pack_id, r.rule_id)}
              className="mt-auto inline-flex items-center justify-center gap-1.5 rounded-lg border border-brand-border bg-brand-background px-3 py-2 font-semibold text-brand-secondary hover:border-brand-primary"
            >
              <ExternalLink className="h-3.5 w-3.5" aria-hidden /> Abrir em Regras tributárias
            </button>
          </>
        )}
      </aside>
    </div>
  );
};
