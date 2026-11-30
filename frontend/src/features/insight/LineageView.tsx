/** "De onde veio?": o caminho de uma linha pelas caixas do fluxo (Spec 0003, H4). */
import React, { useEffect, useState } from 'react';
import { ArrowDown, CheckCircle2, CircleSlash, FileText, Layers, XCircle } from 'lucide-react';
import { SITUACAO_TEXT } from '../../content/labels';
import { fiscowApi } from '../../services/api';
import type { LineageResponse, LineageStatus } from '../../types/fiscow';

const STATUS_UI: Record<LineageStatus, { texto: string; icon: React.ReactNode; cls: string }> = {
  seguiu: {
    texto: 'Seguiu adiante',
    icon: <CheckCircle2 className="h-4 w-4" aria-hidden />,
    cls: 'text-status-approved border-status-approved/40 bg-status-approved-bg',
  },
  separado: {
    texto: 'Separado aqui',
    icon: <XCircle className="h-4 w-4" aria-hidden />,
    cls: 'text-status-excluded border-status-excluded/40 bg-status-excluded-bg',
  },
  resumido: {
    texto: 'Entrou nos totais (resumido)',
    icon: <Layers className="h-4 w-4" aria-hidden />,
    cls: 'text-brand-secondary border-brand-border bg-brand-background',
  },
  nao_chegou: {
    texto: 'Não chegou a esta etapa',
    icon: <CircleSlash className="h-4 w-4" aria-hidden />,
    cls: 'text-brand-muted border-brand-border bg-brand-surface opacity-70',
  },
  sem_dados: {
    texto: 'Sem registro desta linha',
    icon: <CircleSlash className="h-4 w-4" aria-hidden />,
    cls: 'text-brand-muted border-brand-border bg-brand-surface',
  },
};

const brl = (v: unknown) =>
  Number(v ?? 0).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });

export const LineageView: React.FC<{ runId: string; rowKey: Record<string, string | number> }> = ({
  runId,
  rowKey,
}) => {
  const [data, setData] = useState<LineageResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const keyString = JSON.stringify(rowKey);

  useEffect(() => {
    let cancelled = false;
    setData(null);
    setError(null);
    fiscowApi
      .getLineage(runId, JSON.parse(keyString) as Record<string, string | number>)
      .then((res) => {
        if (!cancelled) setData(res);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Erro ao buscar o caminho.');
      });
    return () => {
      cancelled = true;
    };
  }, [runId, keyString]);

  if (error) return <p role="alert" className="text-status-excluded">{error}</p>;
  if (!data) return <p className="text-brand-muted">Reconstruindo o caminho...</p>;

  return (
    <ol className="space-y-1" aria-label="Caminho da linha pelas ferramentas">
      <li className="flex items-center gap-2 rounded-lg border border-brand-border bg-brand-background px-2.5 py-2">
        <FileText className="h-4 w-4 text-brand-primary" aria-hidden />
        <div className="min-w-0">
          <div className="font-semibold text-brand-secondary">Arquivo de origem</div>
          <div className="truncate text-[11px] text-brand-muted">
            {String(data.origem.arquivo ?? '—')}
            {data.chave.n_item !== undefined && ` · item ${String(data.chave.n_item)}`}
            {data.chave.linha !== undefined && ` · linha ${String(data.chave.linha)}`}
          </div>
        </div>
      </li>
      {data.passos.map((passo) => {
        const ui = STATUS_UI[passo.status];
        const d = passo.detalhes;
        return (
          <React.Fragment key={passo.node_id}>
            <li aria-hidden className="flex justify-center text-brand-muted">
              <ArrowDown className="h-3.5 w-3.5" />
            </li>
            <li className={`rounded-lg border px-2.5 py-2 ${ui.cls}`}>
              <div className="flex items-center gap-1.5 font-semibold">
                {ui.icon}
                <span className="text-brand-secondary">{passo.label}</span>
              </div>
              <div className="mt-0.5 text-[11px]">{ui.texto}</div>
              {passo.motivo && (
                <div className="mt-1 text-[11px] text-brand-text">
                  <strong>Motivo:</strong> {passo.motivo}
                </div>
              )}
              {typeof d.situacao_fiscal === 'string' && (
                <div className="mt-1 space-y-0.5 text-[11px] text-brand-text">
                  <div>
                    <strong>Resultado:</strong> {SITUACAO_TEXT[d.situacao_fiscal] ?? d.situacao_fiscal}
                  </div>
                  {d.diferenca !== undefined && (
                    <div>
                      {String(d.tributo ?? 'Imposto')} na nota {brl(d.valor_destacado)} × esperado{' '}
                      {brl(d.valor_esperado)} = <strong>{brl(d.diferenca)}</strong>
                    </div>
                  )}
                  {typeof d.dispositivo_legal === 'string' && (
                    <div className="text-brand-muted">Base legal: {d.dispositivo_legal}</div>
                  )}
                </div>
              )}
            </li>
          </React.Fragment>
        );
      })}
    </ol>
  );
};
