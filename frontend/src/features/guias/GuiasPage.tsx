/**
 * Aba "Guias SPED" (Spec 0004): ensina, de forma visual e minimalista, como os SPEDs se organizam,
 * o que cada registro e campo significa, quais regras de validação existem e quais alíquotas são
 * conferidas. As regras e alíquotas são editáveis e são as mesmas que rodam no Estúdio.
 */
import React, { useEffect, useState } from 'react';
import { BookOpen, FileSearch, Percent, ShieldCheck } from 'lucide-react';
import { fiscowApi } from '../../services/api';
import type { GuiaResumo, SpedKind } from '../../types/fiscow';
import { AliquotasView } from './AliquotasView';
import { RegistrosView } from './RegistrosView';
import { RegrasView } from './RegrasView';

type Section = 'visao' | 'registros' | 'regras' | 'aliquotas';

const SECTIONS: { id: Section; label: string; hint: string; icon: React.ReactNode }[] = [
  { id: 'visao', label: 'Visão geral', hint: 'O que é cada SPED e como se organiza', icon: <BookOpen className="h-4 w-4" aria-hidden /> },
  { id: 'registros', label: 'Registros e campos', hint: 'Cada linha do arquivo explicada', icon: <FileSearch className="h-4 w-4" aria-hidden /> },
  { id: 'regras', label: 'Regras de validação', hint: 'O que o Fiscow confere na estrutura', icon: <ShieldCheck className="h-4 w-4" aria-hidden /> },
  { id: 'aliquotas', label: 'Alíquotas e conferências', hint: 'Taxas usadas em "Conferir impostos"', icon: <Percent className="h-4 w-4" aria-hidden /> },
];

const SPED_TEXT: Record<SpedKind, { quem: string; para: string; quando: string }> = {
  efd_icms_ipi: {
    quem: 'Contribuintes do ICMS e do IPI (indústria, comércio, transporte...).',
    para: 'Informar ao Fisco estadual e à Receita as notas de compra e venda, a apuração do ICMS e do IPI e o estoque.',
    quando: 'Todo mês, até o prazo de cada estado.',
  },
  efd_contribuicoes: {
    quem: 'Pessoas jurídicas que apuram PIS/PASEP e COFINS (Lucro Real e Presumido).',
    para: 'Informar à Receita Federal as receitas, os créditos e o cálculo do PIS e da COFINS.',
    quando: 'Todo mês, até o 10º dia útil do segundo mês seguinte.',
  },
};

export const GuiasPage: React.FC = () => {
  const [section, setSection] = useState<Section>('visao');
  const [sped, setSped] = useState<SpedKind>('efd_icms_ipi');
  const [resumos, setResumos] = useState<GuiaResumo[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [focusRegistro, setFocusRegistro] = useState<string | null>(null);

  const reload = () => {
    fiscowApi
      .getGuias()
      .then(setResumos)
      .catch((err: unknown) => setError(err instanceof Error ? err.message : 'Erro ao carregar os Guias.'));
  };
  useEffect(reload, []);

  const atual = resumos.find((r) => r.sped === sped);

  return (
    <div className="flex h-full min-h-0">
      <nav aria-label="Seções dos Guias SPED" className="flex w-60 shrink-0 flex-col gap-1 border-r border-brand-border bg-brand-surface p-3">
        <label className="mb-2 block text-[11px] font-semibold text-brand-muted">
          SPED
          <select
            value={sped}
            onChange={(e) => {
              setSped(e.target.value as SpedKind);
              setFocusRegistro(null);
            }}
            className="mt-1 w-full rounded-md border border-brand-border bg-brand-background px-2 py-1.5 text-xs font-semibold text-brand-secondary focus:border-brand-primary focus:outline-none"
          >
            {(resumos.length ? resumos : [{ sped: 'efd_icms_ipi', nome: 'EFD ICMS/IPI' }]).map((r) => (
              <option key={r.sped} value={r.sped}>
                {r.nome}
              </option>
            ))}
          </select>
        </label>
        {SECTIONS.map((s) => (
          <button
            key={s.id}
            type="button"
            onClick={() => setSection(s.id)}
            aria-current={section === s.id ? 'page' : undefined}
            className={`flex items-start gap-2 rounded-lg px-2.5 py-2 text-left transition ${
              section === s.id ? 'bg-brand-primary/10 text-brand-primary' : 'text-brand-text hover:bg-brand-background'
            }`}
          >
            <span className="mt-0.5">{s.icon}</span>
            <span>
              <span className="block text-xs font-bold">{s.label}</span>
              <span className="block text-[10.5px] text-brand-muted">{s.hint}</span>
            </span>
          </button>
        ))}
        {atual && (
          <p className="mt-auto rounded-lg bg-brand-background p-2.5 text-[10.5px] leading-snug text-brand-muted">
            Fonte: Guia Prático {atual.versao_guia} — {atual.fonte}. Regras e alíquotas editadas por
            você ficam guardadas à parte e podem ser restauradas.
          </p>
        )}
      </nav>

      <div className="min-w-0 flex-1 overflow-y-auto bg-brand-background">
        {error && <p role="alert" className="m-4 rounded-lg bg-status-excluded-bg p-3 text-xs text-status-excluded">{error}</p>}
        {section === 'visao' && atual && (
          <Overview
            resumo={atual}
            onOpenBlock={(bloco) => {
              setFocusRegistro(`${bloco}001`);
              setSection('registros');
            }}
          />
        )}
        {section === 'registros' && <RegistrosView sped={sped} initial={focusRegistro} onRulesChanged={reload} />}
        {section === 'regras' && <RegrasView sped={sped} onChanged={reload} />}
        {section === 'aliquotas' && <AliquotasView />}
      </div>
    </div>
  );
};

const Overview: React.FC<{ resumo: GuiaResumo; onOpenBlock: (bloco: string) => void }> = ({ resumo, onOpenBlock }) => {
  const text = SPED_TEXT[resumo.sped];
  return (
    <div className="mx-auto max-w-5xl space-y-6 p-6">
      <header>
        <h2 className="text-lg font-extrabold text-brand-secondary">{resumo.nome}</h2>
        <p className="mt-1 text-sm text-brand-text">{text.para}</p>
      </header>

      <div className="grid gap-3 sm:grid-cols-3">
        {[
          { t: 'Quem entrega', v: text.quem },
          { t: 'Quando', v: text.quando },
          { t: 'Formato', v: 'Arquivo de texto (.txt) com uma informação por linha, campos separados por "|".' },
        ].map((c) => (
          <div key={c.t} className="rounded-xl border border-brand-border bg-brand-surface p-3">
            <div className="text-[11px] font-bold uppercase tracking-wider text-brand-muted">{c.t}</div>
            <p className="mt-1 text-xs leading-snug text-brand-text">{c.v}</p>
          </div>
        ))}
      </div>

      <section aria-labelledby="como-organiza">
        <h3 id="como-organiza" className="text-sm font-bold text-brand-secondary">Como o arquivo se organiza</h3>
        <p className="mt-1 text-xs text-brand-muted">
          Como um livro: a capa (registro 0000), os capítulos (blocos), as seções (registros pai) e os
          parágrafos (registros filhos). O pai de cada linha é a linha anterior com nível menor.
        </p>
        <div className="mt-3 rounded-xl border border-brand-border bg-brand-surface p-4 font-mono text-[11.5px] leading-6 text-brand-text">
          <div><b>0000</b> <span className="font-sans text-brand-muted">Capa: empresa e período</span></div>
          <div className="pl-5">├─ <b>C001</b> <span className="font-sans text-brand-muted">Abertura de um bloco (capítulo)</span></div>
          <div className="pl-10">├─ <b>C100</b> <span className="font-sans text-brand-muted">Nota fiscal (registro pai)</span></div>
          <div className="pl-[3.75rem]">├─ <b>C170</b> <span className="font-sans text-brand-muted">Item da nota (filho)</span></div>
          <div className="pl-[3.75rem]">└─ <b>C190</b> <span className="font-sans text-brand-muted">Resumo por imposto (filho)</span></div>
          <div className="pl-5">└─ <b>C990</b> <span className="font-sans text-brand-muted">Encerramento: quantas linhas o bloco tem</span></div>
          <div><b>9999</b> <span className="font-sans text-brand-muted">Fim do arquivo: total de linhas</span></div>
        </div>
      </section>

      <section aria-labelledby="blocos-titulo">
        <h3 id="blocos-titulo" className="text-sm font-bold text-brand-secondary">Os blocos (capítulos)</h3>
        <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {resumo.blocos.map((b) => (
            <button
              key={b.bloco}
              type="button"
              onClick={() => onOpenBlock(b.bloco)}
              className="rounded-xl border border-brand-border bg-brand-surface p-3 text-left transition hover:border-brand-primary focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary/50"
            >
              <div className="flex items-center gap-2">
                <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-brand-primary/10 text-sm font-extrabold text-brand-primary">
                  {b.bloco}
                </span>
                <span className="text-xs font-bold text-brand-secondary">{b.nome}</span>
              </div>
              <p className="mt-1.5 text-[11px] leading-snug text-brand-muted">{b.descricao}</p>
            </button>
          ))}
        </div>
      </section>

      <div className="grid gap-3 sm:grid-cols-3">
        {[
          { n: resumo.total_registros, t: 'tipos de registro descritos' },
          { n: resumo.total_campos, t: 'campos explicados' },
          { n: resumo.total_regras, t: `regras de validação${resumo.regras_editadas ? ` (${resumo.regras_editadas} editadas)` : ''}` },
        ].map((k) => (
          <div key={k.t} className="rounded-xl border border-brand-border bg-brand-surface p-3 text-center">
            <div className="text-xl font-extrabold text-brand-primary">{k.n.toLocaleString('pt-BR')}</div>
            <div className="text-[11px] text-brand-muted">{k.t}</div>
          </div>
        ))}
      </div>
    </div>
  );
};
