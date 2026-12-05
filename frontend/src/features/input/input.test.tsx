/** Caixa "Input" (Spec 0024): uma entrada só na barra; a origem é escolhida no painel. */
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { NodePalette } from '../../components/Canvas/NodePalette';
import { fiscowApi } from '../../services/api';
import type { NodeDefinition } from '../../types/fiscow';
import { connectionProblem } from '../editor/connections';
import { ModeProvider } from '../mode/ModeContext';
import { CsvSourcePanel, OrigemSwitch } from './InputSource';
import { ORIGENS, convertIngestNode, ingestTemplate } from './ingest';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const xmlNode: NodeDefinition = {
  id: 'entrada',
  type: 'ingest_nfe_xml',
  label: 'Importar XML 1',
  descricao_simples: '',
  base_legal: { dispositivo_legal: 'Ajuste SINIEF nº 07/2005 (NF-e)' },
  config: { source_dir: 'uploads/lote_x' },
  position: { x: 10, y: 20 },
};

describe('barra Ferramentas', () => {
  it('Entrada de dados tem só "Input", que cria a caixa de entrada', () => {
    const onAddNode = vi.fn();
    render(
      <ModeProvider>
        <NodePalette
          onAddNode={onAddNode}
          onToggleDataDrawer={() => {}}
          dataDrawerOpen={false}
          onDeleteSelected={() => {}}
          canDeleteSelected={false}
        />
      </ModeProvider>,
    );
    expect(screen.getByRole('button', { name: 'Adicionar ferramenta: Input' })).toBeTruthy();
    for (const nome of ['Notas fiscais (XML)', 'Arquivo SPED', 'Banco de dados', 'Arquivos Parquet', 'Arquivos CSV']) {
      expect(screen.queryByRole('button', { name: `Adicionar ferramenta: ${nome}` })).toBeNull();
    }
    fireEvent.click(screen.getByRole('button', { name: 'Adicionar ferramenta: Input' }));
    expect(onAddNode).toHaveBeenCalledWith('ingest_nfe_xml');
  });

  it('a busca acha o Input por "csv" ou "parquet"', () => {
    render(
      <ModeProvider>
        <NodePalette
          onAddNode={() => {}}
          onToggleDataDrawer={() => {}}
          dataDrawerOpen={false}
          onDeleteSelected={() => {}}
          canDeleteSelected={false}
        />
      </ModeProvider>,
    );
    fireEvent.change(screen.getByPlaceholderText(/Buscar ferramenta/), {
      target: { value: 'csv' },
    });
    expect(screen.getByRole('button', { name: 'Adicionar ferramenta: Input' })).toBeTruthy();
  });
});

describe('origem dos dados', () => {
  it('o seletor mostra as cinco origens e troca', () => {
    const onChange = vi.fn();
    render(<OrigemSwitch value="ingest_nfe_xml" onChange={onChange} />);
    const grupo = screen.getByRole('radiogroup', { name: 'Origem dos dados' });
    expect(
      within(grupo)
        .getAllByRole('radio')
        .map((r) => r.textContent),
    ).toEqual(ORIGENS.map((o) => o.rotulo));
    expect(screen.getByRole('radio', { name: 'XML (NF-e)' }).getAttribute('aria-checked')).toBe('true');
    fireEvent.click(screen.getByRole('radio', { name: 'CSV' }));
    expect(onChange).toHaveBeenCalledWith('ingest_csv');
  });

  it('trocar a origem mantém id e posição (as ligações continuam valendo)', () => {
    const csv = convertIngestNode(xmlNode, 'ingest_csv');
    expect(csv).toMatchObject({
      id: 'entrada',
      type: 'ingest_csv',
      label: 'CSV',
      position: { x: 10, y: 20 },
    });
    expect(csv.config).toEqual({
      source_path: '',
      separador: 'auto',
      codificacao: 'auto',
    });
    const sped = convertIngestNode(csv, 'ingest_sped');
    expect(sped.config.registro).toBe('C170');
    expect(convertIngestNode(sped, 'ingest_nfe_xml').config.source_dir).toBe('fixtures/nfe');
    expect(ingestTemplate('ingest_database', 3).label).toBe('Banco de dados 3');
  });

  it('CSV não recebe ligações (é uma entrada)', () => {
    const csv = convertIngestNode(xmlNode, 'ingest_csv');
    const graph = {
      nodes: [csv, { ...xmlNode, id: 'f', type: 'audit_filter' }],
      edges: [],
    } as never;
    expect(connectionProblem(graph, 'f', 'entrada')).toMatch(/entrada de dados/);
  });
});

describe('painel CSV', () => {
  it('Conferir mostra linhas, separador, codificação e colunas', async () => {
    const inspect = vi.spyOn(fiscowApi, 'inspectCsv').mockResolvedValue({
      nome: 'vendas',
      caminho: 'C:/dados/vendas.csv',
      tipo: 'arquivo',
      arquivos: 1,
      linhas: 1234,
      bytes: 4096,
      separador: 'ponto e vírgula (;)',
      codificacao: 'UTF-8',
      colunas: ['CNPJ', 'CFOP'],
    });
    const node = {
      ...convertIngestNode(xmlNode, 'ingest_csv'),
      config: {
        source_path: 'C:/dados/vendas.csv',
        separador: ';',
        codificacao: 'auto',
      },
    };
    render(<CsvSourcePanel node={node} onChangeConfig={() => {}} />);
    fireEvent.click(screen.getByRole('button', { name: 'Conferir' }));
    const info = await screen.findByRole('region', { name: 'Conteúdo do CSV' });
    expect(info.textContent).toContain('1.234');
    expect(info.textContent).toContain('ponto e vírgula (;)');
    expect(within(info).getByText('CFOP')).toBeTruthy();
    expect(inspect).toHaveBeenCalledWith('C:/dados/vendas.csv', ';', 'auto');
  });

  it('trocar o separador grava na configuração', () => {
    const onChangeConfig = vi.fn();
    render(<CsvSourcePanel node={convertIngestNode(xmlNode, 'ingest_csv')} onChangeConfig={onChangeConfig} />);
    fireEvent.change(screen.getByLabelText('Separador'), {
      target: { value: ',' },
    });
    expect(onChangeConfig).toHaveBeenCalledWith({ separador: ',' });
  });
});
