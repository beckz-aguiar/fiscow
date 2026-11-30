/**
 * Trilhas prontas (Spec 0003, H6): fluxos completos montados em um clique,
 * com uma anotação explicando cada passo para quem está começando.
 */
import type { CompanyProfile, GraphDefinition, NodeDefinition } from '../types/fiscow';

export interface TrailTemplate {
  id: string;
  titulo: string;
  resumo: string;
  paraQuem: string;
  passos: string[];
  /** Ao carregar, abrir o Explorador SPED. */
  abreExploradorSped?: boolean;
  build: (profile: CompanyProfile, defaultGraph?: GraphDefinition) => GraphDefinition;
}

function note(id: string, label: string, text: string, x: number, y: number): NodeDefinition {
  return {
    id,
    type: 'note',
    label,
    descricao_simples: text,
    base_legal: { dispositivo_legal: '' },
    config: {},
    position: { x, y },
  };
}

function withNotes(graph: GraphDefinition, notes: string[]): GraphDefinition {
  const flowNodes = graph.nodes.filter((n) => n.type !== 'note');
  const extra = notes.map((text, idx) => {
    const anchor = flowNodes[idx];
    return note(
      `nota_passo_${idx + 1}`,
      `Passo ${idx + 1}`,
      text,
      anchor ? anchor.position.x - 8 : 60 + idx * 250,
      (anchor ? anchor.position.y : 130) + 110,
    );
  });
  return { ...graph, nodes: [...graph.nodes, ...extra] };
}

export const TRAIL_TEMPLATES: TrailTemplate[] = [
  {
    id: 'conferir_icms',
    titulo: 'Conferir alíquotas de ICMS',
    resumo: 'Confere se o ICMS de cada item das notas bate com a alíquota prevista em lei.',
    paraQuem: 'Quem quer saber se está pagando imposto a mais ou a menos.',
    passos: ['Trazer notas', 'Separar vendas autorizadas', 'Conferir impostos', 'Relatório'],
    build: (_profile, defaultGraph) => {
      if (!defaultGraph) throw new Error('Fluxo de exemplo indisponível.');
      return withNotes(
        { ...defaultGraph, graph_id: `trilha_icms_${Date.now().toString(36)}` },
        [
          'Lê as notas fiscais (XML) e faz um check-up: duplicadas, canceladas e totais que não batem.',
          'Separa só as vendas autorizadas. O que ficar de fora aparece na aba "Excluídos" com o motivo.',
          'Compara o ICMS de cada item com a alíquota da lei e calcula a diferença em reais.',
          'Monta o relatório final, com a base legal de cada conferência.',
        ],
      );
    },
  },
  {
    id: 'notas_canceladas',
    titulo: 'Achar notas canceladas ou fora do escopo',
    resumo: 'Mostra quais notas não deveriam entrar nas apurações (canceladas, denegadas ou remessas).',
    paraQuem: 'Quem precisa limpar o lote antes de qualquer cálculo.',
    passos: ['Trazer notas', 'Separar só as autorizadas', 'Gerar planilha'],
    build: (profile) =>
      withNotes(
        {
          graph_id: `trilha_canceladas_${Date.now().toString(36)}`,
          name: 'Notas canceladas ou fora do escopo',
          description: 'Separa notas não autorizadas e operações que não são venda.',
          company_profile: profile,
          nodes: [
            {
              id: 'notas',
              type: 'ingest_nfe_xml',
              label: 'Notas do período',
              descricao_simples: 'Lê os XMLs e faz o check-up de integridade.',
              base_legal: { dispositivo_legal: 'Ajuste SINIEF nº 07/2005 (NF-e)' },
              config: { source_dir: 'fixtures/nfe' },
              position: { x: 60, y: 130 },
            },
            {
              id: 'somente_autorizadas',
              type: 'audit_filter',
              label: 'Somente notas autorizadas',
              descricao_simples: 'Mantém apenas NF-e autorizadas; as demais vão para a Trilha de Exclusões.',
              base_legal: { dispositivo_legal: 'Ajuste SINIEF nº 07/2005, cláusula 14ª' },
              config: {
                conditions: [
                  {
                    campo: 'status_nfe',
                    operador: 'eq',
                    valor: 'AUTORIZADA',
                    motivo_exclusao: 'NF-e não autorizada (cancelada ou denegada na SEFAZ)',
                  },
                ],
              },
              position: { x: 310, y: 130 },
            },
            {
              id: 'planilha',
              type: 'export_csv',
              label: 'Planilha das notas válidas',
              descricao_simples: 'Gera planilha para conferência.',
              base_legal: { dispositivo_legal: '' },
              config: { filename: 'notas_autorizadas.csv', delimiter: ';' },
              position: { x: 560, y: 130 },
            },
          ],
          edges: [
            { id: 'e1', source: 'notas', target: 'somente_autorizadas' },
            { id: 'e2', source: 'somente_autorizadas', target: 'planilha' },
          ],
        },
        [
          'Troque o exemplo pelos seus XMLs no painel da direita (arraste os arquivos).',
          'Depois de executar, abra a aba "Excluídos" desta caixa: ali estão as notas canceladas, com o motivo.',
          'A planilha sai só com as notas válidas, pronta para o Excel.',
        ],
      ),
  },
  {
    id: 'explorar_sped',
    titulo: 'Explorar meu SPED',
    resumo: 'Abre o arquivo do SPED Fiscal em árvore e resume as notas por tipo de operação (CFOP).',
    paraQuem: 'Quem quer entender o que a empresa declarou ao Fisco.',
    passos: ['Trazer SPED', 'Resumir por CFOP', 'Gerar planilha'],
    abreExploradorSped: true,
    build: (profile) =>
      withNotes(
        {
          graph_id: `trilha_sped_${Date.now().toString(36)}`,
          name: 'Explorar SPED Fiscal',
          description: 'Resumo dos registros C190 (notas por CST/CFOP/alíquota).',
          company_profile: profile,
          nodes: [
            {
              id: 'sped',
              type: 'ingest_sped',
              label: 'SPED Fiscal (resumos C190)',
              descricao_simples: 'Lê o arquivo EFD e entrega os resumos das notas (C190).',
              base_legal: { dispositivo_legal: 'Guia Prático da EFD ICMS/IPI' },
              config: { source_path: 'exemplo', registro: 'C190' },
              position: { x: 60, y: 130 },
            },
            {
              id: 'por_cfop',
              type: 'group_aggregate',
              label: 'Total por CFOP',
              descricao_simples: 'Soma valores por tipo de operação.',
              base_legal: { dispositivo_legal: '' },
              config: { group_by: ['CFOP'] },
              position: { x: 310, y: 130 },
            },
            {
              id: 'planilha_sped',
              type: 'export_csv',
              label: 'Planilha por CFOP',
              descricao_simples: 'Gera planilha com o resumo.',
              base_legal: { dispositivo_legal: '' },
              config: { filename: 'sped_por_cfop.csv', delimiter: ';' },
              position: { x: 560, y: 130 },
            },
          ],
          edges: [
            { id: 'e1', source: 'sped', target: 'por_cfop' },
            { id: 'e2', source: 'por_cfop', target: 'planilha_sped' },
          ],
        },
        [
          'Use o arquivo de exemplo ou envie o seu .txt no painel da direita. O botão "Abrir no Explorador" mostra a árvore completa.',
          'Soma o valor das operações (VL_OPR) e do ICMS por CFOP: 1xxx/2xxx são entradas, 5xxx/6xxx são saídas.',
          'A planilha sai pronta para o Excel.',
        ],
      ),
  },
];
