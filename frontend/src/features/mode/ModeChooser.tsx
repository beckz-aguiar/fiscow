/** Escolha do modo no primeiro uso e alternador compacto na barra superior. */
import React from 'react';
import { GraduationCap, Sparkles } from 'lucide-react';
import type { UiMode } from '../../content/labels';
import { useMode } from './ModeContext';

const OPTIONS: {
  mode: UiMode;
  title: string;
  subtitle: string;
  points: string[];
  icon: React.ReactNode;
}[] = [
  {
    mode: 'essencial',
    title: 'Essencial',
    subtitle: 'Estou aprendendo',
    points: [
      'Nomes simples nas ferramentas e colunas',
      'Frases explicando cada resultado',
      'Termos técnicos com explicação ao passar o mouse',
    ],
    icon: <GraduationCap className="h-6 w-6" aria-hidden />,
  },
  {
    mode: 'especialista',
    title: 'Especialista',
    subtitle: 'Já trabalho com isso',
    points: [
      'Códigos originais (cfop, v_bc_icms, C170)',
      'Consulta SQL e linha bruta do SPED',
      'Contadores compactos nas ferramentas',
    ],
    icon: <Sparkles className="h-6 w-6" aria-hidden />,
  },
];

export const ModeChooserDialog: React.FC = () => {
  const { needsChoice, setMode } = useMode();
  if (!needsChoice) return null;
  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="mode-chooser-title"
      className="fixed inset-0 z-[80] flex items-center justify-center bg-black/45 p-4"
    >
      <div className="w-full max-w-2xl rounded-2xl border border-brand-border bg-brand-surface p-6 shadow-2xl">
        <h2 id="mode-chooser-title" className="text-lg font-extrabold text-brand-secondary">
          Como você prefere usar o Fiscow?
        </h2>
        <p className="mt-1 text-sm text-brand-muted">
          Os números são os mesmos nos dois modos: muda só a forma de apresentar. Você pode trocar
          quando quiser no botão do topo.
        </p>
        <div className="mt-5 grid gap-3 sm:grid-cols-2">
          {OPTIONS.map((opt) => (
            <button
              key={opt.mode}
              type="button"
              onClick={() => setMode(opt.mode)}
              className="group rounded-xl border-2 border-brand-border bg-brand-background p-4 text-left transition hover:border-brand-primary focus:border-brand-primary focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary/50"
            >
              <div className="flex items-center gap-3 text-brand-primary">
                {opt.icon}
                <div>
                  <div className="text-base font-bold text-brand-secondary">{opt.title}</div>
                  <div className="text-xs text-brand-muted">{opt.subtitle}</div>
                </div>
              </div>
              <ul className="mt-3 space-y-1 text-xs text-brand-text">
                {opt.points.map((p) => (
                  <li key={p} className="flex gap-1.5">
                    <span aria-hidden className="text-brand-primary">
                      •
                    </span>
                    {p}
                  </li>
                ))}
              </ul>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};

/** `curto`: rótulos abreviados para janelas estreitas (Spec 0024), com o nome completo acessível. */
export const ModeToggle: React.FC<{ curto?: boolean }> = ({ curto = false }) => {
  const { mode, setMode } = useMode();
  return (
    <div
      role="radiogroup"
      aria-label="Modo de apresentação"
      className="inline-flex rounded-lg border border-brand-border bg-brand-background p-0.5 text-[11px] font-semibold"
    >
      {OPTIONS.map((opt) => {
        const active = mode === opt.mode;
        return (
          <button
            key={opt.mode}
            type="button"
            role="radio"
            aria-checked={active}
            aria-label={opt.title}
            onClick={() => setMode(opt.mode)}
            title={`${opt.title}: ${opt.subtitle}`}
            className={`whitespace-nowrap rounded-md px-2 py-1 transition focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary/50 ${
              active
                ? 'bg-brand-primary text-brand-on-primary'
                : 'text-brand-muted hover:text-brand-secondary'
            }`}
          >
            {curto ? `${opt.title.slice(0, 3)}.` : opt.title}
          </button>
        );
      })}
    </div>
  );
};
