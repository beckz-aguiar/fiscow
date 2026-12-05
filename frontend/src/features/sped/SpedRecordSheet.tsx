/** Ficha do registro: cada campo com nome oficial, nome amigável, explicação e valor (H3). */
import React from 'react';
import { AlertTriangle, ChevronRight, Info, Lock } from 'lucide-react';
import { Term } from '../../components/Glossary/Term';
import { glossaryForColumn } from '../../content/glossary';
import type { SpedRecordDetail } from '../../types/fiscow';

interface SpedRecordSheetProps {
  record: SpedRecordDetail | null;
  loading: boolean;
  onNavigate: (linha: number) => void;
}

export const SpedRecordSheet: React.FC<SpedRecordSheetProps> = ({
  record,
  loading,
  onNavigate,
}) => {
  if (loading && !record) {
    return <div className="p-6 text-xs text-brand-muted">Carregando ficha...</div>;
  }
  if (!record) {
    return (
      <div className="flex h-full flex-col items-center justify-center gap-2 p-6 text-center text-xs text-brand-muted">
        <Info className="h-6 w-6 text-brand-primary" aria-hidden />
        <p className="max-w-xs">
          Escolha um registro na árvore para ver cada campo explicado em linguagem simples.
        </p>
      </div>
    );
  }

  const preenchidos = record.campos.filter((c) => c.valor_bruto.trim() !== '');
  const vazios = record.campos.length - preenchidos.length;

  return (
    <article aria-label={`Ficha do registro ${record.reg}`} className="space-y-3 p-4 text-xs">
      <nav aria-label="Caminho até o registro" className="flex flex-wrap items-center gap-1 text-[11px]">
        {record.caminho.map((node, idx) => (
          <React.Fragment key={node.linha}>
            {idx > 0 && <ChevronRight className="h-3 w-3 text-brand-muted" aria-hidden />}
            <button
              type="button"
              onClick={() => onNavigate(node.linha)}
              aria-current={node.linha === record.linha ? 'page' : undefined}
              className={`rounded px-1 py-0.5 hover:bg-brand-background ${
                node.linha === record.linha ? 'font-bold text-brand-secondary' : 'text-brand-primary'
              }`}
            >
              {node.reg === '0000' ? 'Arquivo' : `${node.rotulo} (${node.reg})`}
            </button>
          </React.Fragment>
        ))}
      </nav>

      <header>
        <div className="flex items-baseline gap-2">
          <code className="rounded border border-brand-border bg-brand-background px-1.5 font-mono text-xs font-bold text-brand-secondary">
            {record.reg}
          </code>
          <h3 className="text-sm font-bold text-brand-secondary">{record.nome}</h3>
        </div>
        {record.descricao && <p className="mt-1 leading-snug text-brand-text">{record.descricao}</p>}
        <p className="mt-1 text-[11px] text-brand-muted">
          Linha {record.linha.toLocaleString('pt-BR')} do arquivo · bloco {record.bloco} · nível{' '}
          <Term id="nivel">{record.nivel}</Term>
        </p>
      </header>

      {record.alertas.length > 0 && (
        <ul className="space-y-1.5" aria-label="Alertas deste registro">
          {record.alertas.map((a) => (
            <li
              key={a.codigo}
              className="rounded-lg border border-status-excluded/30 bg-status-excluded-bg px-3 py-2"
            >
              <div className="flex items-center gap-1.5 font-bold text-status-excluded">
                <AlertTriangle className="h-3.5 w-3.5" aria-hidden />
                {a.titulo}
              </div>
              <p className="mt-0.5 text-[11px] text-brand-text">{a.explicacao}</p>
            </li>
          ))}
        </ul>
      )}

      {!record.mapeado && (
        <p className="rounded-lg border border-status-warning/30 bg-status-warning-bg px-3 py-2 text-[11px] text-brand-text">
          Este registro ainda não está descrito no leiaute do Fiscow. Os campos aparecem numerados.
        </p>
      )}

      <table className="w-full border-collapse text-[11.5px]">
        <caption className="sr-only">Campos do registro {record.reg}</caption>
        <thead>
          <tr className="border-b border-brand-border text-left text-[10px] uppercase tracking-wider text-brand-muted">
            <th scope="col" className="py-1.5 pr-2 font-semibold">Campo</th>
            <th scope="col" className="py-1.5 font-semibold">Valor</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-brand-border/60">
          {preenchidos.map((campo) => {
            const hasGlossary = Boolean(glossaryForColumn(campo.nome));
            return (
              <tr key={campo.posicao} className="align-top">
                <th scope="row" className="py-1.5 pr-3 text-left font-normal">
                  <span className="block font-semibold text-brand-secondary">
                    {hasGlossary ? <Term column={campo.nome}>{campo.titulo}</Term> : campo.titulo}
                  </span>
                  <code className="font-mono text-[10px] text-brand-muted">
                    {campo.posicao}. {campo.nome}
                  </code>
                  {campo.explicacao && (
                    <span className="mt-0.5 block text-[10.5px] leading-snug text-brand-muted">
                      {campo.explicacao}
                    </span>
                  )}
                </th>
                <td className="py-1.5 text-brand-text">
                  <span className="inline-flex items-center gap-1 font-medium">
                    {campo.pessoal && <Lock className="h-3 w-3 text-brand-muted" aria-label="Dado pessoal" />}
                    {campo.valor_formatado || '—'}
                  </span>
                  {campo.significado && campo.valor_bruto !== campo.valor_formatado && (
                    <span className="block font-mono text-[10px] text-brand-muted">
                      código {campo.valor_bruto}
                    </span>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {vazios > 0 && (
        <p className="text-[11px] text-brand-muted">
          {vazios} {vazios === 1 ? 'campo vazio oculto' : 'campos vazios ocultos'}.
        </p>
      )}

      <details>
        <summary className="mb-1 cursor-pointer text-[10px] font-bold uppercase tracking-wider text-brand-muted">
          Linha original do arquivo
        </summary>
        <p className="mb-1 text-[10.5px] text-brand-muted">
          Assim o registro está escrito no SPED: os campos separados por barras (|), na ordem da tabela acima.
        </p>
        <pre className="overflow-x-auto whitespace-pre rounded-lg border border-brand-border bg-brand-background p-2 font-mono text-[10.5px] text-brand-text">
          {record.linha_bruta}
        </pre>
      </details>
    </article>
  );
};
