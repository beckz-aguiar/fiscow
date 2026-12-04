/** Visão Dinheiro (Spec 0017): gráfico, trilha, regra na versão do cálculo e subiu-viu. */
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { fiscowApi } from '../../services/api';
import type { AnaliseLote, RaioXResponse, SankeyLayout, SankeyNo } from '../../types/fiscow';
import { DinheiroView } from './DinheiroView';
import { RaioXEntrada } from './RaioXEntrada';
import { SankeyChart } from './SankeyChart';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const no = (id: string, coluna: number, rotulo: string, valor: string, extra: Partial<SankeyNo> = {}): SankeyNo => ({
  id,
  coluna,
  rotulo,
  tipo: (['grupo', 'composicao', 'tributo', 'situacao'] as const)[coluna],
  valor,
  valor_declarado: valor,
  valor_esperado: valor,
  x: [170, 430, 690, 930][coluna],
  y: 10,
  largura: 12,
  altura: 200,
  situacao: null,
  filtro: null,
  regras: [],
  ...extra,
});

const REGRA = {
  node_id: 'icms_interno_sp',
  pack_id: 'exemplo_revisao_icms',
  rule_id: 'ICMS_SP_INTERNA_18',
  titulo: 'Venda interna em SP — 18%',
  dispositivo_legal: 'RICMS/SP, art. 52, I',
  valor: '160.00',
};

const LAYOUT: SankeyLayout = {
  largura: 1100,
  altura: 560,
  cenario: 'declarado',
  agrupamento: 'operacao',
  nos: [
    no('g:Saídas no estado', 0, 'Saídas no estado', '1000.00', { filtro: { campo: 'operacao', valor: 'Saídas no estado' } }),
    no('c:mercadoria', 1, 'Mercadoria', '1000.00'),
    no('t:icms', 2, 'ICMS', '160.00', { regras: [REGRA] }),
    no('t:sem_tributos', 2, 'Valor sem tributos', '840.00', { y: 230 }),
    no('s:a_menos', 3, 'Imposto a menos', '160.00', { situacao: 'a_menos' }),
  ],
  faixas: [
    { id: 'g->c', origem: 'g:Saídas no estado', destino: 'c:mercadoria', valor: '1000.00', valor_declarado: '1000.00', valor_esperado: '1000.00', x0: 182, y0: 100, x1: 430, y1: 100, espessura: 200, situacao: null, regras: [] },
    { id: 'c->t', origem: 'c:mercadoria', destino: 't:icms', valor: '160.00', valor_declarado: '160.00', valor_esperado: '180.00', x0: 442, y0: 20, x1: 690, y1: 20, espessura: 30, situacao: null, regras: [] },
    { id: 't->s', origem: 't:icms', destino: 's:a_menos', valor: '160.00', valor_declarado: '160.00', valor_esperado: '180.00', x0: 702, y0: 20, x1: 930, y1: 20, espessura: 30, situacao: 'a_menos', regras: [REGRA] },
  ],
  resumo: {
    total: '1000.00',
    tributos_declarados: '160.00',
    tributos_esperados: '180.00',
    a_regularizar: '20.00',
    a_recuperar: '0.00',
    por_situacao: { a_menos: '160.00' },
    itens: 1,
    notas: 1,
    nao_explicado: '0.00',
    informativos: { difal: '0.00', ibs: '0.00', cbs: '0.00' },
  },
};

describe('SankeyChart', () => {
  it('desenha nós acessíveis com ícone e valor, e o clique seleciona', () => {
    const onSelecionar = vi.fn();
    render(<SankeyChart layout={LAYOUT} selecionado={null} onSelecionar={onSelecionar} />);
    const sit = screen.getByRole('button', { name: /▼ Imposto a menos: R\$\s?160,00/ });
    fireEvent.click(sit);
    expect(onSelecionar).toHaveBeenCalledWith(expect.objectContaining({ id: 's:a_menos' }));
    fireEvent.keyDown(screen.getByRole('button', { name: /^ICMS:/ }), { key: 'Enter' });
    expect(onSelecionar).toHaveBeenLastCalledWith(expect.objectContaining({ id: 't:icms' }));
  });

  it('zoom (0.3.1): amplia, reduz, volta a ajustar à tela e aceita Ctrl + roda', () => {
    render(<SankeyChart layout={LAYOUT} selecionado={null} onSelecionar={vi.fn()} />);
    const svg = () => screen.getByTestId('sankey-viewport').querySelector('svg')!;
    const ajustar = screen.getByRole('button', { name: /Ajustar à tela/ });
    expect(ajustar.getAttribute('aria-pressed')).toBe('true');
    // jsdom não mede a área: o ajuste cai no tamanho natural (100%)
    expect(screen.getByText('100%')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Aumentar o zoom' }));
    expect(screen.getByText('125%')).toBeTruthy();
    expect(svg().getAttribute('width')).toBe(String(1100 * 1.25));
    expect(ajustar.getAttribute('aria-pressed')).toBe('false');
    fireEvent.click(screen.getByRole('button', { name: 'Diminuir o zoom' }));
    fireEvent.click(screen.getByRole('button', { name: 'Diminuir o zoom' }));
    expect(screen.getByText('75%')).toBeTruthy();
    fireEvent.wheel(screen.getByTestId('sankey-viewport'), { deltaY: -100, ctrlKey: true });
    expect(screen.getByText('100%')).toBeTruthy();
    fireEvent.click(ajustar);
    expect(ajustar.getAttribute('aria-pressed')).toBe('true');
  });

  it('sem a barra de zoom (Sankey do item), o gráfico só se ajusta', () => {
    render(<SankeyChart layout={LAYOUT} selecionado={null} onSelecionar={vi.fn()} zoom={false} />);
    expect(screen.queryByRole('toolbar', { name: 'Zoom do gráfico' })).toBeNull();
  });
});

describe('DinheiroView', () => {
  it('entra num grupo pela trilha, mostra a regra e abre o painel na versão do cálculo', async () => {
    const getDinheiro = vi.spyOn(fiscowApi, 'getDinheiro').mockResolvedValue(LAYOUT);
    vi.spyOn(fiscowApi, 'getDinheiroItens').mockResolvedValue({ total: 0, itens: [] });
    vi.spyOn(fiscowApi, 'getRegraNaExecucao').mockResolvedValue({
      node_id: 'icms_interno_sp',
      pack_id: 'exemplo_revisao_icms',
      pack_nome: 'Exemplo ICMS',
      versao: '0.2.0',
      aplica_em: 'Notas',
      sha256_execucao: 'x'.repeat(64),
      mudou_depois: true,
      regra: {
        rule_id: 'ICMS_SP_INTERNA_18',
        titulo: 'Venda interna em SP — 18%',
        descricao_simples: 'Teste',
        dispositivo_legal: 'RICMS/SP, art. 52, I',
        vigencia_inicio: '2000-11-30',
        vigencia_fim: null,
        fonte: 'Decreto 45.490/2000',
        condicoes: [],
        aliquota_esperada: 18,
        aliquota_do_campo: null,
        tolerancia_valor: 0.02,
        tributo: null,
        campo_base: null,
        campo_valor: null,
        campo_aliquota: null,
      },
    });
    const onAbrirRegra = vi.fn();
    render(<DinheiroView runId="run_1" onPronto={vi.fn()} onAbrirRegra={onAbrirRegra} onVerNoProcesso={vi.fn()} onAbrirGuia={vi.fn()} />);
    await waitFor(() => expect(screen.getByText('R$ 20,00')).toBeTruthy()); // a regularizar

    fireEvent.click(screen.getByRole('button', { name: /^Saídas no estado:/ }));
    await waitFor(() => expect(getDinheiro).toHaveBeenLastCalledWith('run_1', 'produto', 'declarado', 'operacao:Saídas no estado'));
    expect(screen.getByRole('button', { name: 'Saídas no estado', current: 'page' })).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: /^ICMS:/ }));
    fireEvent.click(await screen.findByRole('button', { name: /^Venda interna em SP — 18% · RICMS/ }));
    expect(screen.getByRole('button', { name: /Ver a etapa de Venda interna em SP — 18% no Processo/ })).toBeTruthy();
    expect(await screen.findByText(/mudou depois desta análise/)).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: /Abrir em Regras tributárias/ }));
    expect(onAbrirRegra).toHaveBeenCalledWith('exemplo_revisao_icms', 'ICMS_SP_INTERNA_18');
  });

  it('sem execução, mostra a entrada para arrastar as notas', () => {
    render(<DinheiroView runId={null} onPronto={vi.fn()} onAbrirRegra={vi.fn()} onVerNoProcesso={vi.fn()} onAbrirGuia={vi.fn()} />);
    expect(screen.getByRole('region', { name: /arrastar as notas/i })).toBeTruthy();
  });
});

const ANALISE: AnaliseLote = {
  notas: 3,
  itens: 5,
  empresas: [{ cnpj: '12345678000195', razao_social: 'EMPRESA FICTICIA', notas: 3, como_emitente: 3, como_destinatario: 0 }],
  empresa_sugerida: '12345678000195',
  motivo_empresa: 'Aparece em todas as notas do lote.',
  crt: '3',
  regime_sugerido: 'nao_cumulativo',
  motivo_regime: 'As notas usam PIS de 1,65%.',
  perguntas: ['regime'],
  respostas_salvas: null,
  conteudo: { xmls: 3, speds: [], ignorados: [] },
  fonte: 'xml',
  conciliacao: false,
};

describe('RaioXEntrada (perguntas didáticas)', () => {
  it('marca a sugestão sem aplicá-la e só gera depois da escolha', async () => {
    vi.spyOn(fiscowApi, 'analisarLote').mockResolvedValue(ANALISE);
    const executar = vi.spyOn(fiscowApi, 'executarRaioX').mockResolvedValue({} as RaioXResponse);
    const onPronto = vi.fn();
    render(<RaioXEntrada onPronto={onPronto} />);
    fireEvent.click(screen.getByRole('button', { name: /usar o exemplo/i }));
    expect(await screen.findByText(/Sugestão: As notas usam PIS de 1,65%/)).toBeTruthy();
    const gerar = screen.getByRole('button', { name: /gerar o gráfico/i });
    expect((gerar as HTMLButtonElement).disabled).toBe(true); // a sugestão não é aplicada sozinha
    fireEvent.click(screen.getByRole('radio', { name: /Lucro Real/ }));
    fireEvent.click(gerar);
    await waitFor(() => expect(executar).toHaveBeenCalledWith('fixtures/raiox', '12345678000195', 'nao_cumulativo', 'EMPRESA FICTICIA'));
    await waitFor(() => expect(onPronto).toHaveBeenCalled());
  });

  it('com as respostas já guardadas, vai direto para o gráfico', async () => {
    vi.spyOn(fiscowApi, 'analisarLote').mockResolvedValue({
      ...ANALISE,
      perguntas: [],
      respostas_salvas: { cnpj: '12345678000195', razao_social: '', regime: 'cumulativo', atualizado_em: '' },
    });
    const executar = vi.spyOn(fiscowApi, 'executarRaioX').mockResolvedValue({} as RaioXResponse);
    render(<RaioXEntrada onPronto={vi.fn()} />);
    fireEvent.click(screen.getByRole('button', { name: /usar o exemplo/i }));
    await waitFor(() => expect(executar).toHaveBeenCalledWith('fixtures/raiox', '12345678000195', 'cumulativo', 'EMPRESA FICTICIA'));
  });
});

describe('Entrega 3 (Spec 0017)', () => {
  it('Comparar divide a faixa em parte comum e o que falta (tracejado)', () => {
    const comparar: SankeyLayout = {
      ...LAYOUT,
      cenario: 'comparar',
      faixas: LAYOUT.faixas.map((f) => (f.id === 't->s' ? { ...f, valor: '180.00', espessura: 36 } : f)),
    };
    const { container } = render(<SankeyChart layout={comparar} selecionado={null} onSelecionar={vi.fn()} />);
    const tracejado = container.querySelector('path[stroke-dasharray]');
    expect(tracejado).toBeTruthy();
    expect(tracejado?.querySelector('title')?.textContent).toMatch(/Falta pela regra: R\$\s?20,00/);
  });

  it('mostra a orientação da situação, abre o campo do Guia e foca a etapa do canvas', async () => {
    const comGuia: SankeyLayout = {
      ...LAYOUT,
      nos: LAYOUT.nos.map((n) =>
        n.id === 't:icms' ? { ...n, campo_guia: { sped: 'efd_icms_ipi', registro: 'C170', campo: 'VL_ICMS' } } : n,
      ),
    };
    vi.spyOn(fiscowApi, 'getDinheiro').mockResolvedValue(comGuia);
    vi.spyOn(fiscowApi, 'getDinheiroItens').mockResolvedValue({ total: 0, itens: [] });
    vi.spyOn(fiscowApi, 'getOrientacoes').mockResolvedValue([
      { situacao: 'a_menos', titulo: 'Imposto destacado a menos: como costuma ser acertado', texto: 'Nota complementar.', fontes: [{ titulo: 'Convênio SINIEF', url: 'https://www.confaz.fazenda.gov.br' }] },
    ]);
    vi.spyOn(fiscowApi, 'getGuiaRegistros').mockResolvedValue([]);
    vi.spyOn(fiscowApi, 'getGuiaRegistro').mockResolvedValue({
      codigo: 'C170', titulo: 'Itens', descricao: '', ocorrencia: '1:N', orientacoes: '', validacao_registro: '', regras: [], campos: [],
    });
    const onAbrirGuia = vi.fn();
    render(
      <DinheiroView runId="run_2" onPronto={vi.fn()} onAbrirRegra={vi.fn()} onVerNoProcesso={vi.fn()} onAbrirGuia={onAbrirGuia} focoNodeId="icms_interno_sp" />,
    );
    // Foco vindo do canvas: o ICMS (conferido pela etapa) já vem selecionado
    expect(await screen.findByRole('region', { name: /Detalhes de ICMS/ })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: /O que é este campo no Guia SPED \(C170 › VL_ICMS\)/ }));
    fireEvent.click(await screen.findByRole('button', { name: /Abrir em Guias SPED/ }));
    expect(onAbrirGuia).toHaveBeenCalledWith('efd_icms_ipi', 'C170', 'VL_ICMS');

    fireEvent.click(screen.getByRole('button', { name: /▼ Imposto a menos:/ }));
    expect(await screen.findByText(/como costuma ser acertado/)).toBeTruthy();
    expect(screen.getByRole('link', { name: 'Convênio SINIEF' })).toBeTruthy();
  });

  it('explica por que o imposto ficou a menos e abre a regra pela base legal', async () => {
    vi.spyOn(fiscowApi, 'getDinheiro').mockResolvedValue(LAYOUT);
    vi.spyOn(fiscowApi, 'getDinheiroItens').mockResolvedValue({ total: 0, itens: [] });
    vi.spyOn(fiscowApi, 'getOrientacoes').mockResolvedValue([]);
    const porque = vi.spyOn(fiscowApi, 'getDinheiroPorque').mockResolvedValue([
      {
        tributo: 'ICMS',
        situacao: 'a_menos',
        regra_id: 'ICMS_SP_INTERNA_18',
        regra_titulo: 'Venda interna em SP — 18%',
        dispositivo_legal: 'RICMS/SP, art. 52, I',
        regra_pack_id: 'exemplo_revisao_icms',
        regra_node_id: 'icms_interno_sp',
        itens: 2,
        base: '2000.00',
        na_nota: '140.00',
        pela_regra: '360.00',
        diferenca: '-220.00',
        aliquotas_na_nota: [7],
        aliquota_da_regra: 18,
        frase: 'Em 2 itens, a nota destacou ICMS de R$ 140,00 e a regra indica R$ 360,00: R$ 220,00 a menos. A nota usou 7% sobre a base de R$ 2.000,00; a regra manda 18%.',
        exemplo: 'Exemplo: NF 10, item 1 (Caneta): R$ 70,00 na nota e R$ 180,00 pela regra, com 7% na nota.',
      },
    ]);
    render(<DinheiroView runId="run_5" onPronto={vi.fn()} onAbrirRegra={vi.fn()} onVerNoProcesso={vi.fn()} onAbrirGuia={vi.fn()} />);
    fireEvent.click(await screen.findByRole('button', { name: /▼ Imposto a menos:/ }));
    const nota = await screen.findByRole('note', { name: 'Por que ficou a mais ou a menos' });
    expect(nota.textContent).toMatch(/Por que é imposto a menos/);
    expect(nota.textContent).toMatch(/A nota usou 7% sobre a base de R\$ 2\.000,00; a regra manda 18%\./);
    expect(nota.textContent).toMatch(/Exemplo: NF 10/);
    expect(porque).toHaveBeenCalledWith('run_5', expect.any(String), expect.any(String));
    expect(screen.getAllByRole('button', { name: /RICMS\/SP, art\. 52, I/ }).length).toBeGreaterThan(0);
  });
});

describe('Sankey do item em "Entender esta linha" (H8)', () => {
  const linha = {
    chave_nfe: '3'.repeat(44),
    n_item: 1,
    tributo: 'ICMS',
    base_calculo: 1000,
    aliquota_esperada: 18,
    valor_esperado: 180,
    valor_destacado: 160,
    diferenca: -20,
    situacao_fiscal: 'DIVERGENTE_A_MENOR',
  };

  it('mostra o caminho do dinheiro do item', async () => {
    const { CalculationView } = await import('../insight/CalculationView');
    const get = vi.spyOn(fiscowApi, 'getDinheiro').mockResolvedValue(LAYOUT);
    render(<CalculationView row={linha} runId="run_3" />);
    expect(await screen.findByRole('figure', { name: /Caminho do dinheiro deste item/ })).toBeTruthy();
    expect(get).toHaveBeenCalledWith('run_3', 'item', 'declarado', `item:${linha.chave_nfe}#1`);
  });

  it('sem gráfico (fluxo sem notas), volta para as barras', async () => {
    const { CalculationView } = await import('../insight/CalculationView');
    vi.spyOn(fiscowApi, 'getDinheiro').mockRejectedValue(new Error('sem notas'));
    render(<CalculationView row={linha} runId="run_4" />);
    await waitFor(() => expect(screen.getByRole('img', { name: /Base de cálculo do item/ })).toBeTruthy());
  });
});
