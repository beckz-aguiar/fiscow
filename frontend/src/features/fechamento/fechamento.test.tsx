/** "Fechar o Fiscow sem salvar?": a caixa que o desktop pede ao fechar com fluxos não salvos. */
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ConfirmarFechamento, EVENTO_PEDIDO_FECHAR } from './ConfirmarFechamento';

const api = {
  confirmacao_aberta: vi.fn().mockResolvedValue({ ok: true }),
  fechar_sem_salvar: vi.fn().mockResolvedValue({ ok: true }),
};

beforeEach(() => {
  (window as unknown as { pywebview: unknown }).pywebview = { api };
});
afterEach(() => {
  cleanup();
  vi.clearAllMocks();
  delete (window as unknown as { pywebview?: unknown }).pywebview;
});

const pedir = () => act(() => void window.dispatchEvent(new CustomEvent(EVENTO_PEDIDO_FECHAR)));

describe('ConfirmarFechamento', () => {
  it('aparece só quando o desktop pede, avisa a ponte e lista os fluxos não salvos', () => {
    render(<ConfirmarFechamento pendentes={['Raio-X do imposto', 'Meu fluxo']} ativoPendente="Meu fluxo" onSalvarAtivo={vi.fn()} />);
    expect(screen.queryByRole('alertdialog')).toBeNull();
    pedir();
    expect(screen.getByRole('alertdialog', { name: 'Fechar o Fiscow sem salvar?' })).toBeTruthy();
    expect(api.confirmacao_aberta).toHaveBeenCalled();
    expect(screen.getByText('Raio-X do imposto')).toBeTruthy();
  });

  it('"Fechar sem salvar" fecha pela ponte; "Voltar" só fecha a caixa', () => {
    render(<ConfirmarFechamento pendentes={['Meu fluxo']} ativoPendente="Meu fluxo" onSalvarAtivo={vi.fn()} />);
    pedir();
    fireEvent.click(screen.getByRole('button', { name: 'Voltar ao Fiscow' }));
    expect(screen.queryByRole('alertdialog')).toBeNull();
    expect(api.fechar_sem_salvar).not.toHaveBeenCalled();
    pedir();
    fireEvent.click(screen.getByRole('button', { name: 'Fechar sem salvar' }));
    expect(api.fechar_sem_salvar).toHaveBeenCalled();
  });

  it('salva o fluxo da guia ativa daqui mesmo', () => {
    const salvar = vi.fn();
    render(<ConfirmarFechamento pendentes={['Meu fluxo']} ativoPendente="Meu fluxo" onSalvarAtivo={salvar} />);
    pedir();
    fireEvent.click(screen.getByRole('button', { name: 'Salvar fluxo' }));
    expect(salvar).toHaveBeenCalled();
  });
});
