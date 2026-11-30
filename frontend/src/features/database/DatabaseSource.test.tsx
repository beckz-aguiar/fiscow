/** Entrada por banco de dados na área de importação (Spec 0008, H8). */
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { fiscowApi } from '../../services/api';
import type { NodeDefinition } from '../../types/fiscow';
import { DatabaseSourcePanel, SourceSwitch, convertIngestNode } from './DatabaseSource';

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

describe('origem dos dados', () => {
  it('troca entre arquivos e banco mantendo id e posição (as ligações continuam valendo)', () => {
    const banco = convertIngestNode(xmlNode, 'banco');
    expect(banco).toMatchObject({ id: 'entrada', type: 'ingest_database', position: { x: 10, y: 20 } });
    expect(banco.config).toEqual({ engine: 'sqlite', db_path: '', table: '' });
    const volta = convertIngestNode(banco, 'arquivos');
    expect(volta.type).toBe('ingest_nfe_xml');
    expect(volta.config.source_dir).toBe('fixtures/nfe');
  });

  it('o seletor mostra as duas origens', () => {
    const onChange = vi.fn();
    render(<SourceSwitch value="arquivos" onChange={onChange} />);
    expect(screen.getByRole('radio', { name: /arquivos xml/i }).getAttribute('aria-checked')).toBe('true');
    fireEvent.click(screen.getByRole('radio', { name: /banco de dados/i }));
    expect(onChange).toHaveBeenCalledWith('banco');
  });

  it('conecta ao SQLite, lista as tabelas e escolhe a primeira', async () => {
    vi.spyOn(fiscowApi, 'inspectSqlite').mockResolvedValue({
      arquivo: 'erp.db',
      tabelas: [{ nome: 'notas', tipo: 'table', linhas: 3, colunas: [{ nome: 'cfop', tipo: 'TEXT' }] }],
    });
    const onChangeConfig = vi.fn();
    const node = { ...convertIngestNode(xmlNode, 'banco'), config: { engine: 'sqlite', db_path: 'C:/erp.db', table: '' } };
    render(<DatabaseSourcePanel node={node} onChangeConfig={onChangeConfig} />);
    fireEvent.click(screen.getByRole('button', { name: 'Conectar' }));
    expect(await screen.findByText(/Conectado a/)).toBeTruthy();
    expect(onChangeConfig).toHaveBeenCalledWith({ table: 'notas' });
    expect(fiscowApi.inspectSqlite).toHaveBeenCalledWith('C:/erp.db');
  });
});
