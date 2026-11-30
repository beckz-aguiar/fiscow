/** Trilhas prontas (Spec 0003, H6): começar sem medo, com um clique. */
import React, { useEffect } from 'react';
import { ArrowRight, Route, X } from 'lucide-react';
import { TRAIL_TEMPLATES, type TrailTemplate } from '../../content/templates';

interface TrailsModalProps {
  open: boolean;
  onClose: () => void;
  onPick: (trail: TrailTemplate) => void;
}

export const TrailCards: React.FC<{ onPick: (trail: TrailTemplate) => void }> = ({ onPick }) => (
  <div className="grid gap-3 md:grid-cols-3">
    {TRAIL_TEMPLATES.map((trail) => (
      <button
        key={trail.id}
        type="button"
        onClick={() => onPick(trail)}
        className="group flex flex-col rounded-xl border border-brand-border bg-brand-background p-4 text-left transition hover:border-brand-primary focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary/50"
      >
        <span className="text-sm font-bold text-brand-secondary">{trail.titulo}</span>
        <span className="mt-1 text-xs leading-snug text-brand-text">{trail.resumo}</span>
        <span className="mt-2 text-[11px] text-brand-muted">Para: {trail.paraQuem}</span>
        <ol className="mt-3 flex flex-wrap items-center gap-1 text-[10.5px] font-semibold text-brand-primary">
          {trail.passos.map((p, i) => (
            <li key={p} className="inline-flex items-center gap-1">
              {i > 0 && <ArrowRight className="h-3 w-3 text-brand-muted" aria-hidden />}
              {p}
            </li>
          ))}
        </ol>
      </button>
    ))}
  </div>
);

export const TrailsModal: React.FC<TrailsModalProps> = ({ open, onClose, onPick }) => {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  if (!open) return null;
  return (
    <div role="dialog" aria-modal="true" aria-labelledby="trails-title" className="fixed inset-0 z-[60] flex items-center justify-center bg-black/45 p-4">
      <div className="w-full max-w-4xl rounded-2xl border border-brand-border bg-brand-surface p-5 shadow-2xl">
        <div className="mb-4 flex items-start justify-between gap-3">
          <div>
            <h2 id="trails-title" className="inline-flex items-center gap-2 text-base font-extrabold text-brand-secondary">
              <Route className="h-5 w-5 text-brand-primary" aria-hidden />
              Trilhas prontas
            </h2>
            <p className="mt-1 text-xs text-brand-muted">
              Fluxos completos, com uma anotação explicando cada passo. Começam com arquivos de
              exemplo; depois é só trocar pelos seus.
            </p>
          </div>
          <button type="button" onClick={onClose} aria-label="Fechar" className="rounded p-1 text-brand-muted hover:bg-brand-background">
            <X className="h-4 w-4" />
          </button>
        </div>
        <TrailCards
          onPick={(trail) => {
            onPick(trail);
            onClose();
          }}
        />
      </div>
    </div>
  );
};
