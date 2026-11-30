/** Configurações do Dossiê (Spec 0008, H9). */
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { fiscowApi } from '../../services/api';
import { DossierSectionsPicker } from './DossierSectionsPicker';

const CATALOGO = [
  { id: 'indicadores', titulo: 'Indicadores principais', descricao: '' },
  { id: 'graficos', titulo: 'Gráficos', descricao: '' },
  { id: 'glossario', titulo: 'Glossário', descricao: '' },
];

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe('Conteúdo do Dossiê', () => {
  it('mostra as seções do backend, todas marcadas quando nunca configurado', async () => {
    vi.spyOn(fiscowApi, 'getDossierSections').mockResolvedValue(CATALOGO);
    const onChange = vi.fn();
    render(<DossierSectionsPicker value={null} onChange={onChange} />);
    const caixas = await screen.findAllByRole('checkbox');
    expect(caixas).toHaveLength(3);
    expect(caixas.every((c) => (c as HTMLInputElement).checked)).toBe(true);

    // Desmarcar "Gráficos" mantém a ordem do catálogo
    fireEvent.click(screen.getByLabelText(/Gráficos/));
    expect(onChange).toHaveBeenLastCalledWith(['indicadores', 'glossario']);
  });

  it('respeita a escolha salva e permite marcar todas', async () => {
    vi.spyOn(fiscowApi, 'getDossierSections').mockResolvedValue(CATALOGO);
    const onChange = vi.fn();
    render(<DossierSectionsPicker value={['glossario']} onChange={onChange} />);
    expect(((await screen.findByLabelText(/Glossário/)) as HTMLInputElement).checked).toBe(true);
    expect((screen.getByLabelText(/Indicadores/) as HTMLInputElement).checked).toBe(false);
    fireEvent.click(screen.getByRole('button', { name: 'Marcar todas' }));
    expect(onChange).toHaveBeenLastCalledWith(['indicadores', 'graficos', 'glossario']);
  });
});
