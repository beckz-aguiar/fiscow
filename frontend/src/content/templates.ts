/**
 * Trilhas prontas (Spec 0003, H6): fluxos completos montados em um clique,
 * com uma anotação explicando cada passo para quem está começando.
 */
import type { CompanyProfile, GraphDefinition, NodeDefinition } from '../types/fiscow';
import { GRAPH_SCHEMA_VERSION } from '../features/editor/connections';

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
    const x = anchor ? anchor.position.x - 8 : 60 + idx * 250;
    const y = (anchor ? anchor.position.y : 130) + 110;
    // Se outra caixa ocupa o espaço logo abaixo, a nota vai para cima da caixa
    const blocked = flowNodes.some(
      (n) => n !== anchor && Math.abs(n.position.x - x) < 200 && n.position.y > y - 40 && n.position.y < y + 150,
    );
    return note(`nota_passo_${idx + 1}`, `Passo ${idx + 1}`, text, x, blocked && anchor ? anchor.position.y - 130 : y);
  });
  return { ...graph, nodes: [...graph.nodes, ...extra] };
}

export const TRAIL_TEMPLATES: TrailTemplate[] = [
  {
    id: 'conferir_icms',
    titulo: 'Conferir alíquotas de ICMS',
    resumo: 'Confere se o ICMS de cada item das notas bate com a alíquota prevista em lei.',
    paraQuem: 'Quem quer saber se está pagando imposto a mais ou a menos.',
    passos: ['Trazer notas', 'Separar vendas autorizadas', 'Conferir impostos', 'Dossiê', 'Tabela tratada'],
    build: (_profile, defaultGraph) => {
      if (!defaultGraph) throw new Error('Fluxo de exemplo indisponível.');
      return withNotes(
        { ...defaultGraph, graph_id: `trilha_icms_${Date.now().toString(36)}` },
        [
          'Lê as notas fiscais (XML) e faz um check-up: duplicadas, canceladas e totais que não batem.',
          'Separa só as vendas autorizadas. O que ficar de fora aparece na aba "Excluídos" com o motivo.',
          'Compara o ICMS de cada item com a alíquota da lei e calcula a diferença em reais.',
          'Monta o Dossiê: a rota de tratamento, a base legal de cada conferência e um glossário.',
          'Salva o resultado como tabela tratada no Data Lake, com a rota de tratamento ao lado.',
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
          schema_version: GRAPH_SCHEMA_VERSION,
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
          'Depois de executar, abra a aba "Excluídos" desta ferramenta: ali estão as notas canceladas, com o motivo.',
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
          schema_version: GRAPH_SCHEMA_VERSION,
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
  {
    id: 'conferir_pis_cofins',
    titulo: 'Conferir PIS e COFINS no SPED Contribuições',
    resumo: 'Confere as alíquotas básicas de PIS (1,65%) e COFINS (7,6%) de cada item da EFD-Contribuições.',
    paraQuem: 'Empresas do Lucro Real que querem revisar o PIS e a COFINS declarados.',
    passos: ['Trazer SPED Contribuições', 'Conferir PIS', 'Conferir COFINS', 'Tabela tratada'],
    build: (profile) =>
      withNotes(
        {
          schema_version: GRAPH_SCHEMA_VERSION,
          graph_id: `trilha_pis_cofins_${Date.now().toString(36)}`,
          name: 'Conferir PIS e COFINS (EFD-Contribuições)',
          description: 'Confere os itens C170 contra as alíquotas básicas do regime não cumulativo.',
          company_profile: profile,
          nodes: [
            {
              id: 'sped_contrib',
              type: 'ingest_sped',
              label: 'SPED Contribuições (itens C170)',
              descricao_simples: 'Lê a EFD-Contribuições e entrega os itens das notas (C170).',
              base_legal: { dispositivo_legal: 'Guia Prático da EFD-Contribuições' },
              config: { source_path: 'exemplo_contribuicoes', registro: 'C170' },
              position: { x: 60, y: 130 },
            },
            {
              id: 'conferir_pis',
              type: 'legal_rule_apply',
              label: 'Conferir PIS (1,65%)',
              descricao_simples: 'Compara o PIS de cada item com a alíquota básica.',
              base_legal: { dispositivo_legal: 'Lei nº 10.637/2002, art. 2º' },
              config: { rule_pack: 'pis_nao_cumulativo' },
              position: { x: 330, y: 130 },
            },
            {
              id: 'conferir_cofins',
              type: 'legal_rule_apply',
              label: 'Conferir COFINS (7,6%)',
              descricao_simples: 'Compara a COFINS de cada item com a alíquota básica.',
              base_legal: { dispositivo_legal: 'Lei nº 10.833/2003, art. 2º' },
              config: { rule_pack: 'cofins_nao_cumulativo' },
              position: { x: 600, y: 130 },
            },
            {
              id: 'tabela_pis',
              type: 'lake_publish',
              label: 'Tabela tratada do PIS',
              descricao_simples: 'Salva a conferência do PIS no Data Lake, com a rota de tratamento.',
              base_legal: { dispositivo_legal: '' },
              config: { table_name: 'pis_conferido', descricao: 'Itens C170 com o PIS conferido.' },
              position: { x: 870, y: 130 },
            },
          ],
          edges: [
            { id: 'e1', source: 'sped_contrib', target: 'conferir_pis' },
            { id: 'e2', source: 'sped_contrib', target: 'conferir_cofins' },
            { id: 'e3', source: 'conferir_pis', target: 'tabela_pis' },
          ],
        },
        [
          'Use o arquivo de exemplo ou envie a sua EFD-Contribuições (.txt) no painel da direita.',
          'Itens com CST 01 devem ter PIS = base × 1,65%. Clique numa linha da tabela para ver o cálculo.',
          'O mesmo para a COFINS, com 7,6%. As regras e as alíquotas ficam na aba Regras tributárias.',
          'A conferência do PIS vira uma tabela tratada no Data Lake, com a rota de tratamento.',
        ],
      ),
  },
];
