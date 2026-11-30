/** "Mapa do arquivo": um cartão por bloco, em linguagem natural (Spec 0002, H1). */
import React from 'react';
import { AlertTriangle, CheckCircle2 } from 'lucide-react';
import type { SpedBlockSummary } from '../../types/fiscow';

interface SpedMapProps {
  blocos: SpedBlockSummary[];
  activeBlock: string | null;
  onOpenBlock: (bloco: SpedBlockSummary) => void;
}

export const SpedMap: React.FC<SpedMapProps> = ({ blocos, activeBlock, onOpenBlock }) => {
  const comDados = blocos.filter((b) => b.registros.length > 0 || b.alertas > 0);
  const semDados = blocos.filter((b) => b.registros.length === 0 && b.alertas === 0);
  return (
    <section aria-label="Mapa do arquivo" className="space-y-2">
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 xl:grid-cols-4">
        {comDados.map((bloco) => {
          const active = activeBlock === bloco.bloco;
          const ok = bloco.alertas === 0;
          return (
            <button
              key={bloco.bloco}
              type="button"
              onClick={() => onOpenBlock(bloco)}
              className={`flex flex-col gap-1 rounded-xl border p-3 text-left transition focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary/50 ${
                active
                  ? 'border-brand-primary bg-brand-primary/10'
                  : 'border-brand-border bg-brand-background hover:border-brand-primary/60'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-[11px] font-bold uppercase tracking-wider text-brand-muted">
                  Bloco {bloco.bloco}
                </span>
                {ok ? (
                  <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-status-approved">
                    <CheckCircle2 className="h-3.5 w-3.5" aria-hidden /> íntegro
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 rounded-full bg-status-excluded-bg px-2 py-0.5 text-[11px] font-bold text-status-excluded">
                    <AlertTriangle className="h-3.5 w-3.5" aria-hidden />
                    {bloco.alertas} {bloco.alertas === 1 ? 'alerta' : 'alertas'}
                  </span>
                )}
              </div>
              <span className="text-sm font-bold text-brand-secondary">{bloco.nome}</span>
              <span className="text-xs leading-snug text-brand-text">{bloco.frase}</span>
            </button>
          );
        })}
      </div>
      {semDados.length > 0 && (
        <p className="text-[11px] text-brand-muted">
          Blocos sem movimento neste arquivo:{' '}
          {semDados.map((b) => `${b.bloco} (${b.nome})`).join(', ')}.
        </p>
      )}
    </section>
  );
};
