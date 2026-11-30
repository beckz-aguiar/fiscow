/**
 * <Term>: sublinha um termo técnico e mostra a explicação simples ao passar o mouse ou focar
 * com o teclado (Constituição Art. VII §2 · WCAG 2.2: conteúdo em hover/focus dispensável com Esc).
 */
import React, { useEffect, useId, useRef, useState } from 'react';
import { ExternalLink } from 'lucide-react';
import { glossaryById, glossaryForColumn, type GlossaryEntry } from '../../content/glossary';

interface TermProps {
  /** Id do verbete no glossário. */
  id?: string;
  /** Ou: nome da coluna de tabela associada ao verbete. */
  column?: string;
  children: React.ReactNode;
  className?: string;
}

export const Term: React.FC<TermProps> = ({ id, column, children, className = '' }) => {
  const entry: GlossaryEntry | undefined = id
    ? glossaryById(id)
    : column
      ? glossaryForColumn(column)
      : undefined;
  const [open, setOpen] = useState(false);
  const tooltipId = useId();
  const closeTimer = useRef<number | null>(null);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open]);

  if (!entry) return <span className={className}>{children}</span>;

  const show = () => {
    if (closeTimer.current) window.clearTimeout(closeTimer.current);
    setOpen(true);
  };
  const hide = () => {
    closeTimer.current = window.setTimeout(() => setOpen(false), 120);
  };

  return (
    <span className={`relative inline-flex ${className}`} onMouseEnter={show} onMouseLeave={hide}>
      <span
        tabIndex={0}
        aria-describedby={open ? tooltipId : undefined}
        onFocus={show}
        onBlur={hide}
        className="cursor-help underline decoration-brand-muted decoration-dotted underline-offset-2 focus:outline-none focus-visible:rounded focus-visible:ring-2 focus-visible:ring-brand-primary/50"
      >
        {children}
      </span>
      {open && (
        <span
          id={tooltipId}
          role="tooltip"
          className="absolute left-0 top-full z-[70] mt-1.5 block w-72 rounded-lg border border-brand-border bg-brand-surface p-3 text-left text-[11.5px] font-normal normal-case tracking-normal text-brand-text shadow-2xl"
        >
          <span className="block text-xs font-bold text-brand-secondary">{entry.termo}</span>
          <span className="mt-1 block leading-snug">{entry.simples}</span>
          {entry.exemplo && (
            <span className="mt-1.5 block text-brand-muted">
              <strong className="font-semibold">Exemplo:</strong> {entry.exemplo}
            </span>
          )}
          {entry.fonte && (
            <a
              href={entry.fonte.url}
              target="_blank"
              rel="noreferrer noopener"
              className="mt-1.5 inline-flex items-center gap-1 text-[11px] font-semibold text-brand-primary hover:underline"
            >
              Fonte oficial: {entry.fonte.titulo}
              <ExternalLink className="h-3 w-3" aria-hidden />
            </a>
          )}
        </span>
      )}
    </span>
  );
};
