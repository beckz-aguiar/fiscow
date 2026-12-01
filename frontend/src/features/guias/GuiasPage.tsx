/**
 * Aba "Guias SPED" (Specs 0004 e 0017): ensina como o arquivo do SPED deve ser PREENCHIDO: como as
 * escriturações se organizam, o que cada registro e campo significa e quais validações estruturais
 * existem. Quanto o imposto deveria ser (alíquotas e conferências) fica na aba "Regras tributárias".
 */
import React, { useEffect, useState } from 'react';
import { BookOpen, ChevronRight, CloudDownload, FileSearch, ShieldCheck } from 'lucide-react';
import { fiscowApi } from '../../services/api';
import type { GuiaResumo, SpedKind } from '../../types/fiscow';
import { RegistrosView } from './RegistrosView';
import { RegrasView } from './RegrasView';
import { VersoesView } from './VersoesView';

type Section = 'visao' | 'registros' | 'regras' | 'versoes';

const SECTIONS: { id: Section; label: string; hint: string; icon: React.ReactNode }[] = [
  { id: 'visao', label: 'Visão geral', hint: 'O que é cada SPED e como se organiza', icon: <BookOpen className="h-4 w-4" aria-hidden /> },
  { id: 'registros', label: 'Registros e campos', hint: 'Cada linha do arquivo explicada', icon: <FileSearch className="h-4 w-4" aria-hidden /> },
  { id: 'regras', label: 'Regras de validação', hint: 'O que o Fiscow confere na estrutura', icon: <ShieldCheck className="h-4 w-4" aria-hidden /> },
  { id: 'versoes', label: 'Versões e atualizações', hint: 'Qual versão de cada Guia está em uso', icon: <CloudDownload className="h-4 w-4" aria-hidden /> },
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
  ecd: {
    quem: 'Empresas obrigadas a manter contabilidade (Lucro Real, Presumido que distribui lucros acima do limite, imunes e isentas de maior porte).',
    para: 'Entregar a contabilidade completa em formato digital: plano de contas, lançamentos (Livro Diário), saldos e demonstrações.',
    quando: 'Uma vez por ano, até o último dia útil de junho do ano seguinte.',
  },
  ecf: {
    quem: 'Pessoas jurídicas em geral (Lucro Real, Presumido, Arbitrado, imunes e isentas); o Simples Nacional não entrega.',
    para: 'Apurar e informar o IRPJ e a CSLL do ano: e-Lalur, e-Lacs, cálculo do imposto e informações econômicas.',
    quando: 'Uma vez por ano, até o último dia útil de julho do ano seguinte.',
  },
  efd_reinf: {
    quem: 'Quem paga ou retém tributos na fonte: tomadores de serviços com cessão de mão de obra, pagadores de rendimentos, associações desportivas, produtores rurais...',
    para: 'Informar as retenções (INSS, IR, CSLL, PIS, COFINS) e outras informações fiscais, evento por evento.',
    quando: 'Todo mês, até o dia 15 do mês seguinte ao fato gerador.',
  },
  e_financeira: {
    quem: 'Bancos, corretoras, seguradoras, entidades de previdência privada e demais instituições financeiras.',
    para: 'Informar à Receita os saldos e movimentações financeiras dos clientes e os planos de previdência privada.',
    quando: 'Semestralmente (movimentação financeira) e quando há abertura, fechamento ou cadastro.',
  },
};

/** Exemplo de árvore de registros de cada escrituração (nível, código, explicação). */
const EXEMPLO_ARVORE: Partial<Record<SpedKind, [number, string, string][]>> = {
  efd_icms_ipi: [
    [0, '0000', 'Capa: empresa e período'],
    [1, 'C001', 'Abertura de um bloco (capítulo)'],
    [2, 'C100', 'Nota fiscal (registro pai)'],
    [3, 'C170', 'Item da nota (filho)'],
    [3, 'C190', 'Resumo por imposto (filho)'],
    [1, 'C990', 'Encerramento: quantas linhas o bloco tem'],
    [0, '9999', 'Fim do arquivo: total de linhas'],
  ],
  efd_contribuicoes: [
    [0, '0000', 'Capa: empresa e período'],
    [1, 'C001', 'Abertura do bloco de mercadorias'],
    [2, 'C100', 'Nota fiscal (registro pai)'],
    [3, 'C170', 'Item com PIS e COFINS (filho)'],
    [1, 'M001', 'Abertura da apuração'],
    [2, 'M200', 'Contribuição para o PIS do período'],
    [0, '9999', 'Fim do arquivo: total de linhas'],
  ],
  ecd: [
    [0, '0000', 'Capa: empresa e período'],
    [1, 'I001', 'Abertura do bloco de lançamentos contábeis'],
    [2, 'I050', 'Conta do plano de contas (registro pai)'],
    [3, 'I051', 'Conta referencial da Receita (filho)'],
    [2, 'I200', 'Lançamento contábil (registro pai)'],
    [3, 'I250', 'Partida: débito ou crédito em uma conta (filho)'],
    [1, 'I990', 'Encerramento: quantas linhas o bloco tem'],
    [0, '9999', 'Fim do arquivo: total de linhas'],
  ],
  ecf: [
    [0, '0000', 'Capa: empresa e período'],
    [1, 'M001', 'Abertura do e-Lalur e do e-Lacs'],
    [2, 'M300', 'Ajuste do lucro real: adição ou exclusão (registro pai)'],
    [3, 'M305', 'Conta da Parte B ligada ao ajuste (filho)'],
    [3, 'M310', 'Conta contábil ligada ao ajuste (filho)'],
    [1, 'M990', 'Encerramento: quantas linhas o bloco tem'],
    [0, '9999', 'Fim do arquivo: total de linhas'],
  ],
};

export interface GuiaFocus {
  sped: SpedKind;
  registro?: string;
  campo?: string;
}

export const GuiasPage: React.FC<{ focus?: GuiaFocus | null }> = ({ focus }) => {
  const [section, setSection] = useState<Section>(focus?.registro ? 'registros' : 'visao');
  const [sped, setSped] = useState<SpedKind>(focus?.sped ?? 'efd_icms_ipi');
  const [resumos, setResumos] = useState<GuiaResumo[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [focusRegistro, setFocusRegistro] = useState<string | null>(focus?.registro ?? null);
  const [focusCampo, setFocusCampo] = useState<string | null>(focus?.campo ?? null);

  // Endereço guias/{sped}/{registro}/{campo} (Spec 0017): abre o campo exato
  useEffect(() => {
    if (!focus) return;
    setSped(focus.sped);
    if (focus.registro) {
      setFocusRegistro(focus.registro);
      setFocusCampo(focus.campo ?? null);
      setSection('registros');
    }
  }, [focus]);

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
              setFocusCampo(null);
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
          <button
            type="button"
            onClick={() => setSection('versoes')}
            aria-label={`Fonte oficial: ${atual.documento}, versão ${atual.versao_guia}. Ver versões e atualizações`}
            className="group mt-auto w-full rounded-xl border border-brand-border/70 bg-brand-background/60 px-3 py-2.5 text-left transition hover:border-brand-primary/40 hover:bg-brand-background focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary/40"
          >
            <span className="flex items-center justify-between gap-2">
              <span className="text-[9.5px] font-semibold uppercase tracking-wider text-brand-muted">Fonte oficial</span>
              <span
                className={`rounded-full px-1.5 py-px text-[9.5px] font-medium ${
                  atual.origem === 'atualizado' ? 'bg-brand-primary/10 text-brand-primary' : 'bg-brand-surface text-brand-muted'
                }`}
              >
                {atual.origem === 'atualizado' ? 'Atualizado' : 'Original'}
              </span>
            </span>
            <span className="mt-1.5 block text-[11.5px] font-semibold leading-snug text-brand-secondary">{atual.documento}</span>
            <span className="mt-0.5 block text-[10.5px] text-brand-muted">
              Versão <span className="font-mono font-semibold text-brand-text">{atual.versao_guia}</span>
            </span>
            <span className="mt-2 flex items-center justify-between border-t border-brand-border/70 pt-1.5 text-[10.5px] font-medium text-brand-muted transition group-hover:text-brand-primary">
              Versões e atualizações
              <ChevronRight className="h-3 w-3" aria-hidden />
            </span>
          </button>
        )}
      </nav>

      <div className="min-w-0 flex-1 overflow-y-auto bg-brand-background">
        {error && <p role="alert" className="m-4 rounded-lg bg-status-excluded-bg p-3 text-xs text-status-excluded">{error}</p>}
        {section === 'visao' && atual && (
          <Overview
            resumo={atual}
            onOpenBlock={(bloco) => {
              setFocusRegistro(atual?.formato === 'eventos' ? null : `${bloco}001`);
              setSection('registros');
            }}
          />
        )}
        {section === 'registros' && (
          <RegistrosView sped={sped} initial={focusRegistro} campo={focusCampo} onRulesChanged={reload} />
        )}
        {section === 'regras' && <RegrasView sped={sped} onChanged={reload} />}
        {section === 'versoes' && <VersoesView resumos={resumos} onChanged={reload} />}
      </div>
    </div>
  );
};

const Overview: React.FC<{ resumo: GuiaResumo; onOpenBlock: (bloco: string) => void }> = ({ resumo, onOpenBlock }) => {
  const text = SPED_TEXT[resumo.sped];
  const eventos = resumo.formato === 'eventos';
  return (
    <div className="mx-auto max-w-5xl space-y-6 p-6">
      <header>
        <h2 className="text-lg font-extrabold text-brand-secondary">{resumo.nome}</h2>
        <p className="mt-1 text-sm text-brand-text">{text.para}</p>
        <p className="mt-2 inline-flex flex-wrap items-center gap-1.5 rounded-lg bg-brand-surface px-2.5 py-1 text-[11px] text-brand-muted ring-1 ring-brand-border">
          <BookOpen className="h-3.5 w-3.5 text-brand-primary" aria-hidden />
          Baseado no <b className="text-brand-secondary">{resumo.documento}</b>, versão
          <b className="font-mono text-brand-secondary">{resumo.versao_guia}</b>
          {resumo.origem === 'atualizado' ? '(atualizado pelo Portal SPED)' : ''}
        </p>
      </header>

      <div className="grid gap-3 sm:grid-cols-3">
        {[
          { t: 'Quem entrega', v: text.quem },
          { t: 'Quando', v: text.quando },
          {
            t: 'Formato',
            v: eventos
              ? 'Mensagens XML enviadas evento a evento (cada evento é um grupo de informações com seus campos).'
              : 'Arquivo de texto (.txt) com uma informação por linha, campos separados por "|".',
          },
        ].map((c) => (
          <div key={c.t} className="rounded-xl border border-brand-border bg-brand-surface p-3">
            <div className="text-[11px] font-bold uppercase tracking-wider text-brand-muted">{c.t}</div>
            <p className="mt-1 text-xs leading-snug text-brand-text">{c.v}</p>
          </div>
        ))}
      </div>

      {eventos ? (
      <section aria-labelledby="como-organiza">
        <h3 id="como-organiza" className="text-sm font-bold text-brand-secondary">Como as informações se organizam</h3>
        <p className="mt-1 text-xs text-brand-muted">
          Em vez de um arquivo com linhas, cada fato vira um <b>evento</b> enviado em XML. Dentro do
          evento, as informações ficam em <b>grupos</b> (como pastas) e cada grupo tem seus <b>campos</b>.
        </p>
        <div className="mt-3 rounded-xl border border-brand-border bg-brand-surface p-4 font-mono text-[11.5px] leading-6 text-brand-text">
          <div><b>evento</b> <span className="font-sans text-brand-muted">Um envio (ex.: uma retenção, um cadastro, um fechamento)</span></div>
          <div className="pl-5">├─ <b>ideEvento</b> <span className="font-sans text-brand-muted">Grupo: identificação do envio</span></div>
          <div className="pl-5">├─ <b>ideContri</b> <span className="font-sans text-brand-muted">Grupo: quem está informando</span></div>
          <div className="pl-5">└─ <b>info…</b> <span className="font-sans text-brand-muted">Grupos com os valores do fato</span></div>
          <div className="pl-10">└─ <b>campo</b> <span className="font-sans text-brand-muted">Uma informação (valor, data, código)</span></div>
        </div>
      </section>
      ) : (
      <section aria-labelledby="como-organiza">
        <h3 id="como-organiza" className="text-sm font-bold text-brand-secondary">Como o arquivo se organiza</h3>
        <p className="mt-1 text-xs text-brand-muted">
          Como um livro: a capa (registro 0000), os capítulos (blocos), as seções (registros pai) e os
          parágrafos (registros filhos). O pai de cada linha é a linha anterior com nível menor.
        </p>
        <div className="mt-3 rounded-xl border border-brand-border bg-brand-surface p-4 font-mono text-[11.5px] leading-6 text-brand-text">
          {(EXEMPLO_ARVORE[resumo.sped] ?? EXEMPLO_ARVORE.efd_icms_ipi ?? []).map(([nivel, codigo, texto], i, arr) => {
            const ultimo = i === arr.length - 1 || (arr[i + 1] && arr[i + 1][0] < nivel);
            const prefixo = nivel === 0 ? '' : ultimo ? '└─ ' : '├─ ';
            return (
              <div key={`${codigo}-${i}`} style={{ paddingLeft: `${nivel * 1.25}rem` }}>
                {prefixo}
                <b>{codigo}</b> <span className="font-sans text-brand-muted">{texto}</span>
              </div>
            );
          })}
        </div>
      </section>
      )}

      <section aria-labelledby="blocos-titulo">
        <h3 id="blocos-titulo" className="text-sm font-bold text-brand-secondary">
          {eventos ? 'As séries de eventos' : 'Os blocos (capítulos)'}
        </h3>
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
          { n: resumo.total_registros, t: eventos ? 'eventos descritos' : 'tipos de registro descritos' },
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
