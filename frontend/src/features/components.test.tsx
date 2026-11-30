import React from 'react';
import { act, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup } from '@testing-library/react';
import { Term } from '../components/Glossary/Term';
import type { SpedTreeNode } from '../types/fiscow';
import { ModeChooserDialog, ModeToggle } from './mode/ModeChooser';
import { ModeProvider, useMode } from './mode/ModeContext';
import { SpedTree, type ChildrenState } from './sped/SpedTree';

afterEach(() => {
  cleanup();
  window.localStorage.clear();
  vi.restoreAllMocks();
});

const ShowMode: React.FC = () => <span data-testid="mode">{useMode().mode}</span>;

describe('Modo Essencial × Especialista', () => {
  it('pergunta no primeiro uso e lembra a escolha', () => {
    render(
      <ModeProvider>
        <ModeChooserDialog />
        <ShowMode />
      </ModeProvider>,
    );
    expect(screen.getByRole('dialog', { name: /como você prefere/i })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: /especialista/i }));
    expect(screen.queryByRole('dialog')).toBeNull();
    expect(screen.getByTestId('mode').textContent).toBe('especialista');
    expect(window.localStorage.getItem('fiscow.ui_mode.v1')).toBe('especialista');
  });

  it('funciona mesmo sem localStorage (modo privado)', () => {
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('bloqueado');
    });
    render(
      <ModeProvider initialMode="essencial">
        <ModeToggle />
        <ShowMode />
      </ModeProvider>,
    );
    fireEvent.click(screen.getByRole('radio', { name: /especialista/i }));
    expect(screen.getByTestId('mode').textContent).toBe('especialista');
  });
});

describe('<Term> do glossário', () => {
  it('mostra a explicação no foco do teclado e esconde com Esc', () => {
    render(<Term id="cfop">CFOP</Term>);
    const trigger = screen.getByText('CFOP');
    act(() => trigger.focus());
    expect(screen.getByRole('tooltip').textContent).toContain('Código Fiscal de Operações');
    fireEvent.keyDown(window, { key: 'Escape' });
    expect(screen.queryByRole('tooltip')).toBeNull();
  });

  it('sem verbete, mostra só o texto', () => {
    render(<Term id="inexistente">X</Term>);
    expect(screen.getByText('X').getAttribute('tabindex')).toBeNull();
  });
});

describe('Árvore SPED (padrão ARIA treeview)', () => {
  const node = (linha: number, reg: string, pai: number | null, filhos = 0): SpedTreeNode => ({
    linha,
    reg,
    nivel: pai === null ? 0 : 1,
    linha_pai: pai,
    nome: reg,
    rotulo: `Registro ${reg}`,
    filhos,
    alertas: reg === 'C170' ? 1 : 0,
    alertas_abaixo: 0,
  });
  const map = new Map<number | null, ChildrenState>([
    [null, { nodes: [node(1, '0000', null, 2)], total: 1, loading: false }],
    [1, { nodes: [node(2, 'C100', 1), node(3, 'C170', 1)], total: 5, loading: false }],
  ]);

  it('navega com setas e expande com →', () => {
    const onSelect = vi.fn();
    const onToggle = vi.fn();
    render(
      <SpedTree
        children={map}
        expanded={new Set([1])}
        selected={2}
        showCodes={false}
        onToggle={onToggle}
        onSelect={onSelect}
        onLoadMore={vi.fn()}
      />,
    );
    const items = screen.getAllByRole('treeitem');
    expect(items).toHaveLength(3);
    expect(items[0].getAttribute('aria-expanded')).toBe('true');
    fireEvent.keyDown(items[1], { key: 'ArrowDown' });
    expect(onSelect).toHaveBeenLastCalledWith(expect.objectContaining({ linha: 3 }));
    fireEvent.keyDown(items[1], { key: 'ArrowLeft' });
    expect(onSelect).toHaveBeenLastCalledWith(expect.objectContaining({ linha: 1 }));
    fireEvent.keyDown(items[0], { key: 'ArrowLeft' });
    expect(onToggle).toHaveBeenCalledWith(expect.objectContaining({ linha: 1 }));
  });

  it('oferece "mostrar mais" quando há filhos não carregados e indica alertas em texto', () => {
    const onLoadMore = vi.fn();
    render(
      <SpedTree
        children={map}
        expanded={new Set([1])}
        selected={null}
        showCodes={false}
        onToggle={vi.fn()}
        onSelect={vi.fn()}
        onLoadMore={onLoadMore}
      />,
    );
    fireEvent.click(screen.getByRole('button', { name: /mostrar mais \(3 restantes\)/i }));
    expect(onLoadMore).toHaveBeenCalledWith(1);
    expect(screen.getByText(/alerta\(s\) neste registro/)).toBeTruthy();
  });
});
