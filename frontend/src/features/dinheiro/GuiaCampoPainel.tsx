/**
 * "O que é este campo" (Spec 0017, H7.5): abre, por cima da análise, o registro e o campo exatos do
 * Guia SPED de onde veio um valor do Raio-X. Reaproveita a visão de registros da aba Guias SPED.
 */
import React, { useEffect, useRef } from 'react';
import { BookOpen, ExternalLink, X } from 'lucide-react';
import type { SpedKind } from '../../types/fiscow';
import { RegistrosView } from '../guias/RegistrosView';

interface Props {
  sped: SpedKind;
  registro: string;
  campo: string;
  onFechar: () => void;
  onAbrirEmGuias: () => void;
}

export const GuiaCampoPainel: React.FC<Props> = ({ sped, registro, campo, onFechar, onAbrirEmGuias }) => {
  const fechar = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    fechar.current?.focus();
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && onFechar();
    window.addEventListener('keydown', esc);
    return () => window.removeEventListener('keydown', esc);
  }, [onFechar]);

  return (
    <div className="fixed inset-0 z-40 flex justify-end bg-black/20" onClick={onFechar}>
      <aside
        role="dialog"
        aria-modal="true"
        aria-label={`Campo ${campo} do registro ${registro} no Guia SPED`}
        onClick={(e) => e.stopPropagation()}
        className="flex h-full w-full max-w-5xl flex-col border-l border-brand-border bg-brand-surface text-xs shadow-card"
      >
        <header className="flex items-center justify-between gap-2 border-b border-brand-border px-4 py-2.5">
          <span className="flex items-center gap-2 font-bold text-brand-secondary">
            <BookOpen className="h-4 w-4 text-brand-primary" aria-hidden />
            De onde veio este valor: {registro} › {campo}
          </span>
          <span className="flex items-center gap-1">
            <button type="button" onClick={onAbrirEmGuias} className="inline-flex items-center gap-1 rounded-lg border border-brand-border px-2.5 py-1 font-semibold text-brand-secondary hover:border-brand-primary">
              <ExternalLink className="h-3.5 w-3.5" aria-hidden /> Abrir em Guias SPED
            </button>
            <button ref={fechar} type="button" onClick={onFechar} aria-label="Fechar" className="rounded p-1 text-brand-muted hover:text-brand-secondary">
              <X className="h-4 w-4" />
            </button>
          </span>
        </header>
        <div className="min-h-0 flex-1">
          <RegistrosView sped={sped} initial={registro} campo={campo} onRulesChanged={() => undefined} />
        </div>
      </aside>
    </div>
  );
};
