/** Rota de tratamento de uma tabela tratada, como linha do tempo didática (Spec 0005, H2). */
import React, { useEffect, useState } from 'react';
import { ArrowDown, FileText, Route, X } from 'lucide-react';
import { fiscowApi } from '../../services/api';
import type { RotaTratamento } from '../../types/fiscow';

const int = (n: number) => n.toLocaleString('pt-BR');

interface RouteTimelineProps {
  tableName: string;
  lakeDir?: string;
  onClose: () => void;
}

export const RouteTimeline: React.FC<RouteTimelineProps> = ({ tableName, lakeDir, onClose }) => {
  const [rota, setRota] = useState<RotaTratamento | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setRota(null);
    setError(null);
    fiscowApi
      .getTableRoute(tableName, lakeDir)
      .then((r) => {
        if (!cancelled) setRota(r);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Rota indisponível.');
      });
    return () => {
      cancelled = true;
    };
  }, [tableName, lakeDir]);

  return (
    <section aria-label={`Rota de tratamento da tabela ${tableName}`} className="space-y-3 text-xs">
      <header className="flex items-start justify-between gap-2">
        <div>
          <h3 className="inline-flex items-center gap-1.5 text-sm font-bold text-brand-secondary">
            <Route className="h-4 w-4 text-brand-primary" aria-hidden />
            Rota de tratamento: <code className="font-mono">{tableName}</code>
          </h3>
          {rota && (
            <p className="mt-0.5 text-[11px] text-brand-muted">
              Fluxo "{rota.fluxo_nome}" · gerada em {rota.gerada_em.replace('T', ' ').replace('Z', ' UTC')} · Fiscow{' '}
              {rota.versao_fiscow} · {int(rota.linhas)} linhas, {rota.colunas.length} colunas
            </p>
          )}
        </div>
        <button type="button" onClick={onClose} aria-label="Fechar rota" className="rounded p-1 text-brand-muted hover:bg-brand-background">
          <X className="h-4 w-4" />
        </button>
      </header>
      {error && <p role="alert" className="text-status-excluded">{error}</p>}
      {!rota && !error && <p className="text-brand-muted">Carregando a rota...</p>}
      {rota && (
        <ol className="space-y-1">
          {rota.origens.map((o) => (
            <li key={o.referencia} className="flex items-start gap-2 rounded-lg border border-brand-border bg-brand-background p-2.5">
              <FileText className="mt-0.5 h-4 w-4 shrink-0 text-brand-primary" aria-hidden />
              <div className="min-w-0">
                <div className="font-semibold text-brand-secondary">Origem: {o.tipo}</div>
                <div className="truncate text-[11px] text-brand-text">{o.referencia}</div>
                <div className="text-[11px] text-brand-muted">{o.detalhes}</div>
                {o.sha256 && (
                  <div className="mt-0.5 font-mono text-[10px] text-brand-muted" title="Código de integridade (SHA-256): muda se qualquer byte do arquivo mudar">
                    SHA-256 {o.sha256.slice(0, 16)}…
                  </div>
                )}
              </div>
            </li>
          ))}
          {rota.passos.map((p) => (
            <React.Fragment key={p.node_id}>
              <li aria-hidden className="flex justify-center text-brand-muted">
                <ArrowDown className="h-3.5 w-3.5" />
              </li>
              <li className="rounded-lg border border-brand-border bg-brand-surface p-2.5">
                <div className="flex items-baseline justify-between gap-2">
                  <span className="font-semibold text-brand-secondary">
                    {p.ordem}. {p.titulo}
                  </span>
                  <span className="shrink-0 font-mono text-[10.5px] text-brand-muted">
                    {int(p.entradas)} → {int(p.saidas)}
                    {p.excluidos > 0 && <span className="text-status-excluded"> · {int(p.excluidos)} separados</span>}
                  </span>
                </div>
                <p className="mt-0.5 text-brand-text">{p.o_que_fez}</p>
                {p.configuracao.map((c) => (
                  <p key={c} className="text-[11px] text-brand-muted">
                    {c}
                  </p>
                ))}
                {p.regras.length > 0 && (
                  <ul className="mt-1 list-disc pl-4 text-[11px] text-brand-muted">
                    {p.regras.map((r) => (
                      <li key={r}>{r}</li>
                    ))}
                  </ul>
                )}
              </li>
            </React.Fragment>
          ))}
        </ol>
      )}
    </section>
  );
};
