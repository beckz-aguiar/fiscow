/** Testes dos componentes da 0.2.0: regras editáveis, dica do glossário em portal e "Entender esta linha". */
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { Term } from '../components/Glossary/Term';
import type { GuiaRegra } from '../types/fiscow';
import { RuleRow } from './guias/RuleRow';
import { canExplainCalculation } from './insight/CalculationView';
import { lineageKey, rowIsExplainable } from './insight/RowInsightPanel';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const regra: GuiaRegra = {
  id: 'guia.C100.VL_DOC.soma',
  tipo: 'soma_filhos',
  registro: 'C100',
  campo: 'VL_DOC',
  valores: [],
  filho: 'C170',
  campo_filho: 'VL_ITEM',
  ignorar_cod_sit: [],
  registro_ref: '',
  campo_ref: '',
  origem: 'guia',
  titulo: 'Valor do documento = soma dos itens',
  explicacao: 'O total da nota deve bater com a soma dos itens.',
  texto_oficial: 'Validação: o valor informado deve corresponder à soma.',
  ativa: true,
  severidade: 'warning',
  tolerancia: 0.01,
  editada: false,
};

describe('<RuleRow> (regras editáveis da aba Guias SPED)', () => {
  it('desliga a regra e troca a severidade', () => {
    const onChange = vi.fn();
    render(<RuleRow rule={regra} saving={false} onChange={onChange} />);
    fireEvent.click(screen.getByRole('switch'));
    expect(onChange).toHaveBeenCalledWith(regra.id, { ativa: false });
    fireEvent.change(screen.getByRole('combobox'), { target: { value: 'error' } });
    expect(onChange).toHaveBeenCalledWith(regra.id, { severidade: 'error' });
  });

  it('aceita tolerância com vírgula e ignora valor inválido', () => {
    const onChange = vi.fn();
    render(<RuleRow rule={regra} saving={false} onChange={onChange} />);
    const input = screen.getByDisplayValue('0,01');
    fireEvent.change(input, { target: { value: '0,5' } });
    fireEvent.blur(input);
    expect(onChange).toHaveBeenCalledWith(regra.id, { tolerancia: 0.5 });
    fireEvent.change(input, { target: { value: 'abc' } });
    fireEvent.blur(input);
    expect(onChange).toHaveBeenCalledTimes(1);
    expect((input as HTMLInputElement).value).toBe('0,01');
  });

  it('mostra o texto oficial do Guia sob demanda e marca regras editadas', () => {
    render(<RuleRow rule={{ ...regra, editada: true }} saving={false} onChange={() => {}} />);
    expect(screen.getByText('editada')).toBeTruthy();
    expect(screen.queryByText(/Validação: o valor/)).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: /texto oficial/i }));
    expect(screen.getByText(/Validação: o valor/)).toBeTruthy();
  });
});

describe('<Term variant="icon">', () => {
  it('abre a dica num portal fora do cabeçalho e fecha com Esc', () => {
    const { container } = render(
      <div style={{ overflow: 'hidden' }}>
        <Term id="cfop" variant="icon">
          CFOP
        </Term>
      </div>,
    );
    fireEvent.focus(screen.getByRole('button', { name: /o que é cfop/i }));
    const tip = screen.getByRole('tooltip');
    expect(container.contains(tip)).toBe(false);
    expect(document.body.contains(tip)).toBe(true);
    fireEvent.keyDown(window, { key: 'Escape' });
    expect(screen.queryByRole('tooltip')).toBeNull();
  });
});

describe('"Entender esta linha"', () => {
  it('reconhece a origem de NF-e e de SPED', () => {
    expect(lineageKey({ chave_nfe: 'abc', n_item: 1 })).toEqual({ chave_nfe: 'abc', n_item: 1 });
    expect(lineageKey({ arquivo: 'a.txt', linha: 7 })).toEqual({ arquivo: 'a.txt', linha: 7 });
    expect(lineageKey({ foo: 1 })).toBeNull();
  });

  it('só oferece o cálculo quando a linha tem conferência', () => {
    const conferida = { base_calculo: 100, aliquota_esperada: 12, valor_esperado: 12, valor_destacado: 18 };
    expect(canExplainCalculation(conferida)).toBe(true);
    expect(canExplainCalculation({ base_calculo: 100 })).toBe(false);
    expect(rowIsExplainable(conferida)).toBe(true);
    expect(rowIsExplainable({ qualquer: 'coisa' })).toBe(false);
  });
});
