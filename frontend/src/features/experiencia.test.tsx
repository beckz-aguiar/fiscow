/** Spec 0025: uma experiência só, sem os modos, mantendo o didático e o técnico juntos. */
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import type { SpedRecordDetail } from '../types/fiscow';
import { SpedRecordSheet } from './sped/SpedRecordSheet';
import { PASSOS_GUIA } from './tour/GuiaPassoAPasso';

afterEach(cleanup);

// Registro fictício
const registro: SpedRecordDetail = {
  alertas: [],
  bloco: 'C',
  caminho: [],
  campos: [
    {
      posicao: 2,
      nome: 'IND_OPER',
      titulo: 'Tipo de operação',
      explicacao: 'Se a nota é de entrada ou de saída.',
      significado: 'Saída',
      valor_bruto: '1',
      valor_formatado: 'Saída',
      pessoal: false,
    },
  ],
  descricao: 'Documento fiscal',
  linha: 12,
  linha_bruta: '|C100|1|0|P001|55|00|001|123||',
  mapeado: true,
  nivel: 2,
  nome: 'Nota fiscal',
  reg: 'C100',
  sped_id: 'x',
};

describe('uma experiência só (Spec 0025)', () => {
  it('a ficha do SPED mostra a explicação e o código juntos, e a linha original recolhida', () => {
    render(<SpedRecordSheet record={registro} loading={false} onNavigate={() => {}} />);
    expect(screen.getByText('Se a nota é de entrada ou de saída.')).toBeTruthy();
    expect(screen.getByText('2. IND_OPER')).toBeTruthy();
    expect(screen.getByText('código 1')).toBeTruthy();
    const resumo = screen.getByText('Linha original do arquivo');
    fireEvent.click(resumo);
    expect(screen.getByText('|C100|1|0|P001|55|00|001|123||')).toBeTruthy();
  });

  it('o guia passo a passo não tem mais o passo do modo', () => {
    expect(PASSOS_GUIA.some((p) => (p.alvo ?? '').includes('modo'))).toBe(false);
  });
});
