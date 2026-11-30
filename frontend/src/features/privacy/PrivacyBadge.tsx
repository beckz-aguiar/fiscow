/** Selo de privacidade (Spec 0001, H5): explica onde ficam os dados e permite apagá-los. */
import React, { useEffect, useRef, useState } from 'react';
import { Eye, EyeOff, Lock, Trash2 } from 'lucide-react';

interface PrivacyBadgeProps {
  revealPersonal: boolean;
  onToggleReveal: (next: boolean) => void;
  canDelete: boolean;
  onDeleteRunData: () => void;
}

export const PrivacyBadge: React.FC<PrivacyBadgeProps> = ({
  revealPersonal,
  onToggleReveal,
  canDelete,
  onDeleteRunData,
}) => {
  const [open, setOpen] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const ref = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false);
        setConfirming(false);
      }
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false);
    };
    window.addEventListener('mousedown', onDown);
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener('mousedown', onDown);
      window.removeEventListener('keydown', onKey);
    };
  }, [open]);

  return (
    <div className="relative" ref={ref}>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-haspopup="dialog"
        title="Privacidade: seus dados ficam neste computador"
        className="inline-flex items-center gap-1 rounded-lg border border-status-approved/40 bg-status-approved-bg px-2 py-1 text-[11px] font-semibold text-status-approved"
      >
        <Lock className="h-3.5 w-3.5" aria-hidden />
        <span className="hidden lg:inline">Dados locais</span>
      </button>
      {open && (
        <div
          role="dialog"
          aria-label="Privacidade e dados"
          className="absolute right-0 top-9 z-50 w-80 space-y-3 rounded-xl border border-brand-border bg-brand-surface p-4 text-xs shadow-2xl"
        >
          <div>
            <h3 className="font-bold text-brand-secondary">Seus dados ficam neste computador</h3>
            <p className="mt-1 leading-snug text-brand-text">
              O Fiscow não envia notas, SPED nem resultados para a internet. Nada sai daqui sem você
              exportar ou publicar. Análises antigas são apagadas automaticamente após 30 dias.
            </p>
          </div>
          <label className="flex cursor-pointer items-start gap-2 rounded-lg border border-brand-border bg-brand-background p-2.5">
            <input
              type="checkbox"
              checked={revealPersonal}
              onChange={(e) => onToggleReveal(e.target.checked)}
              className="mt-0.5"
            />
            <span>
              <span className="inline-flex items-center gap-1 font-semibold text-brand-secondary">
                {revealPersonal ? <Eye className="h-3.5 w-3.5" aria-hidden /> : <EyeOff className="h-3.5 w-3.5" aria-hidden />}
                Exibir documentos pessoais completos
              </span>
              <span className="mt-0.5 block text-[11px] text-brand-muted">
                CPF aparece mascarado (***.456.789-**) por padrão, conforme a LGPD. Vale só até
                fechar o Fiscow.
              </span>
            </span>
          </label>
          <div className="border-t border-brand-border pt-3">
            {!confirming ? (
              <button
                type="button"
                disabled={!canDelete}
                onClick={() => setConfirming(true)}
                className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-status-excluded/40 bg-status-excluded-bg px-3 py-1.5 font-semibold text-status-excluded disabled:opacity-40"
              >
                <Trash2 className="h-3.5 w-3.5" aria-hidden />
                Apagar dados desta análise
              </button>
            ) : (
              <div className="space-y-2" role="alertdialog" aria-label="Confirmar exclusão">
                <p className="text-brand-text">
                  Apagar os resultados desta execução e os XMLs/SPED enviados para ela? Seus arquivos
                  originais não são tocados. Não dá para desfazer.
                </p>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      onDeleteRunData();
                      setConfirming(false);
                      setOpen(false);
                    }}
                    className="flex-1 rounded-lg bg-status-excluded px-3 py-1.5 font-bold text-brand-surface"
                  >
                    Apagar
                  </button>
                  <button
                    type="button"
                    onClick={() => setConfirming(false)}
                    className="flex-1 rounded-lg border border-brand-border px-3 py-1.5 font-semibold text-brand-secondary"
                  >
                    Cancelar
                  </button>
                </div>
              </div>
            )}
            {!canDelete && (
              <p className="mt-1 text-[11px] text-brand-muted">Execute um fluxo para ter dados a apagar.</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
