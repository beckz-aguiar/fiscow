import React, { useRef, useState } from 'react';
import { useFecharAoClicarFora } from '../../hooks/useFecharAoClicarFora';
import { Code2, Download, Eye, FileDown, ListChecks, Loader2, X } from 'lucide-react';
import { DossierSectionsPicker } from '../../features/dossier/DossierSectionsPicker';
import type { DossierResult } from '../../types/fiscow';

interface DossierModalProps {
  open: boolean;
  dossier: DossierResult | null;
  loadingTheme?: boolean;
  onClose: () => void;
  /** Gera o PDF do Dossiê (no backend, a partir da execução). */
  onRequestPdf?: () => Promise<Blob>;
  /** Seções escolhidas no fluxo (null = todas). */
  sections?: string[] | null;
  /** Salva a escolha no fluxo e regenera o Dossiê. */
  onChangeSections?: (secoes: string[]) => Promise<void>;
}

function blobToBase64(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(',', 2)[1] ?? '');
    reader.onerror = () => reject(reader.error ?? new Error('Falha ao ler o PDF.'));
    reader.readAsDataURL(blob);
  });
}

export const DossierModal: React.FC<DossierModalProps> = ({
  open,
  dossier,
  loadingTheme = false,
  onClose,
  onRequestPdf,
  sections = null,
  onChangeSections,
}) => {
  const [viewMode, setViewMode] = useState<'html' | 'markdown'>('html');
  const [saveNotice, setSaveNotice] = useState<string | null>(null);
  const [pdfBusy, setPdfBusy] = useState(false);
  const [sectionsOpen, setSectionsOpen] = useState(false);
  const secoesRef = useRef<HTMLDivElement | null>(null);
  useFecharAoClicarFora(sectionsOpen, secoesRef, () => setSectionsOpen(false));
  const [draft, setDraft] = useState<string[] | null>(sections);
  const [applying, setApplying] = useState(false);

  if (!open || !dossier) return null;

  const exportFile = async (content: string, filename: string, kind: 'html' | 'md') => {
    setSaveNotice(null);
    const desktopApi = window.pywebview?.api;
    if (desktopApi) {
      const res = await desktopApi.save_text_file(filename, content, kind);
      if (res.saved && res.path) {
        setSaveNotice(`Salvo em: ${res.path}`);
      }
      return;
    }
    const mime = kind === 'html' ? 'text/html;charset=utf-8' : 'text/markdown;charset=utf-8';
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.click();
    URL.revokeObjectURL(url);
  };

  const exportPdf = async () => {
    if (!onRequestPdf) return;
    setSaveNotice(null);
    setPdfBusy(true);
    try {
      const blob = await onRequestPdf();
      const filename = `dossie-${dossier.run_id}.pdf`;
      const desktopApi = window.pywebview?.api;
      if (desktopApi?.save_binary_file) {
        const res = await desktopApi.save_binary_file(filename, await blobToBase64(blob), 'pdf');
        if (res.saved && res.path) setSaveNotice(`Salvo em: ${res.path}`);
        return;
      }
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = filename;
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setSaveNotice(err instanceof Error ? err.message : 'Não foi possível gerar o PDF.');
    } finally {
      setPdfBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-brand-background/80 p-2.5 backdrop-blur-xs">
      <div className="flex h-[94vh] w-[96vw] max-w-[1640px] flex-col overflow-hidden rounded-xl border border-brand-border bg-brand-surface shadow-2xl">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-brand-border px-4 py-3">
          <div>
            <h2 className="text-sm font-bold text-brand-secondary">{dossier.title}</h2>
            <p className="text-[11px] text-brand-muted">
              Execução <code>{dossier.run_id}</code> · {dossier.generated_at}
              {saveNotice && <span className="ml-2 text-status-approved">· {saveNotice}</span>}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex rounded-lg border border-brand-border bg-brand-background p-0.5">
              <button
                type="button"
                onClick={() => setViewMode('html')}
                className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-semibold ${
                  viewMode === 'html'
                    ? 'bg-brand-primary text-brand-on-primary'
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
                    ? 'bg-brand-primary text-brand-on-primary'
                    : 'text-brand-muted hover:text-brand-text'
                }`}
              >
                <Code2 className="h-3.5 w-3.5" />
                Markdown
              </button>
            </div>

            {onChangeSections && (
              <div className="relative" ref={secoesRef}>
                <button
                  type="button"
                  onClick={() => {
                    setDraft(sections);
                    setSectionsOpen((v) => !v);
                  }}
                  aria-expanded={sectionsOpen}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border bg-brand-background px-3 py-1.5 text-xs font-semibold text-brand-secondary hover:border-brand-primary"
                >
                  <ListChecks className="h-3.5 w-3.5" />
                  Conteúdo
                </button>
                {sectionsOpen && (
                  <div className="absolute right-0 top-10 z-10 w-80 rounded-xl border border-brand-border bg-brand-surface p-3 shadow-2xl">
                    <div className="mb-1 text-xs font-bold text-brand-secondary">O que entra no Dossiê</div>
                    <p className="mb-2 text-[11px] leading-snug text-brand-muted">
                      Vale para a prévia, o HTML, o Markdown e o PDF, e fica salvo no fluxo.
                    </p>
                    <div className="max-h-72 overflow-y-auto pr-1">
                      <DossierSectionsPicker value={draft} onChange={setDraft} disabled={applying} />
                    </div>
                    <div className="mt-2 flex justify-end gap-2">
                      <button
                        type="button"
                        onClick={() => setSectionsOpen(false)}
                        className="rounded-lg px-2.5 py-1 text-xs text-brand-muted hover:text-brand-secondary"
                      >
                        Cancelar
                      </button>
                      <button
                        type="button"
                        disabled={applying || draft === null}
                        onClick={() => {
                          if (draft === null) return;
                          setApplying(true);
                          void onChangeSections(draft).finally(() => {
                            setApplying(false);
                            setSectionsOpen(false);
                          });
                        }}
                        className="rounded-lg bg-brand-primary px-3 py-1 text-xs font-bold text-brand-on-primary disabled:opacity-50"
                      >
                        {applying ? 'Aplicando...' : 'Aplicar'}
                      </button>
                    </div>
                  </div>
                )}
              </div>
            )}

            {onRequestPdf && (
              <button
                type="button"
                onClick={() => void exportPdf()}
                disabled={pdfBusy || loadingTheme}
                className="inline-flex items-center gap-1.5 rounded-lg bg-brand-primary px-3 py-1.5 text-xs font-bold text-brand-on-primary hover:opacity-95 disabled:opacity-60"
              >
                {pdfBusy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <FileDown className="h-3.5 w-3.5" />}
                {pdfBusy ? 'Gerando PDF...' : 'Baixar PDF'}
              </button>
            )}

            <button
              type="button"
              onClick={() => void exportFile(dossier.html, `dossie-${dossier.run_id}.html`, 'html')}
              className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border bg-brand-background px-3 py-1.5 text-xs font-semibold text-brand-secondary hover:border-brand-primary"
            >
              <Download className="h-3.5 w-3.5" />
              Salvar HTML
            </button>

            <button
              type="button"
              onClick={() => void exportFile(dossier.markdown, `dossie-${dossier.run_id}.md`, 'md')}
              className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border bg-brand-background px-3 py-1.5 text-xs font-semibold text-brand-secondary hover:border-brand-primary"
            >
              <Download className="h-3.5 w-3.5" />
              Salvar MD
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
          {loadingTheme ? (
            <div className="flex h-full items-center justify-center text-xs text-brand-muted">
              Atualizando Dossiê no tema ativo...
            </div>
          ) : viewMode === 'html' ? (
            <iframe
              key={dossier.generated_at + dossier.html.length}
              title="Prévia do Dossiê Fiscal"
              srcDoc={dossier.html}
              className="h-full w-full border-0"
              sandbox="allow-same-origin"
            />
          ) : (
            <pre className="whitespace-pre-wrap p-5 font-mono text-xs leading-relaxed text-brand-text">
              {dossier.markdown}
            </pre>
          )}
        </div>
      </div>
    </div>
  );
};
