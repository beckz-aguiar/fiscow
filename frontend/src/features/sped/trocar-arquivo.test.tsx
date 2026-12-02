/** Trocar o arquivo de uma caixinha de entrada sem apagá-la (SPED e XML). Dados fictícios. */
import React, { useState } from 'react';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { NodeConfigPanel } from '../../components/Inspector/NodeConfigPanel';
import { fiscowApi } from '../../services/api';
import type { NodeDefinition, SpedFileSummary, SpedUploadResponse, UploadBatchResponse } from '../../types/fiscow';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const sped = (): NodeDefinition =>
  ({
    id: 'sped_1',
    type: 'ingest_sped',
    label: 'Entradas de março',
    descricao_simples: 'Lê um arquivo SPED.',
    base_legal: { dispositivo_legal: '' },
    config: { source_path: 'uploads/lote_a/antigo.txt', registro: 'C170', sped_kind: 'efd_icms_ipi' },
    position: { x: 0, y: 0 },
  }) as NodeDefinition;

const Painel: React.FC<{
  inicial: NodeDefinition;
  onNode?: (n: NodeDefinition) => void;
  soltos?: { nodeId: string; files: File[]; id: number } | null;
}> = ({ inicial, onNode, soltos = null }) => {
  const [node, setNode] = useState(inicial);
  const [arquivos, setArquivos] = useState(soltos);
  return (
    <NodeConfigPanel
      node={node}
      runId={null}
      graph={null}
      summaries={{}}
      rulePacks={[]}
      hasDossier={false}
      onClose={vi.fn()}
      onUpdateNode={(_id, up) =>
        setNode((prev) => {
          const novo = up(prev);
          onNode?.(novo);
          return novo;
        })
      }
      onOpenDataForNode={vi.fn()}
      onOpenDossier={vi.fn()}
      onOpenSpedExplorer={vi.fn()}
      onOpenRegra={vi.fn()}
      arquivosSoltos={arquivos}
      onArquivosSoltosUsados={() => setArquivos(null)}
    />
  );
};

function mockSped() {
  vi.spyOn(fiscowApi, 'getRegistrosDoLeiaute').mockResolvedValue([{ codigo: 'C170', nome: 'Item da nota', bloco: 'C', nivel: 3 }]);
  vi.spyOn(fiscowApi, 'uploadSped').mockResolvedValue({ source_path: 'uploads/lote_b/novo.txt', arquivo: 'novo.txt', tamanho_bytes: 10 } as SpedUploadResponse);
  vi.spyOn(fiscowApi, 'openSped').mockResolvedValue({ sped: 'efd_icms_ipi', periodo_inicio: '01/04/2026', cnpj: '12345678000195', empresa: 'EMPRESA FICTICIA' } as SpedFileSummary);
}

const txt = (nome: string) => new File(['|0000|'], nome, { type: 'text/plain' });

describe('trocar o arquivo do SPED', () => {
  it('o botão diz "Trocar arquivo" e arrastar no quadro troca, mantendo o nome e o registro', async () => {
    mockSped();
    const onNode = vi.fn();
    render(<Painel inicial={sped()} onNode={onNode} />);
    expect(screen.getByRole('button', { name: /Trocar arquivo/ })).toBeTruthy();
    expect(screen.getByText('antigo.txt')).toBeTruthy();
    fireEvent.drop(screen.getByText(/Arraste outro .txt aqui para trocar/), { dataTransfer: { files: [txt('novo.txt')], types: ['Files'] } });
    await waitFor(() => expect(screen.getByText(/Arquivo trocado: antigo.txt → novo.txt/)).toBeTruthy());
    const ultimo = onNode.mock.calls.at(-1)?.[0] as NodeDefinition;
    expect(ultimo.config.source_path).toBe('uploads/lote_b/novo.txt');
    expect(ultimo.config.registro).toBe('C170');
    expect(ultimo.label).toBe('Entradas de março'); // nome dado pelo usuário fica
  });

  it('arquivo solto sobre a caixinha no canvas também troca', async () => {
    mockSped();
    render(<Painel inicial={sped()} soltos={{ nodeId: 'sped_1', files: [txt('novo.txt')], id: 1 }} />);
    await waitFor(() => expect(screen.getByText(/Arquivo trocado: antigo.txt → novo.txt/)).toBeTruthy());
  });

  it('arquivo que não é .txt é recusado com explicação', async () => {
    mockSped();
    render(<Painel inicial={sped()} soltos={{ nodeId: 'sped_1', files: [new File(['x'], 'nota.xml')], id: 2 }} />);
    expect(await screen.findByText(/solte um arquivo SPED \(.txt\)/)).toBeTruthy();
  });
});

describe('trocar o lote de XML', () => {
  it('com um lote próprio, o botão vira "Trocar XMLs" e a troca é avisada', async () => {
    vi.spyOn(fiscowApi, 'uploadNfeXmls').mockResolvedValue({ batch_id: 'b', source_dir: 'uploads/lote_novo', files_count: 3, files: [] } as UploadBatchResponse);
    vi.spyOn(fiscowApi, 'inspectSourceDir').mockResolvedValue({ exists: true, xml_count: 3, files: [] } as never);
    const xml: NodeDefinition = {
      ...sped(),
      id: 'xml_1',
      type: 'ingest_nfe_xml',
      label: 'Notas',
      config: { source_dir: 'uploads/lote_velho' },
    } as NodeDefinition;
    render(<Painel inicial={xml} soltos={{ nodeId: 'xml_1', files: [new File(['<x/>'], 'a.xml')], id: 3 }} />);
    await waitFor(() => expect(screen.getByText(/Lote trocado: 3 arquivo\(s\) XML/)).toBeTruthy());
  });
});
