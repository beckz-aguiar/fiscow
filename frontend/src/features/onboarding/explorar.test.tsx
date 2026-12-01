/** "Explorar livremente" na tela de início do canvas: começa pela base que a pessoa tem. */
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { TrailCards } from './TrailsModal';

afterEach(cleanup);

describe('Explorar livremente', () => {
  it('aparece na tela de início e começa pela entrada escolhida', () => {
    const explorar = vi.fn();
    render(<TrailCards onPick={vi.fn()} onExplorar={explorar} />);
    expect(screen.getByRole('region', { name: 'Explorar livremente' })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Arquivo SPED' }));
    expect(explorar).toHaveBeenCalledWith('ingest_sped');
    fireEvent.click(screen.getByRole('button', { name: 'Notas fiscais (XML)' }));
    expect(explorar).toHaveBeenLastCalledWith('ingest_nfe_xml');
  });

  it('não aparece na lista de trilhas do menu (sem canvas vazio para começar)', () => {
    render(<TrailCards onPick={vi.fn()} />);
    expect(screen.queryByRole('region', { name: 'Explorar livremente' })).toBeNull();
  });
});
