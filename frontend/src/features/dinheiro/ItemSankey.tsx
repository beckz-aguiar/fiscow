/**
 * Sankey de um item (Spec 0017, H8): em "Entender esta linha", o caminho do dinheiro daquele item
 * (mercadoria, impostos e a situação de cada conferência). Avisa quem o usa se não houver gráfico
 * (ex.: fluxo sem entrada de notas), para que a explicação anterior continue aparecendo.
 */
import React, { useEffect, useState } from 'react';
import { fiscowApi } from '../../services/api';
import type { SankeyLayout } from '../../types/fiscow';
import { SankeyChart } from './SankeyChart';

interface Props {
  runId: string;
  chave: string;
  nItem: number;
  onIndisponivel: () => void;
}

export const ItemSankey: React.FC<Props> = ({ runId, chave, nItem, onIndisponivel }) => {
  const [layout, setLayout] = useState<SankeyLayout | null>(null);
  useEffect(() => {
    let cancelado = false;
    fiscowApi
      .getDinheiro(runId, 'item', 'declarado', `item:${chave}#${nItem}`)
      .then((l) => {
        if (cancelado) return;
        if (l.nos.length) setLayout(l);
        else onIndisponivel();
      })
      .catch(() => !cancelado && onIndisponivel());
    return () => {
      cancelado = true;
    };
  }, [runId, chave, nItem, onIndisponivel]);

  if (!layout) return <p className="text-brand-muted">Montando o caminho do dinheiro deste item...</p>;
  return (
    <figure aria-label="Caminho do dinheiro deste item">
      <SankeyChart layout={layout} selecionado={null} onSelecionar={() => undefined} zoom={false} />
      <figcaption className="text-[11px] text-brand-muted">
        O valor do item se dividindo em mercadoria, impostos e a situação de cada conferência.
      </figcaption>
    </figure>
  );
};
