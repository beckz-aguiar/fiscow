/** Spec 0024: entrada Parquet, várias entradas de uma vez e barra superior em telas menores. */
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { fiscowApi } from '../../services/api';
import type { GraphDefinition, NodeDefinition, ParquetConjunto, ParquetListagem } from '../../types/fiscow';
import { connectionProblem } from '../editor/connections';
import { ModeProvider } from '../mode/ModeContext';
import { ModeToggle } from '../mode/ModeChooser';
import { PrivacyBadge } from '../privacy/PrivacyBadge';
import { faixasDaBarra } from '../../hooks/useLarguraJanela';
import { CowGuide } from '../../components/CowGuide/CowGuide';
import { ParquetSourcePanel, VariasEntradas, tamanho } from './ParquetSource';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const conjunto = (nome: string, extra: Partial<ParquetConjunto> = {}): ParquetConjunto => ({
  nome,
  caminho: `C:/dados/sped/${nome}.parquet`,
  tipo: 'arquivo',
  arquivos: 1,
  linhas: 3,
  bytes: 2048,
  colunas: [
    { nome: 'CFOP', tipo: 'texto' },
    { nome: 'VL_ITEM', tipo: 'decimal' },
  ],
  erro: null,
  ...extra,
});

const LISTAGEM: ParquetListagem = {
  pasta: 'C:/dados/sped',
  entradas: [
    conjunto('0150', { tipo: 'pasta', arquivos: 2, caminho: 'C:/dados/sped/0150' }),
    conjunto('C100'),
    conjunto('C170'),
    conjunto('C190', { erro: "'C190.parquet' não é um arquivo Parquet válido.", linhas: 0, colunas: [] }),
  ],
  total_encontradas: 4,
  limitado: false,
};

describe('Trazer vários de uma vez', () => {
  it('lista as entradas, marca as válidas e cria uma caixa por entrada escolhida', async () => {
    const listar = vi.spyOn(fiscowApi, 'listarParquet').mockResolvedValue(LISTAGEM);
    const onCriar = vi.fn();
    render(<VariasEntradas onFechar={() => {}} onCriar={onCriar} />);
    fireEvent.change(screen.getByLabelText('Caminho da pasta com os Parquets'), { target: { value: 'C:/dados/sped' } });
    fireEvent.click(screen.getByRole('button', { name: 'Ler pasta' }));
    await screen.findByText(/4 entrada\(s\) em/);
    expect(listar).toHaveBeenCalledWith({ pasta: 'C:/dados/sped' });

    const lista = screen.getByRole('region', { name: 'Entradas encontradas' });
    // A ilegível aparece com o motivo, desmarcada e sem poder marcar
    expect(within(lista).getByText(/não é um arquivo Parquet válido/)).toBeTruthy();
    const c190 = within(lista).getByRole('checkbox', { name: 'Trazer C190' }) as HTMLInputElement;
    expect(c190.checked).toBe(false);
    expect(c190.disabled).toBe(true);

    fireEvent.click(within(lista).getByRole('checkbox', { name: 'Trazer C100' }));
    fireEvent.click(screen.getByRole('button', { name: 'Criar 2 caixinhas' }));
    expect(onCriar).toHaveBeenCalledTimes(1);
    expect(onCriar.mock.calls[0][0].map((e: ParquetConjunto) => e.nome)).toEqual(['0150', 'C170']);
  });

  it('avisa quando a pasta não tem Parquets e não deixa criar', async () => {
    vi.spyOn(fiscowApi, 'listarParquet').mockResolvedValue({ ...LISTAGEM, entradas: [], total_encontradas: 0 });
    render(<VariasEntradas onFechar={() => {}} onCriar={() => {}} />);
    fireEvent.change(screen.getByLabelText('Caminho da pasta com os Parquets'), { target: { value: 'C:/vazia' } });
    fireEvent.click(screen.getByRole('button', { name: 'Ler pasta' }));
    expect((await screen.findByRole('alert')).textContent).toMatch(/Nenhum arquivo .parquet/);
    expect((screen.getByRole('button', { name: 'Criar 0 caixinhas' }) as HTMLButtonElement).disabled).toBe(true);
  });
});

describe('Caixa Arquivos Parquet', () => {
  const node: NodeDefinition = {
    id: 'pq1',
    type: 'ingest_parquet',
    label: 'C170',
    descricao_simples: '',
    base_legal: { dispositivo_legal: '' },
    config: { source_path: 'C:/dados/sped/C170.parquet' },
    position: { x: 0, y: 0 },
  };

  it('Conferir mostra linhas, arquivos e colunas', async () => {
    vi.spyOn(fiscowApi, 'inspectParquet').mockResolvedValue(conjunto('C170', { linhas: 12345 }));
    render(<ParquetSourcePanel node={node} onChangeConfig={() => {}} />);
    fireEvent.click(screen.getByRole('button', { name: 'Conferir' }));
    const info = await screen.findByRole('region', { name: 'Conteúdo do Parquet' });
    expect(info.textContent).toContain('12.345');
    expect(within(info).getByText('VL_ITEM')).toBeTruthy();
  });

  it('não recebe ligações de outras ferramentas (é uma entrada)', () => {
    const graph = { nodes: [node, { ...node, id: 'f', type: 'audit_filter' }], edges: [] } as unknown as GraphDefinition;
    expect(connectionProblem(graph, 'f', 'pq1')).toMatch(/entrada de dados/);
  });

  it('tamanho legível', () => {
    expect(tamanho(512)).toBe('512 B');
    expect(tamanho(2048)).toBe('2 KB');
    expect(tamanho(5 * 1024 * 1024)).toBe('5 MB');
  });
});

describe('Telas menores (barra superior e vaquinha)', () => {
  it('faixas de largura', () => {
    expect(faixasDaBarra(1600)).toEqual({ duasFaixas: false, compacto: false, estreito: false });
    expect(faixasDaBarra(1366)).toEqual({ duasFaixas: true, compacto: false, estreito: false });
    expect(faixasDaBarra(1093)).toEqual({ duasFaixas: true, compacto: true, estreito: false });
    expect(faixasDaBarra(800)).toEqual({ duasFaixas: true, compacto: true, estreito: true });
  });

  it('modo com rótulo curto mantém o nome acessível', () => {
    render(
      <ModeProvider>
        <ModeToggle curto />
      </ModeProvider>,
    );
    const ess = screen.getByRole('radio', { name: 'Essencial' });
    expect(ess.textContent).toBe('Ess.');
    expect(screen.getByRole('radio', { name: 'Especialista' }).textContent).toBe('Esp.');
  });

  it('Dados locais só com ícone continua com nome', () => {
    render(<PrivacyBadge compacto revealPersonal={false} onToggleReveal={() => {}} canDelete={false} onDeleteRunData={() => {}} />);
    const botao = screen.getByRole('button', { name: 'Dados locais' });
    expect(botao.textContent).toBe('');
  });

  it('vaquinha proporcional à janela', async () => {
    render(<CowGuide enabled bottomOffsetClass="bottom-4" onDisable={() => {}} onOpenProfile={() => {}} onOpenLake={() => {}} />);
    const img = document.querySelector('img[data-estado="aguardando"]') as HTMLImageElement;
    expect(img.className).toContain('clamp(48px');
    fireEvent.click(screen.getByRole('button', { name: /Vaquinha Guia/ }));
    await waitFor(() => expect(document.querySelector('img[data-estado="ajudando"]')).toBeTruthy());
  });
});
