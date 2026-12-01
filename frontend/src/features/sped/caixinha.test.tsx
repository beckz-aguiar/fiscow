/** Caixinha "Trazer arquivo SPED" (0.3.3): nome, cartão e registros conforme o arquivo. Dados fictícios. */
import React, { useState } from 'react';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { NodeConfigPanel } from '../../components/Inspector/NodeConfigPanel';
import { fiscowApi } from '../../services/api';
import type { NodeDefinition, SpedFileSummary } from '../../types/fiscow';
import { ajustarAoArquivo, competenciaDoPeriodo, ehNomeAutomatico, escrituracao, subtituloSped } from './caixinha';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const caixinha = (extra: Partial<NodeDefinition> = {}): NodeDefinition => ({
  id: 'sped_1',
  type: 'ingest_sped',
  label: 'SPED Fiscal 1',
  descricao_simples: 'Lê um arquivo SPED.',
  base_legal: { dispositivo_legal: 'Guia Prático da EFD ICMS/IPI (Portal SPED)' },
  config: { source_path: 'uploads/x/contrib.txt', registro: 'E110' },
  position: { x: 0, y: 0 },
  ...extra,
} as NodeDefinition);

const RESUMO_CONTRIB = { sped: 'efd_contribuicoes', periodo_inicio: '01/03/2026', cnpj: '12345678000195' };

describe('regras da caixinha', () => {
  it('reconhece o nome automático e o nome dado pelo usuário', () => {
    expect(ehNomeAutomatico('SPED Fiscal 3')).toBe(true);
    expect(ehNomeAutomatico('SPED Contribuições 03/2026')).toBe(true);
    expect(ehNomeAutomatico('Entradas da filial RJ')).toBe(false);
  });

  it('ajusta ao arquivo: escrituração, competência, nome e registro que existe nela', () => {
    const n = ajustarAoArquivo(caixinha(), RESUMO_CONTRIB, ['C100', 'C170', 'M200']);
    expect(n.label).toBe('SPED Contribuições 03/2026');
    expect(n.config).toMatchObject({ sped_kind: 'efd_contribuicoes', competencia: '03/2026', registro: 'C170' });
    expect(n.descricao_simples).toContain('EFD-Contribuições');
    expect(n.base_legal.dispositivo_legal).toBe('Guia Prático da EFD-Contribuições (Portal SPED)');
    expect(subtituloSped(n.config)).toBe('EFD-Contribuições · 03/2026 · 0001-95');
  });

  it('nunca troca um nome dado pelo usuário', () => {
    const n = ajustarAoArquivo(caixinha({ label: 'Entradas da filial RJ' }), RESUMO_CONTRIB);
    expect(n.label).toBe('Entradas da filial RJ');
  });

  it('fluxo antigo, sem a escrituração no config, não quebra', () => {
    expect(escrituracao({ source_path: 'uploads/x/arquivo.txt' })).toBeNull();
    expect(subtituloSped({ source_path: 'uploads/x/arquivo.txt' })).toBe('Arquivo SPED');
    expect(escrituracao({ source_path: 'exemplo' })).toBe('efd_icms_ipi');
    expect(competenciaDoPeriodo('01/03/2026')).toBe('03/2026');
    expect(competenciaDoPeriodo('')).toBe('');
  });
});

const Painel: React.FC<{ inicial: NodeDefinition; onNode?: (n: NodeDefinition) => void }> = ({ inicial, onNode }) => {
  const [node, setNode] = useState(inicial);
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
    />
  );
};

describe('painel da caixinha', () => {
  it('o nome da etapa é um campo visível e editável', () => {
    vi.spyOn(fiscowApi, 'getRegistrosDoLeiaute').mockResolvedValue([]);
    const onNode = vi.fn();
    render(<Painel inicial={caixinha({ config: { source_path: 'exemplo', registro: 'C170' } })} onNode={onNode} />);
    const campo = screen.getByLabelText('Nome da etapa') as HTMLInputElement;
    expect(campo.value).toBe('SPED Fiscal 1');
    fireEvent.change(campo, { target: { value: 'Itens de março' } });
    expect(onNode).toHaveBeenLastCalledWith(expect.objectContaining({ label: 'Itens de março' }));
  });

  it('ao usar o arquivo, mostra a escrituração e os registros do leiaute dela', async () => {
    const leiaute = vi.spyOn(fiscowApi, 'getRegistrosDoLeiaute').mockImplementation(async (kind) =>
      kind === 'efd_contribuicoes'
        ? [
            { codigo: 'C170', nome: 'Item da nota', bloco: 'C', nivel: 3 },
            { codigo: 'M200', nome: 'Consolidação do PIS do período', bloco: 'M', nivel: 2 },
          ]
        : [{ codigo: 'E110', nome: 'Apuração do ICMS próprio', bloco: 'E', nivel: 3 }],
    );
    vi.spyOn(fiscowApi, 'openSped').mockResolvedValue({ ...RESUMO_CONTRIB, empresa: 'EMPRESA FICTICIA' } as SpedFileSummary);
    const onNode = vi.fn();
    render(<Painel inicial={caixinha()} onNode={onNode} />);
    // Arquivo ainda não reconhecido (fluxo antigo): lista padrão
    expect(screen.getByRole('option', { name: /E110/ })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Usar exemplo' }));
    await waitFor(() => expect(onNode).toHaveBeenLastCalledWith(expect.objectContaining({ label: 'SPED Contribuições 03/2026' })));
    await waitFor(() => expect(leiaute).toHaveBeenCalledWith('efd_contribuicoes'));
    // Em "Mais usados" e em "Todos os registros"
    expect((await screen.findAllByRole('option', { name: 'M200 — Consolidação do PIS do período' })).length).toBe(2);
    expect(screen.queryByRole('option', { name: /E110/ })).toBeNull();
    expect(screen.getByText('EFD-Contribuições · 03/2026 · 0001-95')).toBeTruthy();
  });
});
