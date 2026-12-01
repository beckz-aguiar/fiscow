/** Abas separadas e endereço da regra (Spec 0017, H7 e H5). Dados fictícios. */
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { fiscowApi } from '../../services/api';
import type { LegalRulePack } from '../../types/fiscow';
import { GuiasPage } from '../guias/GuiasPage';
import { COBERTURA } from './CoberturaView';
import { RegrasTributariasPage } from './RegrasTributariasPage';

const regra = (rule_id: string, titulo: string) => ({
  rule_id,
  titulo,
  descricao_simples: 'Teste',
  dispositivo_legal: 'Lei de teste, art. 1º',
  vigencia_inicio: '2020-01-01',
  vigencia_fim: null,
  fonte: 'Diário oficial de teste',
  condicoes: [],
  aliquota_esperada: 18,
  aliquota_do_campo: null,
  deduzir_campo: null,
  tolerancia_valor: 0.02,
  tributo: null,
  campo_base: null,
  campo_valor: null,
  campo_aliquota: null,
});

const pack = (pack_id: string, nome: string, regras: ReturnType<typeof regra>[]): LegalRulePack => ({
  pack_id,
  nome,
  versao: '1.0.0',
  tributo: 'ICMS',
  descricao: 'Pacote de teste',
  campo_base: 'v_bc_icms',
  campo_valor: 'v_icms',
  campo_aliquota: 'p_icms',
  aplica_em: 'Notas fiscais (XML NF-e)',
  regras,
  editado_em: null,
  origem: 'padrao',
});

const PACKS = [
  pack('pacote_a', 'Pacote A', [regra('A1', 'Regra A1')]),
  pack('pacote_b', 'Pacote B', [regra('B1', 'Regra B1'), regra('B2', 'Regra B2 alvo')]),
];

beforeEach(() => {
  vi.spyOn(fiscowApi, 'getRulePacks').mockResolvedValue(PACKS);
  Element.prototype.scrollIntoView = vi.fn();
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe('Regras tributárias (Spec 0017)', () => {
  it('abre direto no pacote e destaca a regra do endereço', async () => {
    render(<RegrasTributariasPage focus={{ packId: 'pacote_b', ruleId: 'B2' }} />);
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Pacote B' })).toBeTruthy());
    const alvo = document.getElementById('regra-B2');
    expect(alvo).toBeTruthy();
    await waitFor(() => expect(alvo?.className).toContain('ring-2'));
    expect(document.getElementById('regra-B1')?.className).not.toContain('ring-2');
  });

  it('sem foco, abre o primeiro pacote; pacote inexistente também cai no primeiro', async () => {
    render(<RegrasTributariasPage focus={{ packId: 'nao_existe' }} />);
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Pacote A' })).toBeTruthy());
  });

  it('explica a diferença para os Guias SPED e oferece a Reforma Tributária', () => {
    render(<RegrasTributariasPage />);
    expect(screen.getByText(/quanto o imposto deveria ser/i)).toBeTruthy();
    expect(screen.getByRole('button', { name: /reforma tributária/i })).toBeTruthy();
  });
});

describe('O que o Fiscow confere (0.3.1, Spec 0018)', () => {
  it('abre na matriz de cobertura, com nível em texto e não só em cor', () => {
    render(<RegrasTributariasPage />);
    expect(screen.getByRole('heading', { name: 'O que o Fiscow confere' })).toBeTruthy();
    const tributos = screen.getAllByRole('rowheader').map((th) => th.textContent);
    for (const t of ['ICMS', 'ICMS-ST', 'IPI', 'PIS', 'COFINS', 'ISS', 'DIFAL']) expect(tributos).toContain(t);
    expect(screen.getAllByText('Ainda não confere').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Cálculo da nota').length).toBeGreaterThan(0);
  });

  it('o pacote citado abre a regra em Alíquotas e conferências', async () => {
    render(<RegrasTributariasPage />);
    screen.getAllByRole('button', { name: 'icms_interno_uf' })[0].click();
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Pacote A' })).toBeTruthy());
  });

  it('toda linha diz o que ainda falta', () => {
    for (const l of COBERTURA) expect(l.falta.length).toBeGreaterThan(10);
  });
});

describe('Guias SPED sem alíquotas (Spec 0017, H7)', () => {
  it('não tem mais as seções de alíquotas nem de Reforma', () => {
    vi.spyOn(fiscowApi, 'getGuias').mockResolvedValue([]);
    render(<GuiasPage />);
    expect(screen.queryByRole('button', { name: /alíquotas e conferências/i })).toBeNull();
    expect(screen.queryByRole('button', { name: /reforma tributária/i })).toBeNull();
    expect(screen.getByRole('button', { name: /registros e campos/i })).toBeTruthy();
  });
});

describe('endereço de campo do Guia SPED (Spec 0017, H7.5)', () => {
  it('abre o registro e destaca o campo exato', async () => {
    vi.spyOn(fiscowApi, 'getGuias').mockResolvedValue([]);
    vi.spyOn(fiscowApi, 'getGuiaRegistros').mockResolvedValue([
      { bloco: 'C', campos: 3, codigo: 'C170', nivel: 3, regras: 0, titulo: 'Itens do documento' },
    ]);
    const campo = (posicao: number, nome: string) => ({
      posicao,
      nome,
      descricao: `Campo ${nome}`,
      grupo: '',
      regras_texto: '',
    });
    vi.spyOn(fiscowApi, 'getGuiaRegistro').mockResolvedValue({
      codigo: 'C170',
      titulo: 'Itens do documento',
      descricao: 'Itens',
      ocorrencia: '1:N',
      orientacoes: '',
      validacao_registro: '',
      regras: [],
      campos: [campo(1, 'REG'), campo(13, 'VL_BC_ICMS'), campo(15, 'VL_ICMS')],
    });
    render(<GuiasPage focus={{ sped: 'efd_icms_ipi', registro: 'C170', campo: 'VL_BC_ICMS' }} />);
    await waitFor(() => expect(document.getElementById('campo-VL_BC_ICMS')).toBeTruthy());
    expect(document.getElementById('campo-VL_BC_ICMS')?.getAttribute('aria-current')).toBe('true');
    expect(document.getElementById('campo-VL_ICMS')?.getAttribute('aria-current')).toBeNull();
  });
});
