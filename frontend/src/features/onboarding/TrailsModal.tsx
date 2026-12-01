/** Trilhas prontas (Spec 0003, H6): começar sem medo, com um clique. */
import React, { useEffect } from 'react';
import { ArrowRight, Compass, Database, FileCode2, FolderTree, Route, X } from 'lucide-react';
import { TRAIL_TEMPLATES, type TrailTemplate } from '../../content/templates';

/** Por onde a exploração livre pode começar: a ferramenta de entrada da base que a pessoa tem. */
export type EntradaExploracao = 'ingest_nfe_xml' | 'ingest_sped' | 'ingest_database';

const ENTRADAS: { tipo: EntradaExploracao; rotulo: string; icone: React.ReactNode }[] = [
  { tipo: 'ingest_nfe_xml', rotulo: 'Notas fiscais (XML)', icone: <FileCode2 className="h-3.5 w-3.5" aria-hidden /> },
  { tipo: 'ingest_sped', rotulo: 'Arquivo SPED', icone: <FolderTree className="h-3.5 w-3.5" aria-hidden /> },
  { tipo: 'ingest_database', rotulo: 'Banco de dados', icone: <Database className="h-3.5 w-3.5" aria-hidden /> },
];

const SUGESTAO_TRATAMENTOS = ['Selecionar colunas', 'Limpeza de dados', 'Filtro', 'Agregação', 'Planilha (CSV)'];

/**
 * Exploração livre (sem trilha): começa pela base que a pessoa tem e deixa o tratamento por conta
 * dela. A entrada escolhida entra no canvas já selecionada, com o painel aberto para escolher os
 * arquivos.
 */
export const ExplorarLivre: React.FC<{ onComecar: (tipo: EntradaExploracao) => void }> = ({ onComecar }) => (
  <section
    aria-labelledby="explorar-livre"
    className="flex flex-col rounded-xl border border-dashed border-brand-border bg-brand-background p-4 text-left"
  >
    <span id="explorar-livre" className="inline-flex items-center gap-1.5 text-sm font-bold text-brand-secondary">
      <Compass className="h-4 w-4 text-brand-primary" aria-hidden /> Explorar livremente
    </span>
    <span className="mt-1 text-xs leading-snug text-brand-text">
      Sem roteiro: traga as bases que você tem e trate do seu jeito, ferramenta por ferramenta.
    </span>
    <span className="mt-2 text-[11px] text-brand-muted">
      Para: Quem quer investigar os próprios dados antes de decidir o que conferir.
    </span>
    <span className="mt-3 text-[11px] font-semibold text-brand-secondary">Comece pela sua base:</span>
    <div className="mt-1.5 flex flex-wrap gap-1.5">
      {ENTRADAS.map((e) => (
        <button
          key={e.tipo}
          type="button"
          onClick={() => onComecar(e.tipo)}
          className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border bg-brand-surface px-2.5 py-1.5 text-[11px] font-semibold text-brand-secondary transition hover:border-brand-primary focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary/50"
        >
          <span className="text-brand-primary">{e.icone}</span>
          {e.rotulo}
        </button>
      ))}
    </div>
    <p className="mt-3 text-[10.5px] leading-snug text-brand-muted">
      Depois, por exemplo:{' '}
      {SUGESTAO_TRATAMENTOS.map((t, i) => (
        <React.Fragment key={t}>
          {i > 0 && ' → '}
          <span className="font-semibold">{t}</span>
        </React.Fragment>
      ))}
      . As ferramentas ficam na barra à esquerda; a Consulta SQL aparece no modo Especialista.
    </p>
  </section>
);

interface TrailsModalProps {
  open: boolean;
  onClose: () => void;
  onPick: (trail: TrailTemplate) => void;
}

export const TrailCards: React.FC<{
  onPick: (trail: TrailTemplate) => void;
  /** Com esta função, aparece também a caixinha de exploração livre (tela de início do canvas). */
  onExplorar?: (tipo: EntradaExploracao) => void;
}> = ({ onPick, onExplorar }) => (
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
    {onExplorar && <ExplorarLivre onComecar={onExplorar} />}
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
