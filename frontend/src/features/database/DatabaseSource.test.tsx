/** Entrada por banco de dados na área de importação (Spec 0008, H8). */
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { fiscowApi } from '../../services/api';
import type { NodeDefinition } from '../../types/fiscow';
import { convertIngestNode } from '../input/ingest';
import { DatabaseSourcePanel } from './DatabaseSource';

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

describe('banco de dados', () => {
  it('conecta ao SQLite, lista as tabelas e escolhe a primeira', async () => {
    vi.spyOn(fiscowApi, 'inspectSqlite').mockResolvedValue({
      arquivo: 'erp.db',
      tabelas: [{ nome: 'notas', tipo: 'table', linhas: 3, colunas: [{ nome: 'cfop', tipo: 'TEXT' }] }],
    });
    const onChangeConfig = vi.fn();
    const node = { ...convertIngestNode(xmlNode, 'ingest_database'), config: { engine: 'sqlite', db_path: 'C:/erp.db', table: '' } };
    render(<DatabaseSourcePanel node={node} onChangeConfig={onChangeConfig} />);
    fireEvent.click(screen.getByRole('button', { name: 'Conectar' }));
    expect(await screen.findByText(/Conectado a/)).toBeTruthy();
    expect(onChangeConfig).toHaveBeenCalledWith({ table: 'notas' });
    expect(fiscowApi.inspectSqlite).toHaveBeenCalledWith('C:/erp.db');
  });
});
