/**
 * Textos de interface por modo (Spec 0003, H1 · Constituição Art. VII).
 * Os números são idênticos nos dois modos: só muda a forma de apresentar.
 */
import type { NodeType } from '../types/fiscow';

export type UiMode = 'essencial' | 'especialista';

export interface NodeTypeText {
  paleta: string;
  titulo: string;
  dica: string;
}

export const NODE_TEXT: Record<NodeType, Record<UiMode, NodeTypeText>> = {
  ingest_nfe_xml: {
    essencial: {
      paleta: 'Notas',
      titulo: 'Trazer notas fiscais',
      dica: 'Lê os arquivos XML das notas e faz um check-up automático (duplicadas, canceladas, totais).',
    },
    especialista: {
      paleta: 'XML',
      titulo: 'XML NF-e',
      dica: 'Ingestão de XML NF-e + Data Quality (chaves duplicadas, cStat, totais, sequência).',
    },
  },
  ingest_sped: {
    essencial: {
      paleta: 'SPED',
      titulo: 'Trazer arquivo SPED',
      dica: 'Lê o arquivo mensal do SPED Fiscal (EFD) e entrega uma tabela de um tipo de registro, como os itens das notas.',
    },
    especialista: {
      paleta: 'SPED',
      titulo: 'EFD ICMS/IPI',
      dica: 'Parser hierárquico da EFD: tabela nomeada por registro (C100, C170, C190...) + alertas estruturais.',
    },
  },
  ingest_database: {
    essencial: {
      paleta: 'Banco',
      titulo: 'Trazer de um banco de dados',
      dica: 'Lê uma tabela de um banco de dados (SQLite) sem alterar nada nele, e a leva para o fluxo.',
    },
    especialista: {
      paleta: 'Banco',
      titulo: 'SQLite (somente leitura)',
      dica: 'Conector SQLite read-only (mode=ro): tabela ou view inteira, ordem determinística (rowid).',
    },
  },
  formula: {
    essencial: { paleta: 'Fórmula', titulo: 'Calcular uma coluna', dica: 'Cria ou recalcula colunas com fórmulas no estilo do Excel: contas, textos e condições (SE).' },
    especialista: { paleta: 'Fórmula', titulo: 'Fórmula', dica: 'Expressões estilo Excel pt-BR ([Coluna], SE, CONCATENAR...) compiladas para Polars.' },
  },
  select_columns: {
    essencial: { paleta: 'Colunas', titulo: 'Escolher colunas', dica: 'Mantém, remove, reordena, renomeia ou muda o tipo das colunas.' },
    especialista: { paleta: 'Select', titulo: 'Selecionar colunas', dica: 'Projeção, ordem, alias e cast verificado das colunas.' },
  },
  sort_rows: {
    essencial: { paleta: 'Ordenar', titulo: 'Ordenar linhas', dica: 'Ordena por uma ou mais colunas, em ordem crescente ou decrescente.' },
    especialista: { paleta: 'Sort', titulo: 'Ordenação', dica: 'Ordenação multicoluna estável (empates mantêm a ordem de chegada).' },
  },
  rank_rows: {
    essencial: { paleta: 'Ranking', titulo: 'Fazer um ranking', dica: 'Dá a posição de cada linha (1º, 2º...) pelo valor de uma coluna, geral ou por grupo.' },
    especialista: { paleta: 'Rank', titulo: 'Ranking', dica: 'rank() geral ou por partição, com empate competição, densa ou sequencial.' },
  },
  union: {
    essencial: { paleta: 'Unir tabelas', titulo: 'Unir tabelas', dica: 'Junta as linhas de duas ou mais tabelas, uma embaixo da outra, pelo nome das colunas.' },
    especialista: { paleta: 'Union', titulo: 'Union (por nome)', dica: 'UNION ALL por nome de coluna; colunas ausentes em uma entrada ficam nulas. Opcional: coluna origem_etapa.' },
  },
  data_cleaning: {
    essencial: { paleta: 'Limpeza', titulo: 'Limpar os dados', dica: 'Tira espaços, padroniza maiúsculas, troca valores, trata vazios e remove duplicadas.' },
    especialista: { paleta: 'Cleaning', titulo: 'Data Cleaning', dica: 'Tratamentos explícitos por coluna; linhas removidas vão para os excluídos com motivo.' },
  },
  audit_filter: {
    essencial: {
      paleta: 'Separar',
      titulo: 'Separar o que importa',
      dica: 'Deixa passar só o que atende às condições. O resto fica guardado com o motivo.',
    },
    especialista: {
      paleta: 'Filtro',
      titulo: 'Filtro Auditável',
      dica: 'Condições declarativas; excluídos vão para a Trilha com motivo_exclusao.',
    },
  },
  legal_rule_apply: {
    essencial: {
      paleta: 'Conferir',
      titulo: 'Conferir impostos',
      dica: 'Compara o imposto da nota com o que a lei manda, item a item, citando a norma.',
    },
    especialista: {
      paleta: 'Regra',
      titulo: 'Regra YAML',
      dica: 'Aplica pacote declarativo (alíquota esperada, tolerância, dispositivo legal, vigência).',
    },
  },
  group_aggregate: {
    essencial: {
      paleta: 'Resumir',
      titulo: 'Resumir e somar',
      dica: 'Soma valores por categoria (por tipo de operação, por estado...) sem fórmulas.',
    },
    especialista: {
      paleta: 'Agrupar',
      titulo: 'Agrupar / Somar',
      dica: 'GROUP BY por CFOP, UF, NCM, CST ou situação fiscal.',
    },
  },
  sql_transform: {
    essencial: {
      paleta: 'Avançado',
      titulo: 'Consulta avançada',
      dica: 'Consulta escrita em SQL por um especialista (somente leitura).',
    },
    especialista: {
      paleta: 'SQL',
      titulo: 'Consulta SQL',
      dica: 'SQL DuckDB somente-leitura sobre a tabela "input" (sandbox).',
    },
  },
  export_csv: {
    essencial: {
      paleta: 'Planilha',
      titulo: 'Gerar planilha',
      dica: 'Cria uma planilha que abre no Excel em português.',
    },
    especialista: {
      paleta: 'CSV',
      titulo: 'Exportar CSV',
      dica: 'CSV UTF-8 com BOM, separador ; ou ,.',
    },
  },
  dossier_export: {
    essencial: {
      paleta: 'Relatório',
      titulo: 'Gerar relatório',
      dica: 'Monta o relatório final com o resumo, os cálculos e a base legal.',
    },
    especialista: {
      paleta: 'Dossiê',
      titulo: 'Dossiê',
      dica: 'Dossiê Executivo em HTML e Markdown com memória de cálculo.',
    },
  },
  lake_publish: {
    essencial: {
      paleta: 'Lake',
      titulo: 'Salvar tabela tratada',
      dica: 'Guarda o resultado no Data Lake, com a rota de tratamento: de onde veio e o que foi feito.',
    },
    especialista: {
      paleta: 'Lake',
      titulo: 'Tabela tratada (Parquet)',
      dica: 'Grava Parquet no Data Lake + <tabela>.rota.json (origens com SHA-256, passos, regras).',
    },
  },
  note: {
    essencial: {
      paleta: 'Nota',
      titulo: 'Anotação',
      dica: 'Um bilhete no canvas para explicar uma premissa ou lembrete.',
    },
    especialista: {
      paleta: 'Nota',
      titulo: 'Anotação',
      dica: 'Anotação livre no canvas.',
    },
  },
};

/** Nome amigável das colunas (modo Essencial); no Especialista aparece o código. */
export const COLUMN_TITLES: Record<string, string> = {
  arquivo: 'Arquivo',
  chave_nfe: 'Chave de acesso',
  numero_nf: 'Nº da nota',
  serie: 'Série',
  data_emissao: 'Emissão',
  uf_emit: 'UF de origem',
  uf_dest: 'UF de destino',
  cnpj_emit: 'CNPJ emitente',
  cpf_emit: 'CPF emitente',
  razao_emit: 'Emitente',
  cnpj_dest: 'CNPJ destinatário',
  cpf_dest: 'CPF destinatário',
  razao_dest: 'Destinatário',
  status_nfe: 'Situação',
  c_stat: 'Código SEFAZ',
  n_item: 'Item',
  c_prod: 'Cód. produto',
  x_prod: 'Produto',
  ncm: 'NCM',
  cfop: 'CFOP',
  cst_icms: 'CST',
  v_prod: 'Valor do produto',
  v_bc_icms: 'Base de cálculo',
  p_icms: 'Alíquota na nota',
  v_icms: 'ICMS na nota',
  v_prod_cabecalho: 'Total produtos (nota)',
  v_nf_cabecalho: 'Total da nota',
  regra_id: 'Regra',
  regra_titulo: 'Regra aplicada',
  dispositivo_legal: 'Base legal',
  aliquota_esperada: 'Alíquota esperada',
  tributo: 'Tributo',
  base_calculo: 'Base de cálculo conferida',
  aliquota_aplicada: 'Alíquota informada',
  valor_destacado: 'Imposto na nota',
  valor_esperado: 'Imposto esperado',
  diferenca: 'Diferença',
  situacao_fiscal: 'Resultado',
  motivo_exclusao: 'Por que foi separado',
  qtd_registros: 'Quantidade',
  total_v_prod: 'Total produtos',
  total_v_bc_icms: 'Total base',
  total_v_icms: 'Total ICMS',
  total_valor_esperado: 'Total imposto esperado',
  total_valor_destacado: 'Total imposto na nota',
  total_diferenca: 'Total diferença',
  linha: 'Linha no arquivo',
  linha_pai: 'Linha do pai',
};

/**
 * Nome oficial das colunas no modo Especialista (Spec 0007, H4): como aparece no documento e no
 * guia. NF-e: a tag do XML (Manual de Orientação do Contribuinte), com o grupo quando ajuda a
 * localizar ("ICMS.vICMS"). SPED: o nome do campo no Guia Prático, já em maiúsculas ("VL_DOC");
 * campos do registro pai aparecem como "C100.NUM_DOC". Colunas calculadas pelo Fiscow não têm nome
 * oficial e seguem o mesmo padrão em maiúsculas.
 */
export const OFFICIAL_COLUMN_NAMES: Record<string, string> = {
  chave_nfe: 'chNFe',
  numero_nf: 'nNF',
  serie: 'serie',
  data_emissao: 'dhEmi',
  uf_emit: 'emit.UF',
  uf_dest: 'dest.UF',
  cnpj_emit: 'emit.CNPJ',
  cpf_emit: 'emit.CPF',
  razao_emit: 'emit.xNome',
  cnpj_dest: 'dest.CNPJ',
  cpf_dest: 'dest.CPF',
  razao_dest: 'dest.xNome',
  c_stat: 'cStat',
  n_item: 'det.nItem',
  c_prod: 'cProd',
  x_prod: 'xProd',
  ncm: 'NCM',
  cfop: 'CFOP',
  cst_icms: 'ICMS.CST',
  v_prod: 'vProd',
  v_bc_icms: 'ICMS.vBC',
  p_icms: 'ICMS.pICMS',
  v_icms: 'ICMS.vICMS',
  v_prod_cabecalho: 'ICMSTot.vProd',
  v_nf_cabecalho: 'ICMSTot.vNF',
};

export function officialColumnName(column: string): string {
  const official = OFFICIAL_COLUMN_NAMES[column];
  if (official) return official;
  // Campo do registro pai no SPED: "c100_NUM_DOC" -> "C100.NUM_DOC"
  const parent = /^([0-9a-z]\d{3})_([A-Z0-9_]+)$/.exec(column);
  if (parent) return `${parent[1].toUpperCase()}.${parent[2]}`;
  return column.toUpperCase();
}

export function columnTitle(column: string, mode: UiMode): string {
  if (mode === 'especialista') return officialColumnName(column);
  return COLUMN_TITLES[column] ?? column;
}

export const SITUACAO_TEXT: Record<string, string> = {
  CONFORME: 'Conforme',
  DIVERGENTE_A_MAIOR: 'Imposto a mais',
  DIVERGENTE_A_MENOR: 'Imposto a menos',
  DADOS_INSUFICIENTES: 'Dados insuficientes',
};
