/** Temas (rebranding): Grafite e lima como padrão, claro/escuro e troca de paleta. */
import React from 'react';
import { act, cleanup, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { FAMILIAS, ThemeProvider, useTheme } from './ThemeProvider';

const Sonda: React.FC = () => {
  const { theme, isDark, familia, toggleColorMode, setFamilia } = useTheme();
  return (
    <div>
      <span data-testid="estado">{`${theme.presetId}|${isDark ? 'escuro' : 'claro'}|${familia}`}</span>
      <button type="button" onClick={toggleColorMode}>modo</button>
      <button type="button" onClick={() => setFamilia('classica')}>classica</button>
      <button type="button" onClick={() => setFamilia('grafite-lima')}>grafite</button>
    </div>
  );
};

const css = (v: string) => document.documentElement.style.getPropertyValue(v);

beforeEach(() => {
  try {
    window.localStorage.clear();
  } catch {
    // sem armazenamento
  }
});
afterEach(cleanup);

describe('Grafite e lima', () => {
  it('é o padrão de uma instalação nova, no escuro', () => {
    render(<ThemeProvider><Sonda /></ThemeProvider>);
    expect(screen.getByTestId('estado').textContent).toBe('grafite-lima-escuro|escuro|grafite-lima');
    expect(css('--brand-primary')).toBe('#A3E635');
    expect(css('--brand-on-primary')).toBe('#09090B');
  });

  it('no claro, o texto na cor da marca usa o lima escuro e o botão leva texto grafite', () => {
    render(<ThemeProvider><Sonda /></ThemeProvider>);
    act(() => screen.getByText('modo').click());
    expect(screen.getByTestId('estado').textContent).toBe('grafite-lima-claro|claro|grafite-lima');
    expect(css('--brand-primary')).toBe('#84CC16');
    expect(css('--brand-primary-text')).toBe('#4D7C0F');
    expect(css('--brand-on-primary')).toBe('#18181B');
  });

  it('trocar a paleta mantém o modo e a Clássica continua igual à de antes', () => {
    render(<ThemeProvider><Sonda /></ThemeProvider>);
    act(() => screen.getByText('classica').click());
    expect(screen.getByTestId('estado').textContent).toBe('modo-escuro|escuro|classica');
    expect(css('--brand-primary-text')).toBe(css('--brand-primary'));
    act(() => screen.getByText('modo').click());
    expect(screen.getByTestId('estado').textContent).toBe('fiscow-padrao|claro|classica');
    act(() => screen.getByText('grafite').click());
    expect(screen.getByTestId('estado').textContent).toBe('grafite-lima-claro|claro|grafite-lima');
  });

  it('quem já tinha escolhido um tema continua com ele', () => {
    window.localStorage.setItem('fiscow.color_mode.v1', 'fiscow-padrao');
    render(<ThemeProvider><Sonda /></ThemeProvider>);
    expect(screen.getByTestId('estado').textContent).toBe('fiscow-padrao|claro|classica');
  });

  it('o seletor oferece as duas paletas', () => {
    expect(FAMILIAS.map((f) => f.id)).toEqual(['grafite-lima', 'classica']);
  });
});
