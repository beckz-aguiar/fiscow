/**
 * Conciliação XML × SPED (Spec 0019, H3): as notas fiscais (o documento) cruzadas com a
 * escrituração (C100/C170), pela chave da NF-e. Resumo por situação (ícone + rótulo, nunca só
 * cor), lista com filtro, comparação campo a campo e item a item, e o que cada situação costuma
 * significar.
 */
import React, { useEffect, useMemo, useState } from 'react';
import { AlertTriangle, ArrowDown, ArrowUp, CheckCircle2, ChevronDown, ChevronRight, Download, FileText, XCircle } from 'lucide-react';
import { Term } from '../../components/Glossary/Term';
import { fiscowApi } from '../../services/api';
import type { Conciliacao, ItemConciliado, NotaConciliada } from '../../types/fiscow';
import { brl } from './format';

type Situacao = NotaConciliada['situacao'];

export const SITUACOES: Record<Situacao, { rotulo: string; icone: React.ReactNode; classe: string; explica: string }> = {
  valores_diferentes: {
    rotulo: 'Valores diferentes',
    icone: <AlertTriangle className="h-3.5 w-3.5" aria-hidden />,
    classe: 'text-status-warning',
    explica:
      'A nota foi escriturada, mas algum valor não bate com o XML. Pode ser erro de escrituração. Na entrada, o ICMS escriturado é o crédito: ele pode ser menor que o destacado quando a lei não dá crédito (ex.: material de uso e consumo).',
  },
  situacao_diferente: {
    rotulo: 'Situação diferente',
    icone: <XCircle className="h-3.5 w-3.5" aria-hidden />,
    classe: 'text-status-excluded',
    explica:
      'Cancelada num lado e válida no outro. Uma nota cancelada escriturada como válida gera imposto ou crédito indevido; o contrário esconde uma operação.',
  },
  so_no_xml: {
    rotulo: 'Só no XML (não escriturada)',
    icone: <ArrowUp className="h-3.5 w-3.5" aria-hidden />,
    classe: 'text-status-excluded',
    explica:
      'A nota é da empresa e do período, mas não está no SPED. Na saída, é receita e imposto que não foram declarados. Na entrada, pode ser um crédito perdido (na EFD-Contribuições, entradas sem direito a crédito podem não aparecer).',
  },
  so_no_sped: {
    rotulo: 'Só no SPED',
    icone: <ArrowDown className="h-3.5 w-3.5" aria-hidden />,
    classe: 'text-brand-muted',
    explica: 'Escriturada, mas o XML não veio no lote. Normalmente só falta enviar o arquivo da nota.',
  },
  confere: {
    rotulo: 'Confere',
    icone: <CheckCircle2 className="h-3.5 w-3.5" aria-hidden />,
    classe: 'text-status-approved',
    explica: 'Nas duas fontes, com a mesma situação e os mesmos valores (tolerância de R$ 0,01).',
  },
};

const ORDEM: Situacao[] = ['valores_diferentes', 'situacao_diferente', 'so_no_xml', 'so_no_sped', 'confere'];

const ESCRITURACAO: Record<string, string> = {
  efd_icms_ipi: 'EFD ICMS/IPI',
  efd_contribuicoes: 'EFD-Contribuições',
};

function data(iso: string | null | undefined): string {
  if (!iso || iso.length < 10) return iso || '—';
  return `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
}

function dinheiro(v: string | number | null | undefined): string {
  return v === null || v === undefined ? '—' : brl(v);
}

export function situacaoLabel(s: Situacao): string {
  return SITUACOES[s].rotulo;
}

const Selo: React.FC<{ s: Situacao }> = ({ s }) => (
  <span className={`inline-flex items-center gap-1 whitespace-nowrap font-semibold ${SITUACOES[s].classe}`}>
    {SITUACOES[s].icone} {SITUACOES[s].rotulo}
  </span>
);

const Comparacao: React.FC<{ linhas: NotaConciliada['comparacao']; titulo: string }> = ({ linhas, titulo }) => (
  <table className="w-full border-collapse text-left">
    <caption className="sr-only">{titulo}</caption>
    <thead>
      <tr className="text-[10.5px] uppercase tracking-wide text-brand-muted">
        <th scope="col" className="px-2 py-1">Campo</th>
        <th scope="col" className="px-2 py-1 text-right">No XML</th>
        <th scope="col" className="px-2 py-1 text-right">No SPED</th>
        <th scope="col" className="px-2 py-1 text-right">Diferença</th>
      </tr>
    </thead>
    <tbody>
      {linhas.map((c) => {
        const dif = Number(c.xml ?? 0) - Number(c.sped ?? 0);
        return (
          <tr key={c.campo} className={c.igual ? '' : 'bg-status-warning-bg font-semibold text-status-warning'}>
            <td className="px-2 py-1">
              {!c.igual && <span className="sr-only">Diferente: </span>}
              {c.campo}
            </td>
            <td className="px-2 py-1 text-right tabular-nums">{dinheiro(c.xml)}</td>
            <td className="px-2 py-1 text-right tabular-nums">{dinheiro(c.sped)}</td>
            <td className="px-2 py-1 text-right tabular-nums">{c.igual ? '—' : brl(dif)}</td>
          </tr>
        );
      })}
    </tbody>
  </table>
);

const Detalhe: React.FC<{ runId: string; nota: NotaConciliada }> = ({ runId, nota }) => {
  const [itens, setItens] = useState<ItemConciliado[] | null>(null);
  useEffect(() => {
    let cancelado = false;
    if (nota.situacao === 'confere' || nota.situacao === 'valores_diferentes') {
      fiscowApi
        .getConciliacaoItens(runId, nota.chave_nfe, nota.tipo)
        .then((i) => !cancelado && setItens(i))
        .catch(() => !cancelado && setItens([]));
    } else setItens([]);
    return () => {
      cancelado = true;
    };
  }, [runId, nota]);

  return (
    <div className="space-y-3 border-t border-brand-border bg-brand-background/60 px-3 py-3">
      <p className="text-brand-text">
        <Selo s={nota.situacao} /> — {SITUACOES[nota.situacao].explica}
      </p>
      {nota.situacao === 'situacao_diferente' && (
        <p>
          No XML: <b>{nota.situacao_xml?.toLowerCase()}</b> · no SPED: <b>{nota.situacao_sped?.toLowerCase()}</b>
          {nota.arquivo_sped && <span className="text-brand-muted"> (arquivo {nota.arquivo_sped})</span>}
        </p>
      )}
      {nota.comparacao.length > 0 && (
        <div className="overflow-x-auto rounded-lg border border-brand-border bg-brand-surface">
          <Comparacao linhas={nota.comparacao} titulo="Valores da nota no XML e no SPED (C100)" />
        </div>
      )}
      {itens && itens.length > 0 && (
        <section aria-label="Itens da nota (C170)" className="space-y-1.5">
          <h4 className="font-bold text-brand-secondary">Item a item (registro C170)</h4>
          {itens.map((i) => (
            <details key={i.n_item} open={i.situacao !== 'confere'} className="rounded-lg border border-brand-border bg-brand-surface">
              <summary className="flex cursor-pointer items-center gap-2 px-2.5 py-1.5">
                <span className="font-mono text-brand-muted">#{i.n_item}</span>
                <span className="flex-1 truncate">{i.descricao}</span>
                <Selo s={i.situacao} />
                {i.campos_diferentes.length > 0 && <span className="text-brand-muted">({i.campos_diferentes.join(', ')})</span>}
              </summary>
              {i.comparacao.length > 0 && <Comparacao linhas={i.comparacao} titulo={`Item ${i.n_item} no XML e no SPED`} />}
            </details>
          ))}
        </section>
      )}
      {itens && itens.length === 0 && (nota.situacao === 'confere' || nota.situacao === 'valores_diferentes') && (
        <p className="text-[11px] text-brand-muted">
          O SPED não detalha os itens desta nota (nas notas emitidas pela própria empresa, a EFD ICMS/IPI costuma trazer só
          o resumo por CFOP, no registro C190).
        </p>
      )}
      <p className="font-mono text-[10.5px] text-brand-muted">Chave: {nota.chave_nfe}</p>
    </div>
  );
};

function csv(notas: NotaConciliada[]): string {
  const cab = ['escrituracao', 'situacao', 'numero_nf', 'data_emissao', 'operacao', 'participante', 'chave_nfe', 'total_xml', 'total_sped', 'campos_diferentes', 'itens_diferentes'];
  const esc = (v: unknown) => `"${String(v ?? '').replace(/"/g, '""')}"`;
  const linhas = notas.map((n) =>
    [
      ESCRITURACAO[n.tipo] ?? n.tipo,
      situacaoLabel(n.situacao),
      n.numero_nf,
      n.data_emissao,
      n.operacao,
      n.participante,
      n.chave_nfe,
      n.v_nf_xml ?? '',
      n.v_doc_sped ?? '',
      n.campos_diferentes.join(', '),
      n.itens_diferentes,
    ]
      .map(esc)
      .join(';'),
  );
  return '﻿' + [cab.join(';'), ...linhas].join('\r\n');
}

export const ConciliacaoView: React.FC<{ runId: string; dados: Conciliacao }> = ({ runId, dados }) => {
  const tipos = Object.keys(dados.periodos);
  const [tipo, setTipo] = useState(tipos[0] ?? 'efd_icms_ipi');
  const [filtro, setFiltro] = useState<Situacao | ''>('');
  const [aberta, setAberta] = useState<string | null>(null);
  const contagens = dados.contagens[tipo] ?? {};
  const problemas = ORDEM.filter((s) => s !== 'confere' && s !== 'so_no_sped').reduce((n, s) => n + (contagens[s] ?? 0), 0);

  const notas = useMemo(
    () =>
      dados.notas
        .filter((n) => n.tipo === tipo && (!filtro || n.situacao === filtro))
        .sort((a, b) => ORDEM.indexOf(a.situacao) - ORDEM.indexOf(b.situacao) || a.data_emissao.localeCompare(b.data_emissao) || (a.numero_nf ?? 0) - (b.numero_nf ?? 0)),
    [dados.notas, tipo, filtro],
  );

  const exportar = async () => {
    const conteudo = csv(notas);
    const desktop = window.pywebview?.api;
    if (desktop) {
      await desktop.save_text_file(`conciliacao_${tipo}.csv`, conteudo, 'csv');
      return;
    }
    const url = URL.createObjectURL(new Blob([conteudo], { type: 'text/csv;charset=utf-8' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = `conciliacao_${tipo}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const periodo = dados.periodos[tipo];
  const arquivos = dados.arquivos.filter((a) => a.tipo === tipo);

  return (
    <div className="space-y-3 p-4">
      <header className="space-y-1">
        <h2 className="text-sm font-bold text-brand-secondary">
          <Term id="conciliacao_xml_sped">Conciliação</Term> das notas (XML) com a escrituração (SPED)
        </h2>
        <p className="max-w-4xl text-brand-muted">
          Cada nota da empresa no período dos arquivos SPED, procurada pela chave no registro C100. {problemas > 0 ? (
            <b className="text-status-warning">{problemas} nota(s) pedem atenção.</b>
          ) : (
            <b className="text-status-approved">Nenhuma diferença entre as notas e a escrituração.</b>
          )}
        </p>
        <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-brand-muted">
          {tipos.length > 1 && (
            <span role="radiogroup" aria-label="Escrituração" className="inline-flex rounded-lg border border-brand-border p-0.5">
              {tipos.map((t) => (
                <button key={t} type="button" role="radio" aria-checked={tipo === t} onClick={() => setTipo(t)} className={`rounded-md px-2 py-0.5 font-semibold ${tipo === t ? 'bg-brand-primary text-brand-on-primary' : 'text-brand-muted'}`}>
                  {ESCRITURACAO[t] ?? t}
                </button>
              ))}
            </span>
          )}
          <span className="inline-flex items-center gap-1">
            <FileText className="h-3 w-3" aria-hidden /> {ESCRITURACAO[tipo] ?? tipo}: {arquivos.map((a) => a.arquivo).join(', ')}
            {periodo && ` · de ${data(periodo.inicio)} a ${data(periodo.fim)}`}
          </span>
          {(dados.fora_do_periodo[tipo] ?? 0) > 0 && <span>{dados.fora_do_periodo[tipo]} nota(s) do lote estão fora desse período e não foram conciliadas.</span>}
          {(dados.documentos_sem_chave[tipo] ?? 0) > 0 && <span>{dados.documentos_sem_chave[tipo]} documento(s) do SPED sem chave de NF-e (ex.: modelo 01) ficaram de fora.</span>}
        </p>
      </header>

      <div role="group" aria-label="Notas por situação" className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-5">
        {ORDEM.map((s) => (
          <button
            key={s}
            type="button"
            aria-pressed={filtro === s}
            onClick={() => setFiltro(filtro === s ? '' : s)}
            className={`rounded-xl border bg-brand-surface p-2.5 text-left transition ${filtro === s ? 'border-brand-primary ring-1 ring-brand-primary' : 'border-brand-border hover:border-brand-primary/60'}`}
          >
            <Selo s={s} />
            <span className="mt-0.5 block text-lg font-bold text-brand-text">{contagens[s] ?? 0}</span>
          </button>
        ))}
      </div>

      <div className="flex items-center gap-2">
        <span className="text-brand-muted">
          {filtro ? `${notas.length} nota(s) com "${situacaoLabel(filtro)}"` : `${notas.length} nota(s)`} · clique numa nota para ver o que difere
        </span>
        {filtro && (
          <button type="button" onClick={() => setFiltro('')} className="font-semibold text-brand-primary hover:underline">
            Mostrar todas
          </button>
        )}
        <button type="button" onClick={() => void exportar()} className="ml-auto inline-flex items-center gap-1 rounded-lg border border-brand-border px-2.5 py-1 font-semibold text-brand-secondary hover:border-brand-primary">
          <Download className="h-3.5 w-3.5" aria-hidden /> Exportar CSV
        </button>
      </div>

      <ul aria-label="Notas conciliadas" className="overflow-hidden rounded-xl border border-brand-border bg-brand-surface">
        {notas.map((n) => {
          const id = `${n.tipo}-${n.chave_nfe}`;
          const abrir = aberta === id;
          return (
            <li key={id} className="border-b border-brand-border last:border-b-0">
              <button
                type="button"
                aria-expanded={abrir}
                onClick={() => setAberta(abrir ? null : id)}
                className="grid w-full grid-cols-[16px_minmax(170px,1.3fr)_70px_90px_110px_minmax(140px,2fr)_110px_110px] items-center gap-2 px-3 py-2 text-left hover:bg-brand-background"
              >
                {abrir ? <ChevronDown className="h-3.5 w-3.5 text-brand-muted" aria-hidden /> : <ChevronRight className="h-3.5 w-3.5 text-brand-muted" aria-hidden />}
                <Selo s={n.situacao} />
                <span className="font-semibold">NF {n.numero_nf ?? '—'}</span>
                <span className="text-brand-muted">{data(n.data_emissao)}</span>
                <span className="text-brand-muted">{n.operacao}</span>
                <span className="truncate" title={n.participante}>
                  {n.participante || '—'}
                  {n.campos_diferentes.length > 0 && <span className="text-status-warning"> · {n.campos_diferentes.join(', ')}</span>}
                </span>
                <span className="text-right tabular-nums" title="Total no XML">{dinheiro(n.v_nf_xml)}</span>
                <span className="text-right tabular-nums text-brand-muted" title="Total no SPED">{dinheiro(n.v_doc_sped)}</span>
              </button>
              {abrir && <Detalhe runId={runId} nota={n} />}
            </li>
          );
        })}
        {notas.length === 0 && <li className="p-4 text-center text-brand-muted">Nenhuma nota nesta situação.</li>}
      </ul>
      <p className="text-[11px] text-brand-muted">
        Totais: à esquerda o valor no XML, à direita no SPED. Campo que a nota não informa confere com R$ 0,00 escriturado.
        A conciliação é determinística e fica guardada nesta análise, com a impressão digital (SHA-256) de cada arquivo SPED.
      </p>
    </div>
  );
};
