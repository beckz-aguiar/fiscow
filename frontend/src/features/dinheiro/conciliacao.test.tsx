/** Conciliação XML × SPED e entrada com TXT do SPED (Spec 0019). Dados fictícios. */
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { fiscowApi } from '../../services/api';
import type { AnaliseLote, Conciliacao, NotaConciliada } from '../../types/fiscow';
import { ConciliacaoView } from './ConciliacaoView';
import { DinheiroView } from './DinheiroView';
import { Recebido } from './RaioXEntrada';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const nota = (numero: number, situacao: NotaConciliada['situacao'], extra: Partial<NotaConciliada> = {}): NotaConciliada => ({
  tipo: 'efd_icms_ipi',
  chave_nfe: `352603123456780001955500100000${String(numero).padStart(4, '0')}1000010010`,
  numero_nf: numero,
  data_emissao: '2026-03-06',
  operacao: 'Saída',
  participante: 'CLIENTE FICTICIO',
  situacao,
  situacao_xml: 'AUTORIZADA',
  situacao_sped: 'AUTORIZADA',
  arquivo_sped: 'efd.txt',
  campos_diferentes: [],
  comparacao: [],
  itens_diferentes: 0,
  v_nf_xml: '2000.00',
  v_doc_sped: '2000.00',
  ...extra,
});

const DADOS: Conciliacao = {
  empresa: '12345678000195',
  arquivos: [{ arquivo: 'efd.txt', tipo: 'efd_icms_ipi', cnpj: '12345678000195', competencia: '2026-03', retificadora: false, vigente: true, sha256: 'a'.repeat(64) }],
  periodos: { efd_icms_ipi: { inicio: '2026-03-01', fim: '2026-03-31' } },
  contagens: { efd_icms_ipi: { confere: 1, valores_diferentes: 1, so_no_xml: 1 } },
  fora_do_periodo: { efd_icms_ipi: 2 },
  documentos_sem_chave: { efd_icms_ipi: 0 },
  notas: [
    nota(1001, 'confere'),
    nota(1002, 'valores_diferentes', {
      campos_diferentes: ['ICMS'],
      itens_diferentes: 1,
      comparacao: [
        { campo: 'Total do documento', xml: '2000.00', sped: '2000.00', igual: true },
        { campo: 'ICMS', xml: '215.00', sped: '200.00', igual: false },
      ],
    }),
    nota(1003, 'so_no_xml', { situacao_sped: null, v_doc_sped: null }),
  ],
};

describe('ConciliacaoView', () => {
  it('resume por situação, filtra e mostra o campo e o item que diferem', async () => {
    const itens = vi.spyOn(fiscowApi, 'getConciliacaoItens').mockResolvedValue([
      { n_item: 1, descricao: 'PRODUTO 10', situacao: 'confere', campos_diferentes: [], comparacao: [] },
      {
        n_item: 2,
        descricao: 'PRODUTO 11',
        situacao: 'valores_diferentes',
        campos_diferentes: ['ICMS'],
        comparacao: [{ campo: 'ICMS', xml: '35.00', sped: '20.00', igual: false }],
      },
    ]);
    render(<ConciliacaoView runId="run_1" dados={DADOS} />);
    expect(screen.getByText(/2 nota\(s\) pedem atenção/)).toBeTruthy();
    expect(screen.getByText(/2 nota\(s\) do lote estão fora desse período/)).toBeTruthy();
    // Resumo: nível em texto, não só em cor
    const resumo = screen.getByRole('group', { name: 'Notas por situação' });
    fireEvent.click(within(resumo).getByRole('button', { name: /Só no XML/ }));
    const lista = screen.getByRole('list', { name: 'Notas conciliadas' });
    expect(within(lista).getAllByRole('listitem')).toHaveLength(1);
    expect(within(lista).getByText('NF 1003')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Mostrar todas' }));
    // A primeira da lista é a que pede atenção
    const botoes = within(lista).getAllByRole('button');
    expect(botoes[0].textContent).toContain('NF 1002');
    fireEvent.click(botoes[0]);
    await waitFor(() => expect(itens).toHaveBeenCalledWith('run_1', DADOS.notas[1].chave_nfe, 'efd_icms_ipi'));
    expect(screen.getAllByText('Diferente:').length).toBeGreaterThan(0);
    expect(await screen.findByText('PRODUTO 11')).toBeTruthy();
  });
});

describe('DinheiroView com conciliação', () => {
  it('mostra a alternância só quando a análise tem conciliação', async () => {
    vi.spyOn(fiscowApi, 'getConciliacao').mockResolvedValue(DADOS);
    vi.spyOn(fiscowApi, 'getDinheiro').mockRejectedValue(new Error('sem gráfico neste teste'));
    vi.spyOn(fiscowApi, 'getOrientacoes').mockResolvedValue([]);
    render(<DinheiroView runId="run_1" onPronto={vi.fn()} onAbrirRegra={vi.fn()} onVerNoProcesso={vi.fn()} onAbrirGuia={vi.fn()} />);
    const aba = await screen.findByRole('tab', { name: /Conciliação XML × SPED/ });
    expect(within(aba).getByText('2')).toBeTruthy(); // notas que pedem atenção
    fireEvent.click(aba);
    expect(await screen.findByRole('group', { name: 'Notas por situação' })).toBeTruthy();
  });
});

describe('Recebido', () => {
  it('lista o que chegou e o que foi ignorado', () => {
    const analise = {
      conciliacao: true,
      conteudo: {
        xmls: 5,
        speds: [{ arquivo: 'efd.txt', tipo: 'efd_icms_ipi', cnpj: '12345678000195', nome: 'EMPRESA', uf: 'SP', dt_ini: '2026-03-01', dt_fin: '2026-03-31', competencia: '2026-03', retificadora: false }],
        ignorados: [{ arquivo: 'anotacoes.txt', motivo: 'não é um arquivo SPED (falta o registro 0000)' }],
      },
    } as unknown as AnaliseLote;
    render(<Recebido analise={analise} />);
    expect(screen.getByText(/5 nota\(s\) em XML/)).toBeTruthy();
    expect(screen.getByText(/EFD ICMS\/IPI de 03\/2026/)).toBeTruthy();
    expect(screen.getByText(/vai conferir se cada nota foi escriturada/)).toBeTruthy();
    expect(screen.getByText('anotacoes.txt')).toBeTruthy();
  });
});
