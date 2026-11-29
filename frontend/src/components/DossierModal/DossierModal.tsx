import React, { useState } from 'react';
import { Code2, Download, Eye, RefreshCw, X } from 'lucide-react';
import type { DossierResult } from '../../types/fiscow';

interface DossierModalProps {
  open: boolean;
  dossier: DossierResult | null;
  recompiling: boolean;
  onRecompileWithCurrentTheme: () => void;
  onClose: () => void;
}

export const DossierModal: React.FC<DossierModalProps> = ({
  open,
  dossier,
  recompiling,
  onRecompileWithCurrentTheme,
  onClose,
}) => {
  const [viewMode, setViewMode] = useState<'html' | 'markdown'>('html');

  if (!open || !dossier) return null;

  const downloadFile = (content: string, filename: string, mime: string) => {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-brand-secondary/45 p-4 backdrop-blur-[1px]">
      <div className="flex h-[90vh] w-full max-w-5xl flex-col overflow-hidden rounded-2xl border border-brand-border bg-brand-surface shadow-2xl">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-brand-border px-5 py-3.5">
          <div>
            <h2 className="text-sm font-bold text-brand-secondary">{dossier.title}</h2>
            <p className="text-xs text-brand-muted">
              Execução <code>{dossier.run_id}</code> · Gerado deterministicamente em{' '}
              {dossier.generated_at}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex rounded-lg border border-brand-border bg-brand-background p-0.5">
              <button
                type="button"
                onClick={() => setViewMode('html')}
                className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-semibold ${
                  viewMode === 'html'
                    ? 'bg-brand-primary text-brand-surface'
                    : 'text-brand-muted hover:text-brand-text'
                }`}
              >
                <Eye className="h-3.5 w-3.5" />
                Prévia HTML
              </button>
              <button
                type="button"
                onClick={() => setViewMode('markdown')}
                className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-semibold ${
                  viewMode === 'markdown'
                    ? 'bg-brand-primary text-brand-surface'
                    : 'text-brand-muted hover:text-brand-text'
                }`}
              >
                <Code2 className="h-3.5 w-3.5" />
                Markdown
              </button>
            </div>

            <button
              type="button"
              onClick={onRecompileWithCurrentTheme}
              disabled={recompiling}
              className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border bg-brand-background px-3 py-1.5 text-xs font-semibold text-brand-secondary hover:border-brand-primary disabled:opacity-60"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${recompiling ? 'animate-spin' : ''}`} />
              Aplicar Tema Atual
            </button>

            <button
              type="button"
              onClick={() =>
                downloadFile(
                  dossier.html,
                  `dossie-${dossier.run_id}.html`,
                  'text/html;charset=utf-8',
                )
              }
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-primary px-3 py-1.5 text-xs font-semibold text-brand-surface hover:opacity-90"
            >
              <Download className="h-3.5 w-3.5" />
              Baixar HTML
            </button>

            <button
              type="button"
              onClick={() =>
                downloadFile(
                  dossier.markdown,
                  `dossie-${dossier.run_id}.md`,
                  'text/markdown;charset=utf-8',
                )
              }
              className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border bg-brand-surface px-3 py-1.5 text-xs font-semibold text-brand-secondary hover:border-brand-primary"
            >
              <Download className="h-3.5 w-3.5" />
              Baixar MD
            </button>

            <button
              type="button"
              onClick={onClose}
              aria-label="Fechar Dossiê"
              className="rounded-lg p-1.5 text-brand-muted hover:bg-brand-background"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        <div className="flex-1 overflow-auto bg-brand-background">
          {viewMode === 'html' ? (
            <iframe
              title="Prévia do Dossiê Fiscal"
              srcDoc={dossier.html}
              className="h-full w-full border-0"
              sandbox="allow-same-origin"
            />
          ) : (
            <pre className="whitespace-pre-wrap p-6 font-mono text-xs leading-relaxed text-brand-text">
              {dossier.markdown}
            </pre>
          )}
        </div>
      </div>
    </div>
  );
};
