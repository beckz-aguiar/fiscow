/**
 * Versões dos Guias e atualização pelo Portal SPED (Spec 0007, H1–H2).
 *
 * Mostra qual versão de cada Guia/Manual oficial está em uso. "Verificar atualizações" consulta o
 * Portal SPED (gov.br) só quando o usuário clica; "Atualizar" baixa, lê e valida os documentos
 * novos, com uma barra de progresso. Nada do usuário é enviado.
 */
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { CheckCircle2, CloudDownload, ExternalLink, Loader2, RefreshCw, RotateCcw, TriangleAlert } from 'lucide-react';
import { fiscowApi } from '../../services/api';
import type { GuiaAtualizacao, GuiaResumo, GuiaUpdateJob, SpedKind } from '../../types/fiscow';

const ETAPA_TEXT: Record<GuiaUpdateJob['etapa'], string> = {
  na_fila: 'Preparando',
  verificando: 'Consultando o Portal SPED',
  baixando: 'Baixando o documento oficial',
  lendo: 'Lendo registros, campos e regras',
  validando: 'Conferindo o catálogo',
  concluido: 'Concluído',
  parcial: 'Concluído com avisos',
  erro: 'Não foi possível atualizar',
};

interface VersoesViewProps {
  resumos: GuiaResumo[];
  onChanged: () => void;
}

export const VersoesView: React.FC<VersoesViewProps> = ({ resumos, onChanged }) => {
  const [status, setStatus] = useState<GuiaAtualizacao[] | null>(null);
  const [checking, setChecking] = useState(false);
  const [job, setJob] = useState<GuiaUpdateJob | null>(null);
  const [error, setError] = useState<string | null>(null);
  const timer = useRef<number | null>(null);

  const stopPolling = () => {
    if (timer.current) window.clearInterval(timer.current);
    timer.current = null;
  };
  useEffect(() => stopPolling, []);

  const verificar = useCallback(async () => {
    setChecking(true);
    setError(null);
    try {
      setStatus(await fiscowApi.checkGuiaUpdates());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Não foi possível consultar o Portal SPED.');
    } finally {
      setChecking(false);
    }
  }, []);

  const atualizar = async (speds: SpedKind[]) => {
    setError(null);
    try {
      const started = await fiscowApi.startGuiaUpdate(speds);
      setJob(started);
      stopPolling();
      timer.current = window.setInterval(() => {
        void fiscowApi
          .getGuiaUpdateJob(started.job_id)
          .then((j) => {
            setJob(j);
            if (j.terminado) {
              stopPolling();
              onChanged();
              void verificar();
            }
          })
          .catch(() => stopPolling());
      }, 600);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Não foi possível iniciar a atualização.');
    }
  };

  const restaurar = async (sped: SpedKind) => {
    await fiscowApi.restoreGuiaBundled(sped);
    onChanged();
    if (status) void verificar();
  };

  const pendentes = (status ?? []).filter((s) => s.atualizar).map((s) => s.sped);
  const emAndamento = job !== null && !job.terminado;
  const porSped = new Map((status ?? []).map((s) => [s.sped, s]));

  return (
    <div className="mx-auto max-w-5xl space-y-5 p-6">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-extrabold text-brand-secondary">Versões dos Guias</h2>
          <p className="mt-1 max-w-2xl text-xs leading-relaxed text-brand-muted">
            Tudo o que aparece nesta aba vem dos documentos oficiais publicados no Portal SPED. Veja
            qual versão está em uso e, quando sair uma nova, atualize com um clique: o Fiscow baixa o
            documento, lê os registros, campos e regras, e passa a usá-los nas próximas análises.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => void verificar()}
            disabled={checking || emAndamento}
            className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border bg-brand-surface px-3 py-1.5 text-xs font-semibold text-brand-secondary hover:border-brand-primary disabled:opacity-50"
          >
            {checking ? <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden /> : <RefreshCw className="h-3.5 w-3.5" aria-hidden />}
            Verificar atualizações
          </button>
          <button
            type="button"
            onClick={() => void atualizar(pendentes)}
            disabled={!pendentes.length || emAndamento}
            className="inline-flex items-center gap-1.5 rounded-lg bg-brand-primary px-3 py-1.5 text-xs font-bold text-brand-on-primary hover:opacity-95 disabled:opacity-40"
          >
            <CloudDownload className="h-3.5 w-3.5" aria-hidden />
            {pendentes.length ? `Atualizar ${pendentes.length} guia(s)` : 'Atualizar'}
          </button>
        </div>
      </header>

      {error && <p role="alert" className="rounded-lg bg-status-excluded-bg p-3 text-xs text-status-excluded">{error}</p>}

      {job && (
        <section aria-live="polite" className="rounded-xl border border-brand-border bg-brand-surface p-4">
          <div className="flex items-center justify-between text-xs">
            <span className="font-bold text-brand-secondary">{ETAPA_TEXT[job.etapa]}</span>
            <span className="font-mono text-brand-muted">{Math.round(job.progresso)}%</span>
          </div>
          <div
            role="progressbar"
            aria-label="Progresso da atualização dos Guias"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={Math.round(job.progresso)}
            className="mt-2 h-2.5 overflow-hidden rounded-full bg-brand-background"
          >
            <div
              className={`h-full rounded-full transition-[width] duration-500 ${job.etapa === 'erro' ? 'bg-status-excluded' : 'bg-brand-primary'}`}
              style={{ width: `${Math.max(2, job.progresso)}%` }}
            />
          </div>
          <p className="mt-2 text-[11.5px] text-brand-text">{job.mensagem}</p>
          {Object.entries(job.erros).map(([sped, msg]) => (
            <p key={sped} className="mt-1 text-[11px] text-status-excluded">
              {resumos.find((r) => r.sped === sped)?.nome ?? sped}: {msg}
            </p>
          ))}
        </section>
      )}

      <div className="overflow-hidden rounded-xl border border-brand-border bg-brand-surface">
        <table className="w-full text-xs">
          <thead>
            <tr className="border-b border-brand-border text-left text-[10px] uppercase tracking-wider text-brand-muted">
              <th scope="col" className="px-3 py-2">Escrituração</th>
              <th scope="col" className="px-3 py-2">Documento oficial</th>
              <th scope="col" className="px-3 py-2">Versão em uso</th>
              <th scope="col" className="px-3 py-2">No Portal SPED</th>
              <th scope="col" className="px-3 py-2"><span className="sr-only">Ações</span></th>
            </tr>
          </thead>
          <tbody className="divide-y divide-brand-border/70">
            {resumos.map((r) => {
              const st = porSped.get(r.sped);
              return (
                <tr key={r.sped} className="align-top">
                  <td className="px-3 py-2.5 font-semibold text-brand-secondary">{r.nome}</td>
                  <td className="px-3 py-2.5 text-brand-text">
                    {r.documento}
                    {r.url_fonte && (
                      <a
                        href={r.url_fonte}
                        target="_blank"
                        rel="noreferrer noopener"
                        className="ml-1 inline-flex items-center gap-0.5 text-[11px] font-semibold text-brand-primary hover:underline"
                      >
                        fonte <ExternalLink className="h-3 w-3" aria-hidden />
                      </a>
                    )}
                  </td>
                  <td className="whitespace-nowrap px-3 py-2.5">
                    <span className="font-mono font-bold text-brand-secondary">{r.versao_guia}</span>
                    <span
                      className={`ml-1.5 rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                        r.origem === 'atualizado' ? 'bg-brand-primary/10 text-brand-primary' : 'bg-brand-background text-brand-muted'
                      }`}
                      title={r.origem === 'atualizado' ? `Baixado do Portal SPED em ${r.extraido_em}` : 'Veio com esta versão do Fiscow'}
                    >
                      {r.origem === 'atualizado' ? 'atualizado' : 'veio com o Fiscow'}
                    </span>
                  </td>
                  <td className="px-3 py-2.5">
                    {!st ? (
                      <span className="text-brand-muted">—</span>
                    ) : st.erro ? (
                      <span className="inline-flex items-center gap-1 text-status-warning" title={st.erro}>
                        <TriangleAlert className="h-3.5 w-3.5" aria-hidden /> sem resposta
                      </span>
                    ) : st.atualizar ? (
                      <span className="font-semibold text-status-warning">Nova: {st.versao_disponivel}</span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-status-approved">
                        <CheckCircle2 className="h-3.5 w-3.5" aria-hidden /> em dia
                      </span>
                    )}
                  </td>
                  <td className="whitespace-nowrap px-3 py-2.5 text-right">
                    {st?.atualizar && (
                      <button
                        type="button"
                        disabled={emAndamento}
                        onClick={() => void atualizar([r.sped])}
                        className="text-[11px] font-semibold text-brand-primary hover:underline disabled:opacity-40"
                      >
                        Atualizar
                      </button>
                    )}
                    {r.origem === 'atualizado' && (
                      <button
                        type="button"
                        disabled={emAndamento}
                        onClick={() => void restaurar(r.sped)}
                        className="ml-2 inline-flex items-center gap-1 text-[11px] text-brand-muted hover:text-brand-secondary disabled:opacity-40"
                        title="Voltar ao Guia que veio com o Fiscow"
                      >
                        <RotateCcw className="h-3 w-3" aria-hidden /> Restaurar
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <p className="text-[11px] leading-snug text-brand-muted">
        🔒 A consulta e o download acontecem só quando você clica, direto do site oficial (gov.br),
        sem enviar nenhum dado seu. O Guia que veio com o Fiscow nunca é apagado: use "Restaurar" para
        voltar a ele. Análises já feitas continuam com a versão que usaram.
      </p>
    </div>
  );
};
