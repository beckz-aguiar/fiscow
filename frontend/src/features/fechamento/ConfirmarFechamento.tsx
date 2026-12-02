/**
 * "Fechar sem salvar?" (aplicativo desktop): ao fechar a janela com fluxos não salvos, a ponte
 * nativa cancela o fechamento e pede esta caixa. Sem alterações pendentes, o Fiscow fecha direto.
 */
import React, { useEffect, useRef, useState } from 'react';
import { AlertTriangle, Save } from 'lucide-react';

export const EVENTO_PEDIDO_FECHAR = 'fiscow:pedido-fechar';

interface Props {
  /** Nomes dos fluxos com alterações não salvas. */
  pendentes: string[];
  /** O fluxo da guia ativa tem alterações (dá para salvar daqui). */
  ativoPendente: string | null;
  onSalvarAtivo: () => Promise<void> | void;
}

export const ConfirmarFechamento: React.FC<Props> = ({ pendentes, ativoPendente, onSalvarAtivo }) => {
  const [aberta, setAberta] = useState(false);
  const voltar = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    const aoPedir = () => {
      void window.pywebview?.api?.confirmacao_aberta?.();
      setAberta(true);
    };
    window.addEventListener(EVENTO_PEDIDO_FECHAR, aoPedir);
    return () => window.removeEventListener(EVENTO_PEDIDO_FECHAR, aoPedir);
  }, []);

  useEffect(() => {
    if (!aberta) return;
    voltar.current?.focus();
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && setAberta(false);
    window.addEventListener('keydown', esc);
    return () => window.removeEventListener('keydown', esc);
  }, [aberta]);

  if (!aberta) return null;
  return (
    <div className="fixed inset-0 z-[80] flex items-center justify-center bg-black/50 p-4">
      <div
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="fechar-titulo"
        aria-describedby="fechar-texto"
        className="w-full max-w-md rounded-2xl border border-brand-border bg-brand-surface p-5 text-xs shadow-2xl"
      >
        <h2 id="fechar-titulo" className="flex items-center gap-2 text-base font-extrabold text-brand-secondary">
          <AlertTriangle className="h-5 w-5 text-status-warning" aria-hidden />
          Fechar o Fiscow sem salvar?
        </h2>
        <div id="fechar-texto" className="mt-2 space-y-2 text-brand-text">
          <p>
            {pendentes.length === 1 ? 'Este fluxo tem alterações' : 'Estes fluxos têm alterações'} que não foram salvas. Se
            fechar agora, elas se perdem.
          </p>
          <ul className="list-disc space-y-0.5 pl-5 font-semibold text-brand-secondary">
            {pendentes.map((n, i) => (
              <li key={`${n}-${i}`}>{n}</li>
            ))}
          </ul>
          <p className="text-brand-muted">
            Para guardar, salve cada fluxo (Menu → Salvar fluxo). Arquivos já enviados aos Cadastros SPED e ao Data Lake
            não se perdem.
          </p>
        </div>
        <div className="mt-4 flex flex-wrap justify-end gap-2">
          <button
            ref={voltar}
            type="button"
            onClick={() => setAberta(false)}
            className="rounded-lg border border-brand-border px-3 py-1.5 font-semibold text-brand-secondary hover:border-brand-primary"
          >
            Voltar ao Fiscow
          </button>
          {ativoPendente && (
            <button
              type="button"
              onClick={() => {
                setAberta(false);
                void onSalvarAtivo();
              }}
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-primary px-3 py-1.5 font-semibold text-brand-on-primary hover:opacity-90"
            >
              <Save className="h-3.5 w-3.5" aria-hidden /> Salvar fluxo
            </button>
          )}
          <button
            type="button"
            onClick={() => void window.pywebview?.api?.fechar_sem_salvar?.()}
            className="rounded-lg border border-status-excluded/50 px-3 py-1.5 font-semibold text-status-excluded hover:bg-status-excluded-bg"
          >
            Fechar sem salvar
          </button>
        </div>
      </div>
    </div>
  );
};
