/** "De onde veio?": o caminho de uma linha pelas caixas do fluxo (Spec 0003, H4). */
import React, { useEffect, useState } from 'react';
import { ArrowDown, CheckCircle2, CircleSlash, FileText, Layers, X, XCircle } from 'lucide-react';
import { SITUACAO_TEXT } from '../../content/labels';
import { fiscowApi } from '../../services/api';
import type { LineageResponse, LineageStatus } from '../../types/fiscow';

interface LineagePanelProps {
  runId: string;
  rowKey: Record<string, string | number>;
  onClose: () => void;
}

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

export const LineagePanel: React.FC<LineagePanelProps> = ({ runId, rowKey, onClose }) => {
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

  return (
    <aside
      aria-label="De onde veio esta linha"
      className="flex h-full w-[320px] shrink-0 flex-col border-l border-brand-border bg-brand-surface"
    >
      <div className="flex items-center justify-between border-b border-brand-border px-3 py-2">
        <h3 className="text-xs font-bold text-brand-secondary">De onde veio?</h3>
        <button type="button" onClick={onClose} aria-label="Fechar" className="rounded p-1 text-brand-muted hover:bg-brand-background">
          <X className="h-3.5 w-3.5" />
        </button>
      </div>
      <div className="flex-1 overflow-y-auto p-3 text-xs">
        {error && <p role="alert" className="text-status-excluded">{error}</p>}
        {!data && !error && <p className="text-brand-muted">Reconstruindo o caminho...</p>}
        {data && (
          <ol className="space-y-1">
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
                          <strong>Resultado:</strong>{' '}
                          {SITUACAO_TEXT[d.situacao_fiscal] ?? d.situacao_fiscal}
                        </div>
                        {d.diferenca_icms !== undefined && (
                          <div>
                            ICMS na nota {brl(d.v_icms)} × esperado {brl(d.icms_esperado)} ={' '}
                            <strong>{brl(d.diferenca_icms)}</strong>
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
        )}
      </div>
    </aside>
  );
};
