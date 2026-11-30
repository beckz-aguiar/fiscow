/** Estados visuais da Vaquinha Guia (Spec 0008, H1): aguardando ↔ ajudando. */
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { CowGuide, VAQUINHA_IMG } from './CowGuide';

afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

const renderGuide = () =>
  render(
    <CowGuide enabled bottomOffsetClass="bottom-4" onDisable={() => {}} onOpenProfile={() => {}} onOpenLake={() => {}} />,
  );

const mascot = (container: HTMLElement) => container.querySelector('img[data-estado]') as HTMLImageElement;

describe('Vaquinha Guia', () => {
  it('usa os PNGs oficiais de cada estado e volta a aguardar ao fechar pelo X', () => {
    vi.useFakeTimers();
    const { container } = renderGuide();
    expect(mascot(container).getAttribute('src')).toBe(VAQUINHA_IMG.aguardando);
    expect(VAQUINHA_IMG).toEqual({
      aguardando: '/brand/vaquinha_sentada.png',
      ajudando: '/brand/vaquinha_ajudando.png',
    });

    fireEvent.click(screen.getByRole('button', { name: /vaquinha guia/i }));
    expect(mascot(container).dataset.estado).toBe('ajudando');
    expect(mascot(container).getAttribute('src')).toBe(VAQUINHA_IMG.ajudando);
    act(() => vi.advanceTimersByTime(300));
    expect(screen.getByText('Guia do Fiscow')).toBeTruthy();

    fireEvent.click(screen.getByTitle('Fechar diálogo'));
    expect(screen.queryByText('Guia do Fiscow')).toBeNull();
    expect(mascot(container).getAttribute('src')).toBe(VAQUINHA_IMG.aguardando);
  });

  it('clicar de novo na vaquinha fecha a ajuda e ela volta a aguardar', () => {
    vi.useFakeTimers();
    const { container } = renderGuide();
    fireEvent.click(screen.getByRole('button', { name: /vaquinha guia/i }));
    act(() => vi.advanceTimersByTime(300));
    fireEvent.click(screen.getByRole('button', { name: /fechar o guia do fiscow/i }));
    expect(mascot(container).dataset.estado).toBe('aguardando');
  });
});
