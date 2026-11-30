/**
 * Aba "Reforma Tributária" dos Guias SPED (Spec 0014): siglas novas, linha do tempo 2026–2033, o
 * que muda a partir de 2027 e o que ainda está pendente. Conteúdo só de consulta, em
 * content/reforma.ts, com base legal e situação de cada item.
 */
import React from 'react';
import { AlertTriangle, CalendarClock, ExternalLink, Landmark, ListChecks } from 'lucide-react';
import {
  LINHA_DO_TEMPO,
  MUDANCAS_2027,
  NO_FISCOW,
  PENDENCIAS,
  RESUMO,
  REVISADO_EM,
  SIGLAS,
  type Fonte,
  type Situacao,
} from '../../content/reforma';

const SITUACAO: Record<Situacao, { rotulo: string; cls: string }> = {
  vigente: { rotulo: 'Em vigor', cls: 'bg-status-approved-bg text-status-approved' },
  previsto: { rotulo: 'Previsto em lei', cls: 'bg-brand-primary/10 text-brand-primary' },
  pendente: { rotulo: 'Pendente', cls: 'bg-status-warning-bg text-status-warning' },
};

const Fontes: React.FC<{ fontes: Fonte[] }> = ({ fontes }) => (
  <p className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-[10.5px] text-brand-muted">
    <span className="font-semibold">Fonte:</span>
    {fontes.map((f) =>
      f.url ? (
        <a key={f.titulo} href={f.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-0.5 hover:text-brand-primary hover:underline">
          {f.titulo}
          <ExternalLink className="h-2.5 w-2.5" aria-hidden />
        </a>
      ) : (
        <span key={f.titulo}>{f.titulo}</span>
      ),
    )}
  </p>
);

const Titulo: React.FC<{ id: string; icon: React.ReactNode; children: React.ReactNode }> = ({ id, icon, children }) => (
  <h3 id={id} className="flex items-center gap-1.5 text-sm font-bold text-brand-secondary">
    <span className="text-brand-primary">{icon}</span>
    {children}
  </h3>
);

export const ReformaView: React.FC = () => (
  <div className="mx-auto max-w-5xl space-y-7 p-6">
    <header>
      <h2 className="text-lg font-extrabold text-brand-secondary">{RESUMO.titulo}</h2>
      {RESUMO.paragrafos.map((p) => (
        <p key={p.slice(0, 20)} className="mt-2 text-sm leading-relaxed text-brand-text">
          {p}
        </p>
      ))}
      <Fontes fontes={RESUMO.base} />
      <p className="mt-2 inline-flex items-center gap-1.5 rounded-lg bg-brand-surface px-2.5 py-1 text-[11px] text-brand-muted ring-1 ring-brand-border">
        <CalendarClock className="h-3.5 w-3.5 text-brand-primary" aria-hidden />
        <span>
          Situação revisada em <b className="text-brand-secondary">{REVISADO_EM}</b>. Material de consulta: não substitui a
          legislação nem a análise de um profissional.
        </span>
      </p>
    </header>

    <section aria-labelledby="rt-tempo">
      <Titulo id="rt-tempo" icon={<CalendarClock className="h-4 w-4" aria-hidden />}>
        Linha do tempo
      </Titulo>
      <ol className="mt-3 space-y-2">
        {LINHA_DO_TEMPO.map((e) => (
          <li key={e.ano} className="grid gap-3 rounded-xl border border-brand-border bg-brand-surface p-3 sm:grid-cols-[110px_1fr]">
            <div>
              <div className="text-base font-extrabold text-brand-primary">{e.ano}</div>
              <span className={`mt-1 inline-block rounded-full px-1.5 py-px text-[10px] font-semibold ${SITUACAO[e.situacao].cls}`}>
                {SITUACAO[e.situacao].rotulo}
              </span>
            </div>
            <div>
              <div className="text-xs font-bold text-brand-secondary">{e.titulo}</div>
              <ul className="mt-1 list-disc space-y-0.5 pl-4 text-xs leading-snug text-brand-text">
                {e.itens.map((i) => (
                  <li key={i}>{i}</li>
                ))}
              </ul>
              <Fontes fontes={e.base} />
            </div>
          </li>
        ))}
      </ol>
    </section>

    <section aria-labelledby="rt-siglas">
      <Titulo id="rt-siglas" icon={<Landmark className="h-4 w-4" aria-hidden />}>
        As novas siglas
      </Titulo>
      <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {SIGLAS.map((s) => (
          <div key={s.sigla} className="rounded-xl border border-brand-border bg-brand-surface p-3">
            <div className="flex items-baseline gap-1.5">
              <span className="font-mono text-sm font-extrabold text-brand-primary">{s.sigla}</span>
              <span className="text-[11px] font-semibold text-brand-secondary">{s.nome}</span>
            </div>
            <p className="mt-1 text-[11.5px] leading-snug text-brand-text">{s.explicacao}</p>
            {s.base && <p className="mt-1 text-[10.5px] text-brand-muted">Base: {s.base}</p>}
          </div>
        ))}
      </div>
    </section>

    <section aria-labelledby="rt-2027">
      <Titulo id="rt-2027" icon={<ListChecks className="h-4 w-4" aria-hidden />}>
        O que muda a partir de 2027 nos documentos e no SPED
      </Titulo>
      <div className="mt-3 grid gap-2 sm:grid-cols-2">
        {MUDANCAS_2027.map((m) => (
          <div key={m.titulo} className="rounded-xl border border-brand-border bg-brand-surface p-3">
            <div className="text-xs font-bold text-brand-secondary">{m.titulo}</div>
            <p className="mt-1 text-[11.5px] leading-snug text-brand-text">{m.texto}</p>
          </div>
        ))}
      </div>
    </section>

    <section aria-labelledby="rt-pendente">
      <Titulo id="rt-pendente" icon={<AlertTriangle className="h-4 w-4" aria-hidden />}>
        Ainda em definição
      </Titulo>
      <div className="mt-3 space-y-2">
        {PENDENCIAS.map((p) => (
          <div key={p.titulo} className="rounded-xl border border-status-warning/40 bg-status-warning-bg/40 p-3">
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold text-brand-secondary">{p.titulo}</span>
              <span className={`rounded-full px-1.5 py-px text-[10px] font-semibold ${SITUACAO.pendente.cls}`}>{SITUACAO.pendente.rotulo}</span>
            </div>
            <p className="mt-1 text-[11.5px] leading-snug text-brand-text">{p.texto}</p>
            <Fontes fontes={p.base} />
          </div>
        ))}
      </div>
    </section>

    <section aria-labelledby="rt-fiscow" className="rounded-xl border border-brand-border bg-brand-surface p-4">
      <h3 id="rt-fiscow" className="text-sm font-bold text-brand-secondary">E no Fiscow?</h3>
      <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs leading-snug text-brand-text">
        {NO_FISCOW.map((t) => (
          <li key={t}>{t}</li>
        ))}
      </ul>
    </section>
  </div>
);
