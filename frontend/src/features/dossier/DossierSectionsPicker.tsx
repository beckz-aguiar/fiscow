/**
 * Configurações do Dossiê (Spec 0008, H9): escolher quais seções existentes entram na saída
 * (HTML, Markdown e PDF). A lista vem do backend, que é quem produz o Dossiê.
 */
import React, { useEffect, useState } from 'react';
import { fiscowApi } from '../../services/api';
import type { DossierSection } from '../../types/fiscow';

let cache: DossierSection[] | null = null;

export function useDossierSections(): DossierSection[] {
  const [secoes, setSecoes] = useState<DossierSection[]>(cache ?? []);
  useEffect(() => {
    if (cache) return;
    let cancelled = false;
    fiscowApi
      .getDossierSections()
      .then((s) => {
        cache = s;
        if (!cancelled) setSecoes(s);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, []);
  return secoes;
}

interface PickerProps {
  /** Seções escolhidas; null = nunca configurado (todas). */
  value: string[] | null;
  onChange: (next: string[]) => void;
  disabled?: boolean;
}

export const DossierSectionsPicker: React.FC<PickerProps> = ({ value, onChange, disabled = false }) => {
  const secoes = useDossierSections();
  const escolhidas = value ?? secoes.map((s) => s.id);
  const todas = secoes.length > 0 && escolhidas.length === secoes.length;

  const toggle = (id: string) => {
    const set = new Set(escolhidas);
    if (set.has(id)) set.delete(id);
    else set.add(id);
    // Mantém a ordem do catálogo
    onChange(secoes.map((s) => s.id).filter((s) => set.has(s)));
  };

  if (!secoes.length) return <p className="text-[11px] text-brand-muted">Carregando seções do Dossiê...</p>;

  return (
    <fieldset className="space-y-1" disabled={disabled}>
      <legend className="sr-only">Seções incluídas no Dossiê</legend>
      <div className="mb-1.5 flex items-center justify-between text-[11px]">
        <span className="text-brand-muted">
          {escolhidas.length} de {secoes.length} seções
        </span>
        <button
          type="button"
          onClick={() => onChange(todas ? [] : secoes.map((s) => s.id))}
          className="font-semibold text-brand-primary hover:underline disabled:opacity-40"
        >
          {todas ? 'Desmarcar todas' : 'Marcar todas'}
        </button>
      </div>
      {secoes.map((s) => (
        <label
          key={s.id}
          className="flex cursor-pointer items-start gap-2 rounded-lg px-1.5 py-1 hover:bg-brand-background"
        >
          <input
            type="checkbox"
            checked={escolhidas.includes(s.id)}
            onChange={() => toggle(s.id)}
            className="mt-0.5 h-3.5 w-3.5 accent-[var(--brand-primary)]"
          />
          <span>
            <span className="block text-xs font-semibold text-brand-secondary">{s.titulo}</span>
            <span className="block text-[10.5px] leading-snug text-brand-muted">{s.descricao}</span>
          </span>
        </label>
      ))}
    </fieldset>
  );
};
