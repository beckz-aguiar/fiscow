/** Guia passo a passo (0.3.8): navega, destaca o alvo, fecha com Esc e lembra que já foi visto. */
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { GuiaPassoAPasso, guiaJaVisto, PASSOS_GUIA, TOUR_STORAGE_KEY, type PassoGuia } from './GuiaPassoAPasso';

const PASSOS: PassoGuia[] = [
  { titulo: 'Boas-vindas', texto: 'Olá' },
  { alvo: '[data-tour="executar"]', titulo: 'Executar', texto: 'Roda a análise' },
  { alvo: '[data-tour="nao-existe"]', titulo: 'Sem alvo', texto: 'Cartão no centro' },
];

beforeEach(() => window.localStorage.removeItem(TOUR_STORAGE_KEY));
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe('GuiaPassoAPasso', () => {
  it('avança, volta e conclui; depois de concluído, não abre sozinho de novo', () => {
    const onFechar = vi.fn();
    render(
      <>
        <button type="button" data-tour="executar">
          Executar fluxo
        </button>
        <GuiaPassoAPasso aberto onFechar={onFechar} passos={PASSOS} />
      </>,
    );
    expect(guiaJaVisto()).toBe(false);
    expect(screen.getByRole('dialog', { name: 'Boas-vindas' })).toBeTruthy();
    expect(screen.getByText('Passo 1 de 3')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: /Próximo/ }));
    expect(screen.getByRole('dialog', { name: 'Executar' })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: /Anterior/ }));
    expect(screen.getByRole('dialog', { name: 'Boas-vindas' })).toBeTruthy();
    fireEvent.keyDown(window, { key: 'ArrowRight' });
    fireEvent.keyDown(window, { key: 'ArrowRight' });
    // Alvo que não está na tela: o passo aparece mesmo assim, no centro
    expect(screen.getByRole('dialog', { name: 'Sem alvo' })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Começar a usar' }));
    expect(onFechar).toHaveBeenCalledTimes(1);
    expect(guiaJaVisto()).toBe(true);
  });

  it('fecha a qualquer momento pelo botão ou pelo Esc', () => {
    const onFechar = vi.fn();
    const { rerender } = render(<GuiaPassoAPasso aberto onFechar={onFechar} passos={PASSOS} />);
    fireEvent.click(screen.getAllByRole('button', { name: 'Fechar guia' })[0]);
    expect(onFechar).toHaveBeenCalledTimes(1);
    rerender(<GuiaPassoAPasso aberto={false} onFechar={onFechar} passos={PASSOS} />);
    rerender(<GuiaPassoAPasso aberto onFechar={onFechar} passos={PASSOS} />);
    fireEvent.keyDown(window, { key: 'Escape' });
    expect(onFechar).toHaveBeenCalledTimes(2);
  });

  it('os passos padrão apontam para as partes marcadas da tela e terminam explicando como começar', () => {
    const alvos = PASSOS_GUIA.map((p) => p.alvo).filter(Boolean);
    expect(alvos).toContain('[data-tour="areas"]');
    expect(alvos).toContain('[data-tour="menu"]');
    expect(PASSOS_GUIA[0].alvo).toBeUndefined();
    expect(PASSOS_GUIA[PASSOS_GUIA.length - 1].titulo).toMatch(/começar/);
  });
});
