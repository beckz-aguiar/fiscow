/** Ferramentas genéricas do Estúdio (Spec 0009): barra, busca, painéis padrão e conferências. */
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { NodePalette } from '../../components/Canvas/NodePalette';
import { NODE_TEXT } from '../../content/labels';
import { fiscowApi } from '../../services/api';
import type { ColumnInfo, NodeDefinition, NodeType } from '../../types/fiscow';
import { ModeProvider } from '../mode/ModeContext';
import { TOOL_CATALOG, TOOL_CATEGORIES } from './catalog';
import { toolIssues } from './completeness';
import { FilterPanel, RankPanel, SelectPanel, descreverLimpeza, familiaDe, mergeSelect, parseLista } from './ToolPanels';
import type { InputColumnsState } from './useInputColumns';

beforeEach(() => window.localStorage.clear());
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const node = (type: NodeType, config: Record<string, unknown>): NodeDefinition => ({
  id: `n_${type}`,
  type,
  label: type,
  descricao_simples: '',
  base_legal: { dispositivo_legal: '' },
  config,
  position: { x: 0, y: 0 },
});

const COLUNAS: ColumnInfo[] = [
  { nome: 'produto', tipo: 'texto' },
  { nome: 'valor', tipo: 'moeda' },
  { nome: 'uf', tipo: 'texto' },
];
const cols = (colunas: ColumnInfo[] | null = COLUNAS): InputColumnsState => ({
  colunas,
  origem: colunas ? 'ultima_execucao' : null,
  loading: false,
  error: null,
  carregar: vi.fn(),
});

const renderPalette = (onAddNode = vi.fn()) => {
  render(
    <ModeProvider initialMode="especialista">
      <NodePalette onAddNode={onAddNode} onToggleDataDrawer={vi.fn()} dataDrawerOpen={false} canDeleteSelected={false} onDeleteSelected={vi.fn()} />
    </ModeProvider>,
  );
  return onAddNode;
};

describe('catálogo de ferramentas', () => {
  it('todo tipo tem textos, categoria existente e nome curto', () => {
    const cats = new Set(TOOL_CATEGORIES.map((c) => c.id));
    for (const t of TOOL_CATALOG) {
      expect(cats.has(t.categoria)).toBe(true);
      expect(NODE_TEXT[t.type]).toBeDefined();
      expect(t.nome.length).toBeLessThanOrEqual(24);
    }
    expect(new Set(TOOL_CATALOG.map((t) => t.chave ?? t.type)).size).toBe(TOOL_CATALOG.length);
  });

  it('nenhuma categoria fica vazia', () => {
    for (const c of TOOL_CATEGORIES) expect(TOOL_CATALOG.some((t) => t.categoria === c.id)).toBe(true);
  });
});

describe('barra Ferramentas', () => {
  it('mostra as categorias e o título Ferramentas (nada de “Caixas”)', () => {
    renderPalette();
    const aside = screen.getByRole('complementary', { name: 'Ferramentas' });
    expect(within(aside).getByText('Ferramentas')).toBeTruthy();
    expect(within(aside).queryByText(/caixas/i)).toBeNull();
    for (const c of TOOL_CATEGORIES) expect(within(aside).getByText(c.nome)).toBeTruthy();
  });

  it('busca “rank” encontra Ranking; limpar restaura a lista', () => {
    renderPalette();
    const busca = screen.getByPlaceholderText('Buscar ferramenta...');
    const total = screen.getAllByRole('button', { name: /^Adicionar ferramenta/ }).length;
    fireEvent.change(busca, { target: { value: 'rank' } });
    const achadas = screen.getAllByRole('button', { name: /^Adicionar ferramenta/ });
    expect(achadas.map((b) => b.getAttribute('aria-label'))).toContain('Adicionar ferramenta: Ranking');
    expect(achadas.length).toBeLessThan(total);
    // categorias sem resultado somem
    expect(screen.queryByText('Entrada de dados')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Limpar a busca' }));
    expect(screen.getAllByRole('button', { name: /^Adicionar ferramenta/ })).toHaveLength(total);
  });

  it('busca ignora acentos e Esc limpa', () => {
    renderPalette();
    const busca = screen.getByPlaceholderText('Buscar ferramenta...');
    fireEvent.change(busca, { target: { value: 'formula' } });
    expect(screen.getByRole('button', { name: 'Adicionar ferramenta: Fórmula' })).toBeTruthy();
    fireEvent.keyDown(busca, { key: 'Escape' });
    expect((busca as HTMLInputElement).value).toBe('');
  });

  it('buscar não adiciona nada ao fluxo; Enter com um único resultado adiciona', () => {
    const onAdd = renderPalette();
    const busca = screen.getByPlaceholderText('Buscar ferramenta...');
    fireEvent.change(busca, { target: { value: 'ordenar' } });
    expect(onAdd).not.toHaveBeenCalled();
    fireEvent.keyDown(busca, { key: 'Enter' });
    expect(onAdd).toHaveBeenCalledWith('sort_rows');
  });

  it('busca sem resultado avisa', () => {
    renderPalette();
    fireEvent.change(screen.getByPlaceholderText('Buscar ferramenta...'), { target: { value: 'xyzw' } });
    expect(screen.getByText(/Nenhuma ferramenta encontrada/)).toBeTruthy();
  });

  it('categoria recolhe e lembra a escolha', () => {
    renderPalette();
    const cab = screen.getByRole('button', { name: /Análise/ });
    fireEvent.click(cab);
    expect(cab.getAttribute('aria-expanded')).toBe('false');
    expect(screen.queryByRole('button', { name: 'Adicionar ferramenta: Ranking' })).toBeNull();
    expect(window.localStorage.getItem('fiscow.ferramentas.v1')).toContain('analise');
  });

  it('no modo Essencial a Consulta SQL não aparece', () => {
    render(
      <ModeProvider initialMode="essencial">
        <NodePalette onAddNode={vi.fn()} onToggleDataDrawer={vi.fn()} dataDrawerOpen={false} canDeleteSelected={false} onDeleteSelected={vi.fn()} />
      </ModeProvider>,
    );
    expect(screen.queryByRole('button', { name: 'Adicionar ferramenta: Consulta SQL' })).toBeNull();
  });
});

describe('configuração incompleta', () => {
  it('aponta o que falta em cada ferramenta nova', () => {
    expect(toolIssues(node('formula', {}))).toHaveLength(1);
    expect(toolIssues(node('formula', { formulas: [{ coluna: 'x', expressao: '1' }] }))).toEqual([]);
    expect(toolIssues(node('rank_rows', { coluna: '', nome_coluna: 'posicao' }))).toEqual(['Escolha a coluna de classificação.']);
    expect(toolIssues(node('sort_rows', { ordenacao: [{ coluna: '' }] }))).toHaveLength(1);
    expect(toolIssues(node('data_cleaning', { operacoes: [] }))).toHaveLength(1);
    expect(toolIssues(node('select_columns', { colunas: [] }))).toHaveLength(1);
    // Agregação no modo clássico continua completa (compatibilidade)
    expect(toolIssues(node('group_aggregate', { group_by: ['cfop'] }))).toEqual([]);
  });
});

describe('auxiliares', () => {
  it('Selecionar colunas mantém a ordem salva e acrescenta as novas ao fim', () => {
    const salvas = [{ nome: 'uf', manter: true, renomear: 'estado', tipo: '' }];
    expect(mergeSelect(salvas, COLUNAS).map((c) => c.nome)).toEqual(['uf', 'produto', 'valor']);
    expect(mergeSelect(salvas, COLUNAS)[0].renomear).toBe('estado');
  });

  it('lista do filtro aceita vírgula ou ponto e vírgula (para decimais)', () => {
    expect(parseLista('5102, 6102')).toEqual(['5102', '6102']);
    expect(parseLista('1,5; 2,5')).toEqual(['1,5', '2,5']);
  });

  it('família de operadores segue o tipo da coluna', () => {
    expect(familiaDe('moeda')).toBe('numero');
    expect(familiaDe('data')).toBe('data');
    expect(familiaDe('texto')).toBe('texto');
  });

  it('limpeza descreve em linguagem simples o que fará', () => {
    expect(descreverLimpeza({ tipo: 'caixa', modo: 'maiusculas', colunas: ['uf'] })).toBe('Escrever EM MAIÚSCULAS: uf.');
    expect(descreverLimpeza({ tipo: 'remover_duplicadas', colunas: [] })).toMatch(/todas as colunas/);
  });
});

describe('padrão de configuração (Aplicar / Cancelar)', () => {
  const withMode = (ui: React.ReactElement) => render(<ModeProvider initialMode="especialista">{ui}</ModeProvider>);

  it('nada muda até Aplicar; Cancelar volta ao salvo', async () => {
    const validate = vi.spyOn(fiscowApi, 'validateTool').mockResolvedValue({ erros: [] });
    const onApply = vi.fn();
    const n = node('rank_rows', { coluna: '', direcao: 'desc', nome_coluna: 'posicao', grupos: [], empate: 'competicao' });
    withMode(<RankPanel node={n} columns={cols()} onApply={onApply} />);
    fireEvent.change(screen.getByLabelText('Coluna de classificação'), { target: { value: 'valor' } });
    expect(screen.getByText('Alterações não aplicadas')).toBeTruthy();
    expect(onApply).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Cancelar' }));
    expect((screen.getByLabelText('Coluna de classificação') as HTMLSelectElement).value).toBe('');

    fireEvent.change(screen.getByLabelText('Coluna de classificação'), { target: { value: 'valor' } });
    fireEvent.click(screen.getByLabelText(/Densa/));
    fireEvent.click(screen.getByRole('button', { name: 'Aplicar' }));
    await waitFor(() => expect(onApply).toHaveBeenCalledTimes(1));
    expect(onApply.mock.calls[0][0]).toMatchObject({ coluna: 'valor', empate: 'densa' });
    expect(validate).toHaveBeenCalledWith('rank_rows', expect.objectContaining({ coluna: 'valor' }), COLUNAS);
  });

  it('erro de validação mostra a mensagem e não perde a configuração válida', async () => {
    vi.spyOn(fiscowApi, 'validateTool').mockResolvedValue({ erros: ["A coluna 'x' não existe."] });
    const onApply = vi.fn();
    withMode(<RankPanel node={node('rank_rows', { coluna: 'valor', nome_coluna: 'posicao' })} columns={cols()} onApply={onApply} />);
    fireEvent.change(screen.getByLabelText('Nome da coluna de posição'), { target: { value: 'pos' } });
    fireEvent.click(screen.getByRole('button', { name: 'Aplicar' }));
    expect(await screen.findByText("A coluna 'x' não existe.")).toBeTruthy();
    expect(screen.getByText(/configuração anterior continua valendo/)).toBeTruthy();
    expect(onApply).not.toHaveBeenCalled();
  });

  it('campo obrigatório vazio bloqueia Aplicar sem chamar o servidor', async () => {
    const validate = vi.spyOn(fiscowApi, 'validateTool');
    withMode(<RankPanel node={node('rank_rows', { coluna: 'valor', nome_coluna: 'posicao' })} columns={cols()} onApply={vi.fn()} />);
    fireEvent.change(screen.getByLabelText('Nome da coluna de posição'), { target: { value: '' } });
    fireEvent.click(screen.getByRole('button', { name: 'Aplicar' }));
    expect(await screen.findByText('Informe o nome da coluna de posição.')).toBeTruthy();
    expect(validate).not.toHaveBeenCalled();
  });

  it('Filtro: E/OU e operadores conforme o tipo da coluna', async () => {
    vi.spyOn(fiscowApi, 'validateTool').mockResolvedValue({ erros: [] });
    const onApply = vi.fn();
    const n = node('audit_filter', { conditions: [{ campo: 'valor', operador: 'gt', valor: '100' }] });
    withMode(<FilterPanel node={n} columns={cols()} onApply={onApply} sugestoes={[]} />);
    const ops = Array.from((screen.getByLabelText('Operador da condição 1') as HTMLSelectElement).options).map((o) => o.value);
    expect(ops).toContain('gt');
    expect(ops).not.toContain('contains'); // “contém texto” não vale para R$
    fireEvent.change(screen.getByLabelText('Coluna da condição 1'), { target: { value: 'uf' } });
    const opsTexto = Array.from((screen.getByLabelText('Operador da condição 1') as HTMLSelectElement).options).map((o) => o.value);
    expect(opsTexto).toContain('contains');
    fireEvent.click(screen.getByRole('radio', { name: 'OU' }));
    fireEvent.click(screen.getByRole('button', { name: 'Aplicar' }));
    await waitFor(() => expect(onApply).toHaveBeenCalled());
    expect(onApply.mock.calls[0][0]).toMatchObject({ logica: 'ou' });
  });

  it('Selecionar colunas: busca, desmarcar e renomear', async () => {
    vi.spyOn(fiscowApi, 'validateTool').mockResolvedValue({ erros: [] });
    const onApply = vi.fn();
    withMode(<SelectPanel node={node('select_columns', {})} columns={cols()} onApply={onApply} />);
    fireEvent.change(screen.getByLabelText('Buscar coluna'), { target: { value: 'val' } });
    expect(screen.queryByLabelText('Manter produto')).toBeNull();
    fireEvent.change(screen.getByLabelText('Buscar coluna'), { target: { value: '' } });
    fireEvent.click(screen.getByLabelText('Manter produto'));
    fireEvent.change(screen.getByLabelText('Renomear uf'), { target: { value: 'estado' } });
    fireEvent.click(screen.getByRole('button', { name: 'Aplicar' }));
    await waitFor(() => expect(onApply).toHaveBeenCalled());
    const cfg = onApply.mock.calls[0][0] as { colunas: { nome: string; manter: boolean; renomear: string }[] };
    expect(cfg.colunas.find((c) => c.nome === 'produto')?.manter).toBe(false);
    expect(cfg.colunas.find((c) => c.nome === 'uf')?.renomear).toBe('estado');
  });

  it('sem colunas carregadas oferece Carregar colunas', () => {
    const state = cols(null);
    withMode(<RankPanel node={node('rank_rows', {})} columns={state} onApply={vi.fn()} />);
    fireEvent.click(screen.getByRole('button', { name: /Carregar colunas/ }));
    expect(state.carregar).toHaveBeenCalled();
  });
});
