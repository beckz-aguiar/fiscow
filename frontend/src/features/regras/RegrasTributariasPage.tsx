/**
 * Aba "Regras tributárias" (Spec 0017, H7): quanto o imposto deveria ser e por quê. Reúne os
 * pacotes de conferência (alíquotas, condições, vigência, dispositivo legal e fonte, editáveis) e a
 * Reforma Tributária. Como preencher o arquivo do SPED fica na aba "Guias SPED".
 *
 * Endereço de cada regra: regras/{pack_id}/{rule_id} (ver features/navigation/addresses.ts).
 */
import React, { useEffect, useState } from 'react';
import { Info, Landmark, ListChecks, Scale } from 'lucide-react';
import { AliquotasView } from '../guias/AliquotasView';
import { ReformaView } from '../guias/ReformaView';
import { CoberturaView } from './CoberturaView';

type Section = 'cobertura' | 'pacotes' | 'reforma';

export interface RegraFocus {
  packId: string;
  ruleId?: string;
}

const SECTIONS: { id: Section; label: string; hint: string; icon: React.ReactNode }[] = [
  {
    id: 'cobertura',
    label: 'O que o Fiscow confere',
    hint: 'Cada tributo, em notas e no SPED, e o que ainda falta',
    icon: <ListChecks className="h-4 w-4" aria-hidden />,
  },
  {
    id: 'pacotes',
    label: 'Alíquotas e conferências',
    hint: 'As regras usadas em "Conferir impostos", com base legal',
    icon: <Scale className="h-4 w-4" aria-hidden />,
  },
  {
    id: 'reforma',
    label: 'Reforma Tributária',
    hint: 'IBS, CBS, Imposto Seletivo e o que muda em 2027',
    icon: <Landmark className="h-4 w-4" aria-hidden />,
  },
];

export const RegrasTributariasPage: React.FC<{ focus?: RegraFocus | null }> = ({ focus }) => {
  const [section, setSection] = useState<Section>(focus ? 'pacotes' : 'cobertura');
  // Pacote aberto a partir da matriz de cobertura (vale até chegar um foco de fora)
  const [pacoteLocal, setPacoteLocal] = useState<string | null>(null);

  useEffect(() => {
    if (focus) {
      setSection('pacotes');
      setPacoteLocal(null);
    }
  }, [focus]);

  return (
    <div className="flex h-full min-h-0">
      <nav aria-label="Seções das Regras tributárias" className="flex w-60 shrink-0 flex-col gap-1 border-r border-brand-border bg-brand-surface p-3">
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
        <aside className="mt-auto rounded-xl border border-brand-border/70 bg-brand-background/60 p-3 text-[11px] leading-snug text-brand-muted">
          <span className="mb-1 flex items-center gap-1 font-semibold text-brand-secondary">
            <Info className="h-3.5 w-3.5 text-brand-primary" aria-hidden /> Regras × Guias SPED
          </span>
          Aqui fica <b>quanto o imposto deveria ser</b> e a lei que diz isso. Em <b>Guias SPED</b> fica{' '}
          <b>como preencher o arquivo</b> que informa esses valores ao Fisco.
        </aside>
      </nav>
      <div className="min-w-0 flex-1 overflow-y-auto bg-brand-background">
        {section === 'cobertura' && (
          <CoberturaView
            onAbrirPacote={(id) => {
              setPacoteLocal(id);
              setSection('pacotes');
            }}
          />
        )}
        {section === 'pacotes' && (
          <AliquotasView
            focusPackId={pacoteLocal ?? focus?.packId}
            focusRuleId={pacoteLocal ? undefined : focus?.ruleId}
          />
        )}
        {section === 'reforma' && <ReformaView />}
      </div>
    </div>
  );
};
