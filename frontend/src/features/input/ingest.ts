/**
 * Caixa "Input" (Spec 0024): uma entrada só na barra Ferramentas; a origem dos dados (XML, SPED,
 * Parquet, CSV ou banco de dados) é escolhida no painel. Cada origem continua sendo um tipo de
 * caixa no backend, então trocar a origem troca o tipo, mantendo id, posição e ligações.
 */
import type { NodeDefinition, NodeType } from '../../types/fiscow';

export type IngestType = 'ingest_nfe_xml' | 'ingest_sped' | 'ingest_parquet' | 'ingest_csv' | 'ingest_database';

/** Origens na ordem do seletor do painel. */
export const ORIGENS: { tipo: IngestType; rotulo: string; dica: string }[] = [
  {
    tipo: 'ingest_nfe_xml',
    rotulo: 'XML (NF-e)',
    dica: 'Arquivos XML de notas fiscais eletrônicas',
  },
  {
    tipo: 'ingest_sped',
    rotulo: 'SPED (.txt)',
    dica: 'Arquivo mensal da EFD ICMS/IPI ou da EFD-Contribuições',
  },
  {
    tipo: 'ingest_parquet',
    rotulo: 'Parquet',
    dica: 'Um arquivo .parquet ou uma pasta de Parquets',
  },
  {
    tipo: 'ingest_csv',
    rotulo: 'CSV',
    dica: 'Planilha em texto (.csv), um arquivo ou uma pasta',
  },
  {
    tipo: 'ingest_database',
    rotulo: 'Banco de dados',
    dica: 'Uma tabela de um banco SQLite',
  },
];

export const INGEST_TYPES: ReadonlySet<NodeType> = new Set<NodeType>(ORIGENS.map((o) => o.tipo));

export function isIngest(type: NodeType | null | undefined): type is IngestType {
  return !!type && INGEST_TYPES.has(type);
}

type Molde = Pick<NodeDefinition, 'label' | 'descricao_simples' | 'base_legal' | 'config'>;

/** Rótulo, descrição, base legal e configuração inicial de cada origem. */
export function ingestTemplate(type: IngestType, index?: number): Molde {
  const n = index === undefined ? '' : ` ${index}`;
  switch (type) {
    case 'ingest_nfe_xml':
      return {
        label: `Importar XML${n}`,
        descricao_simples: 'Ingestão de XMLs de NF-e com check-up automático de Data Quality.',
        base_legal: { dispositivo_legal: 'Ajuste SINIEF nº 07/2005 (NF-e)' },
        config: { source_dir: 'fixtures/nfe' },
      };
    case 'ingest_sped':
      return {
        label: `SPED Fiscal${n}`,
        descricao_simples:
          'Lê um arquivo SPED (EFD ICMS/IPI ou EFD-Contribuições) e entrega a tabela de um registro (ex.: itens C170) com os campos nomeados.',
        base_legal: {
          dispositivo_legal: 'Guia Prático da EFD ICMS/IPI (Portal SPED)',
        },
        config: {
          source_path: 'exemplo',
          registro: 'C170',
          sped_kind: 'efd_icms_ipi',
          competencia: '01/2026',
          cnpj: '12345678000195',
        },
      };
    case 'ingest_parquet':
      return {
        label: `Parquet${n}`,
        descricao_simples: 'Lê um arquivo Parquet ou uma pasta de Parquets como uma tabela, somente leitura.',
        base_legal: { dispositivo_legal: '' },
        config: { source_path: '' },
      };
    case 'ingest_csv':
      return {
        label: `CSV${n}`,
        descricao_simples: 'Lê um arquivo CSV ou uma pasta de CSVs como uma tabela, com todas as colunas como texto.',
        base_legal: { dispositivo_legal: '' },
        config: { source_path: '', separador: 'auto', codificacao: 'auto' },
      };
    case 'ingest_database':
      return {
        label: `Banco de dados${n}`,
        descricao_simples: 'Lê uma tabela de um banco de dados SQLite, somente leitura.',
        base_legal: { dispositivo_legal: '' },
        config: { engine: 'sqlite', db_path: '', table: '' },
      };
  }
}

/** Troca a origem da caixa: novo tipo e configuração inicial, mesmo id, posição e ligações. */
export function convertIngestNode(node: NodeDefinition, type: IngestType): NodeDefinition {
  if (node.type === type) return node;
  return { ...node, type, ...ingestTemplate(type) };
}
