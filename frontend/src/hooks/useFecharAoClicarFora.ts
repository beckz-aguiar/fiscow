/**
 * Fecha uma caixa suspensa (menu, filtro, lista de opções) ao clicar fora dela ou apertar Esc.
 *
 * Escuta o toque na fase de captura: o canvas (React Flow) e outras áreas interceptam o clique para
 * arrastar e dar zoom e não deixam o evento chegar à janela; na captura ele é visto antes disso.
 * `dentro` são os elementos que contam como "dentro" (a caixa e o botão que a abre).
 */
import { useEffect, useRef } from 'react';
import type { RefObject } from 'react';

export function useFecharAoClicarFora(
  aberto: boolean,
  dentro: RefObject<HTMLElement | null> | RefObject<HTMLElement | null>[],
  fechar: () => void,
): void {
  // A função mais recente, sem reinstalar os ouvintes a cada renderização
  const fecharRef = useRef(fechar);
  fecharRef.current = fechar;
  const refs = Array.isArray(dentro) ? dentro : [dentro];
  const refsRef = useRef(refs);
  refsRef.current = refs;

  useEffect(() => {
    if (!aberto) return;
    const aoTocar = (e: Event) => {
      const alvo = e.target as Node | null;
      if (alvo && refsRef.current.some((r) => r.current?.contains(alvo))) return;
      fecharRef.current();
    };
    const aoTeclar = (e: KeyboardEvent) => {
      if (e.key === 'Escape') fecharRef.current();
    };
    document.addEventListener('pointerdown', aoTocar, true);
    document.addEventListener('keydown', aoTeclar);
    return () => {
      document.removeEventListener('pointerdown', aoTocar, true);
      document.removeEventListener('keydown', aoTeclar);
    };
  }, [aberto]);
}
