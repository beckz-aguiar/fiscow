/** "Detalhe técnico" de uma ferramenta (Spec 0025): o nome técnico e como ela funciona por dentro. */
import React from 'react';
import { NODE_TEXT } from '../../content/labels';
import type { NodeType } from '../../types/fiscow';

export const DetalheTecnico: React.FC<{ type: NodeType }> = ({ type }) => {
  const text = NODE_TEXT[type];
  if (!text?.tecnico) return null;
  return (
    <details className="rounded-lg border border-brand-border bg-brand-background/60 px-2.5 py-1.5 text-[11px] text-brand-muted">
      <summary className="cursor-pointer font-semibold text-brand-secondary">
        Detalhe técnico{text.nomeTecnico ? ` · ${text.nomeTecnico}` : ''}
      </summary>
      <p className="mt-1 leading-snug">{text.tecnico}</p>
    </details>
  );
};
