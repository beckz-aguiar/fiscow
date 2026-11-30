/**
 * <Term>: explica um termo técnico ao passar o mouse ou focar com o teclado
 * (Constituição Art. VII §2 · WCAG 2.2: conteúdo em hover/focus dispensável com Esc).
 *
 * A dica é renderizada num portal com posição fixa: nunca é cortada por cabeçalhos de tabela,
 * listas com rolagem ou caixas com `overflow: hidden`.
 *
 * Variantes:
 * - `inline`: sublinha o próprio texto (uso em frases e fichas);
 * - `icon`: mostra um pequeno ⓘ ao lado, deixando o texto livre para outras ações (ex.: ordenar).
 */
import React, { useCallback, useEffect, useId, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { ExternalLink, Info } from 'lucide-react';
import { glossaryById, glossaryForColumn, type GlossaryEntry } from '../../content/glossary';

interface TermProps {
  /** Id do verbete no glossário. */
  id?: string;
  /** Ou: nome da coluna de tabela associada ao verbete. */
  column?: string;
  children?: React.ReactNode;
  className?: string;
  variant?: 'inline' | 'icon';
}

const TOOLTIP_WIDTH = 288;

export const Term: React.FC<TermProps> = ({
  id,
  column,
  children,
  className = '',
  variant = 'inline',
}) => {
  const entry: GlossaryEntry | undefined = id
    ? glossaryById(id)
    : column
      ? glossaryForColumn(column)
      : undefined;
  const [pos, setPos] = useState<{ top: number; left: number } | null>(null);
  const tooltipId = useId();
  const triggerRef = useRef<HTMLSpanElement | null>(null);
  const closeTimer = useRef<number | null>(null);

  const show = useCallback(() => {
    if (closeTimer.current) window.clearTimeout(closeTimer.current);
    const rect = triggerRef.current?.getBoundingClientRect();
    if (!rect) return;
    const left = Math.min(window.innerWidth - TOOLTIP_WIDTH - 12, Math.max(12, rect.left - 8));
    const below = rect.bottom + 6;
    const top = below + 180 > window.innerHeight ? Math.max(12, rect.top - 186) : below;
    setPos({ top, left });
  }, []);

  const hide = useCallback(() => {
    closeTimer.current = window.setTimeout(() => setPos(null), 140);
  }, []);

  useEffect(() => {
    if (!pos) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setPos(null);
    };
    const onScroll = () => setPos(null);
    window.addEventListener('keydown', onKey);
    window.addEventListener('scroll', onScroll, true);
    return () => {
      window.removeEventListener('keydown', onKey);
      window.removeEventListener('scroll', onScroll, true);
    };
  }, [pos]);

  if (!entry) return <span className={className}>{children}</span>;

  const trigger =
    variant === 'icon' ? (
      <span
        ref={triggerRef}
        role="button"
        tabIndex={0}
        aria-label={`O que é ${entry.termo}?`}
        aria-describedby={pos ? tooltipId : undefined}
        onFocus={show}
        onBlur={hide}
        onClick={(e) => e.stopPropagation()}
        className="inline-flex shrink-0 cursor-help items-center rounded text-brand-muted hover:text-brand-primary focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary/50"
      >
        <Info className="h-3 w-3" aria-hidden />
      </span>
    ) : (
      <span
        ref={triggerRef}
        tabIndex={0}
        aria-describedby={pos ? tooltipId : undefined}
        onFocus={show}
        onBlur={hide}
        className="cursor-help underline decoration-brand-muted decoration-dotted underline-offset-2 focus:outline-none focus-visible:rounded focus-visible:ring-2 focus-visible:ring-brand-primary/50"
      >
        {children}
      </span>
    );

  return (
    <span className={`inline-flex items-center gap-1 ${className}`} onMouseEnter={show} onMouseLeave={hide}>
      {variant === 'icon' && children}
      {trigger}
      {pos &&
        createPortal(
          <span
            id={tooltipId}
            role="tooltip"
            onMouseEnter={show}
            onMouseLeave={hide}
            style={{ top: pos.top, left: pos.left, width: TOOLTIP_WIDTH }}
            className="fixed z-[200] block rounded-lg border border-brand-border bg-brand-surface p-3 text-left text-[11.5px] font-normal normal-case tracking-normal text-brand-text shadow-2xl"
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
          </span>,
          document.body,
        )}
    </span>
  );
};
