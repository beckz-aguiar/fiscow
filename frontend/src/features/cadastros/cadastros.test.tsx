/** Cadastros SPED (0.3.1, Spec 0018): entrada, competências que faltam, lista, histórico e mudanças. */
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { fiscowApi } from '../../services/api';
import type { CadastroMudanca, CadastrosResumo } from '../../types/fiscow';
import { CadastrosPage } from './CadastrosPage';
import { intervaloCompetencias, mesAno, ncm } from './format';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const VAZIO: CadastrosResumo = {
  arquivos: [],
  cobertura: [],
  competencias: [],
  contagens: { estabelecimentos: 0, participantes: 0, produtos: 0 },
  mudancas: 0,
  mudancas_fiscais: 0,
  divergencias: 0,
  rotulos: { cod_ncm: 'NCM', tipo_item: 'Tipo do item', nome: 'Nome' },
  tipos_item: { '00': 'Mercadoria para revenda', '02': 'Embalagem', '04': 'Produto acabado' },
  campos_fiscais: ['cod_ncm', 'tipo_item'],
  registros_disponiveis: [],
  arquivos_sem_registros: 0,
  consolidacao: null,
};

const arq = (sha: string, cnpj: string, competencia: string) => ({
  sha,
  nome: `${sha}.txt`,
  tipo: 'efd_icms_ipi',
  cnpj,
  nome_empresa: 'EMPRESA FICTICIA',
  uf: 'SP',
  competencia,
  dt_ini: '',
  dt_fin: '',
  retificadora: false,
  importado_em: '2026-12-01T10:00:00',
  vigente: true,
});

const CHEIO: CadastrosResumo = {
  ...VAZIO,
  arquivos: [arq('a', '12345678000195', '2026-01'), arq('b', '12345678000195', '2026-02'), arq('c', '12345678000276', '2026-01')],
  cobertura: [
    { cnpj: '12345678000195', nome: 'MATRIZ FICTICIA', competencia: '2026-01', tipos: ['efd_icms_ipi'] },
    { cnpj: '12345678000195', nome: 'MATRIZ FICTICIA', competencia: '2026-02', tipos: ['efd_icms_ipi'] },
    { cnpj: '12345678000276', nome: 'FILIAL FICTICIA', competencia: '2026-01', tipos: ['efd_icms_ipi'] },
  ],
  competencias: ['2026-01', '2026-02'],
  contagens: { estabelecimentos: 2, participantes: 3, produtos: 2 },
  mudancas: 1,
  mudancas_fiscais: 1,
  divergencias: 1,
};

const MUDANCA: CadastroMudanca = {
  entidade: 'produtos',
  chave: '12345678000195|P002',
  cnpj_estab: '12345678000195',
  rotulo: 'CAIXA DE PAPELAO',
  campo: 'cod_ncm',
  tipo: 'efd_icms_ipi',
  competencia_anterior: '2026-01',
  valor_anterior: '48191000',
  competencia: '2026-02',
  valor_novo: '48192000',
  fiscal: true,
  natureza: 'mudanca',
};

const linhaP002 = {
  _chave: '12345678000195|P002',
  tipo: 'efd_icms_ipi',
  competencia: '2026-02',
  cnpj_estab: '12345678000195',
  cod_item: 'P002',
  descr_item: 'CAIXA DE PAPELAO',
  cod_ncm: '48192000',
  tipo_item: '02',
  unid_inv: 'UN',
  cest: '',
  primeira: '2026-01',
  ultima: '2026-02',
  n_competencias: 2,
  tipos: ['efd_icms_ipi'],
  n_mudancas: 1,
  mudanca_fiscal: true,
};

describe('formatação', () => {
  it('mostra mês/ano, NCM com pontos e os meses do intervalo', () => {
    expect(mesAno('2026-02')).toBe('fev/2026');
    expect(ncm('48192000')).toBe('4819.20.00');
    expect(intervaloCompetencias(['2025-11', '2026-02'])).toEqual(['2025-11', '2025-12', '2026-01', '2026-02']);
  });
});

describe('CadastrosPage', () => {
  it('0.3.8: depois de trazer os arquivos, escolhe os registros encontrados e mostra a tabela única', async () => {
    vi.spyOn(fiscowApi, 'getCadastros').mockResolvedValue(VAZIO);
    const disponiveis: CadastrosResumo = {
      ...CHEIO,
      registros_disponiveis: [
        { registro: '0150', nome: 'Participante', bloco: '0', escrituracoes: ['EFD ICMS/IPI'], arquivos: 3, linhas: 9 },
        { registro: 'C100', nome: 'Nota fiscal', bloco: 'C', escrituracoes: ['EFD ICMS/IPI', 'EFD-Contribuições'], arquivos: 3, linhas: 4 },
        { registro: 'C170', nome: 'Item da nota', bloco: 'C', escrituracoes: ['EFD ICMS/IPI', 'EFD-Contribuições'], arquivos: 3, linhas: 1234 },
        { registro: 'C190', nome: 'Resumo por CST, CFOP e alíquota', bloco: 'C', escrituracoes: ['EFD ICMS/IPI'], arquivos: 3, linhas: 6 },
        { registro: 'G110', nome: 'Crédito do ativo (CIAP)', bloco: 'G', escrituracoes: ['EFD ICMS/IPI'], arquivos: 1, linhas: 1 },
      ],
    };
    const adicionar = vi.spyOn(fiscowApi, 'adicionarCadastros').mockResolvedValue({
      adicionados: ['a.txt'],
      repetidos: [],
      atualizados: [],
      erros: [],
      resumo: disponiveis,
    });
    vi.spyOn(fiscowApi, 'listarCadastros').mockResolvedValue({ total: 0, itens: [] });
    const consolidar = vi.spyOn(fiscowApi, 'consolidarCadastros').mockResolvedValue({
      registros: ['C170', 'C190'],
      bases: [
        { registro: 'C170', nome: 'Item da nota', linhas_origem: 8, linhas: 7, duplicadas: 4, escrituracoes: ['EFD ICMS/IPI'] },
        { registro: 'C190', nome: 'Resumo por CST, CFOP e alíquota', linhas_origem: 6, linhas: 6, duplicadas: 0, escrituracoes: ['EFD ICMS/IPI'] },
      ],
      linhas: 13,
      linhas_origem: 14,
      duplicadas: 4,
      gerado_em: '2026-12-04T10:00:00+00:00',
    });
    const listar = vi.spyOn(fiscowApi, 'listarConsolidado').mockResolvedValue({
      colunas: [
        { nome: 'Base', titulo: 'Base (registro de origem)', tipo: 'texto' },
        { nome: 'VL_ITEM', titulo: 'Valor da operação', tipo: 'dinheiro' },
        { nome: 'C100F_NUM_DOC', titulo: 'Número do documento (C100)', tipo: 'texto' },
      ],
      total: 2,
      itens: [
        { Base: 'C170', VL_ITEM: '1500.00', C100F_NUM_DOC: '000001011' },
        { Base: 'C190', VL_ITEM: '1900.00', C100F_NUM_DOC: '000001011' },
      ],
    });
    render(<CadastrosPage />);
    fireEvent.click(await screen.findByRole('button', { name: /Experimentar com o exemplo/ }));
    expect(adicionar).toHaveBeenCalledWith({ exemplo: true });
    // Depois de trazer os arquivos, abre a escolha com o que eles têm (os da consulta de referência já marcados)
    expect(await screen.findByRole('tab', { name: /Registros consolidados/, selected: true })).toBeTruthy();
    const escolha = screen.getByRole('region', { name: 'Registros encontrados nos arquivos' });
    expect(within(escolha).getByText(/1\.234 linhas em 3 arquivo\(s\) · EFD ICMS\/IPI e EFD-Contribuições/)).toBeTruthy();
    expect(within(escolha).getByRole('group', { name: /Bloco C/ })).toBeTruthy();
    const marcado = (nome: RegExp) => (within(escolha).getByRole('checkbox', { name: nome }) as HTMLInputElement).checked;
    expect(marcado(/C170/)).toBe(true);
    expect(marcado(/G110/)).toBe(true);
    expect(marcado(/C100/)).toBe(false);
    fireEvent.click(within(escolha).getByRole('checkbox', { name: /G110/ }));
    fireEvent.click(within(escolha).getByRole('button', { name: 'Consolidar 2 registros' }));
    await waitFor(() => expect(consolidar).toHaveBeenCalledWith(['C170', 'C190']));
    expect(await screen.findByText(/14 linhas do SPED viraram 13 linhas/)).toBeTruthy();
    expect(screen.getByText(/4 da EFD-Contribuições já estavam na EFD ICMS\/IPI/)).toBeTruthy();
    expect(await screen.findByText('1.500,00')).toBeTruthy();
    expect(screen.getByRole('columnheader', { name: 'C100F_NUM_DOC' })).toBeTruthy();
    expect(listar).toHaveBeenCalledWith('', '', 0, 100, false);
    fireEvent.change(screen.getByRole('combobox', { name: /Base/ }), { target: { value: 'C190' } });
    await waitFor(() => expect(listar).toHaveBeenLastCalledWith('', 'C190', 0, 100, false));
  });

  it('sem arquivos, explica e oferece o exemplo', async () => {
    vi.spyOn(fiscowApi, 'getCadastros').mockResolvedValue(VAZIO);
    const adicionar = vi.spyOn(fiscowApi, 'adicionarCadastros').mockResolvedValue({
      adicionados: ['a.txt'],
      repetidos: [],
      atualizados: [],
      erros: [{ arquivo: 'x.txt', motivo: 'não parece um arquivo SPED' }],
      resumo: CHEIO,
    });
    vi.spyOn(fiscowApi, 'listarCadastros').mockResolvedValue({ total: 0, itens: [] });
    render(<CadastrosPage />);
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Cadastros SPED' })).toBeTruthy());
    expect(screen.getByText(/nunca altera os arquivos/)).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: /Experimentar com o exemplo/ }));
    expect(adicionar).toHaveBeenCalledWith({ exemplo: true });
    await waitFor(() => expect(screen.getByText(/1 arquivo\(s\) juntado/)).toBeTruthy());
    expect(screen.getByText(/não parece um arquivo SPED/)).toBeTruthy();
  });

  it('mostra a competência que falta, o alerta de mudanças e abre o histórico com o campo que mudou', async () => {
    vi.spyOn(fiscowApi, 'getCadastros').mockResolvedValue(CHEIO);
    vi.spyOn(fiscowApi, 'listarCadastros').mockResolvedValue({ total: 1, itens: [linhaP002] });
    vi.spyOn(fiscowApi, 'historicoCadastro').mockResolvedValue({
      versoes: [
        { ...linhaP002, competencia: '2026-01', cod_ncm: '48191000', vigente: true, arquivo: 'a.txt' } as never,
        { ...linhaP002, vigente: true, arquivo: 'b.txt' } as never,
      ],
      mudancas: [MUDANCA],
      alteracoes_0205: [],
    });
    render(<CadastrosPage />);
    const matriz = await screen.findByRole('region', { name: 'Competências por estabelecimento' });
    expect(within(matriz).getByText('falta')).toBeTruthy(); // filial sem fevereiro
    expect(within(matriz).getByText(/1 competência\(s\) faltando/)).toBeTruthy();
    expect(screen.getByText(/1 mudança\(s\) que pesam no imposto/)).toBeTruthy();

    const linha = await screen.findByRole('row', { name: /Abrir o histórico de CAIXA DE PAPELAO/ });
    expect(within(linha).getByText('4819.20.00')).toBeTruthy();
    expect(within(linha).getByText('02 · Embalagem')).toBeTruthy();
    fireEvent.click(linha);
    const painel = await screen.findByRole('dialog', { name: /Histórico de CAIXA DE PAPELAO/ });
    await waitFor(() => expect(within(painel).getAllByText('Mudou:').length).toBe(1));
    expect(within(painel).getAllByText('4819.10.00').length).toBeGreaterThan(0);
  });

  it('a aba Mudanças lista a mudança e a divergência e abre o cadastro', async () => {
    vi.spyOn(fiscowApi, 'getCadastros').mockResolvedValue(CHEIO);
    vi.spyOn(fiscowApi, 'listarCadastros').mockResolvedValue({ total: 0, itens: [] });
    const mud = vi.spyOn(fiscowApi, 'mudancasCadastros').mockResolvedValue({
      total: 2,
      itens: [MUDANCA, { ...MUDANCA, natureza: 'divergencia', competencia_anterior: '2026-01', competencia: '2026-01', valor_novo: '48193000' }],
    });
    const hist = vi.spyOn(fiscowApi, 'historicoCadastro').mockResolvedValue({ versoes: [], mudancas: [], alteracoes_0205: [] });
    render(<CadastrosPage />);
    fireEvent.click(await screen.findByRole('tab', { name: /Mudanças/ }));
    await waitFor(() => expect(screen.getByText('2 encontrada(s)')).toBeTruthy());
    expect(screen.getAllByText('Mudança fiscal').length).toBe(2); // legenda + item
    expect(screen.getByText('Diverge')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Divergências entre escriturações' }));
    await waitFor(() => expect(mud).toHaveBeenLastCalledWith(expect.objectContaining({ natureza: 'divergencia' })));
    fireEvent.click(screen.getAllByRole('button', { name: /CAIXA DE PAPELAO/ })[0]);
    await waitFor(() => expect(hist).toHaveBeenCalledWith('produtos', '12345678000195|P002', false));
  });
});

describe('Enviar para o Data Lake (0.3.4)', () => {
  it('explica as tabelas, envia para a pasta escolhida e lista as consultas prontas', async () => {
    vi.spyOn(fiscowApi, 'getCadastros').mockResolvedValue(CHEIO);
    vi.spyOn(fiscowApi, 'listarCadastros').mockResolvedValue({ total: 0, itens: [] });
    const enviar = vi.spyOn(fiscowApi, 'enviarCadastrosParaLake').mockResolvedValue({
      lake_dir: 'C:/lake',
      tabelas: [
        {
          table_name: 'cadastros_produtos',
          file_path: 'C:/lake/tables/cadastros_produtos.parquet',
          row_count: 8,
          columns: [],
          published_at: '2026-12-01T10:00:00Z',
        },
      ],
      consultas: [{ query_id: 'cadastros_ncm_alterado', titulo: 'Produtos que mudaram de NCM', descricao: 'Antes e depois.', sql: 'SELECT 1' }],
    } as never);
    const abrirLake = vi.fn();
    render(<CadastrosPage lakeDir="C:/lake" onAbrirLake={abrirLake} />);
    fireEvent.click(await screen.findByRole('button', { name: /Enviar para o Data Lake/ }));
    const painel = screen.getByRole('dialog', { name: 'Enviar para o Data Lake' });
    expect(within(painel).getByText('cadastros_mudancas')).toBeTruthy();
    expect(within(painel).getByText(/CPF de participantes sai sempre mascarado/)).toBeTruthy();
    fireEvent.click(within(painel).getByRole('button', { name: 'Enviar para o Data Lake' }));
    await waitFor(() => expect(enviar).toHaveBeenCalledWith('C:/lake'));
    expect(await within(painel).findByText('Produtos que mudaram de NCM')).toBeTruthy();
    expect(within(painel).getByText('8 linha(s)')).toBeTruthy();
    fireEvent.click(within(painel).getByRole('button', { name: 'Abrir o Data Lake' }));
    expect(abrirLake).toHaveBeenCalled();
  });
});
