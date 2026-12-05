import { useEffect, useState } from 'react';

/**
 * Largura da janela, atualizada ao redimensionar (Spec 0024): a barra superior se reorganiza por
 * faixas de largura para nunca sobrepor elementos.
 */
export function useLarguraJanela(): number {
  const [largura, setLargura] = useState(() => (typeof window === 'undefined' ? 1440 : window.innerWidth));
  useEffect(() => {
    let quadro = 0;
    const medir = () => {
      cancelAnimationFrame(quadro);
      quadro = requestAnimationFrame(() => setLargura(window.innerWidth));
    };
    window.addEventListener('resize', medir);
    return () => {
      cancelAnimationFrame(quadro);
      window.removeEventListener('resize', medir);
    };
  }, []);
  return largura;
}

/** Faixas de largura da barra superior (Spec 0024, R1.1). */
export const FAIXAS = {
  /** Abaixo disso, os controles do Estúdio vão para uma segunda faixa. */
  duasFaixas: 1440,
  /** Abaixo disso, abas com rótulo curto e Dados locais / Dossiê só com ícone. */
  compacto: 1100,
  /** Abaixo disso, logotipo sem o nome e Executar só com ícone. */
  estreito: 860,
} as const;

/** Como a barra superior se organiza numa largura (Spec 0024, R1.1). */
export function faixasDaBarra(largura: number): { duasFaixas: boolean; compacto: boolean; estreito: boolean } {
  return {
    duasFaixas: largura < FAIXAS.duasFaixas,
    compacto: largura < FAIXAS.compacto,
    estreito: largura < FAIXAS.estreito,
  };
}
