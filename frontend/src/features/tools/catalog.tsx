/**
 * Catálogo de ferramentas do Estúdio (Spec 0009, H4): uma fonte única para a barra "Ferramentas",
 * o canvas e os painéis. Categorias seguem o caminho do dado (entrar → preparar → organizar →
 * calcular → analisar → conferir → sair); nenhuma categoria vazia é exibida.
 */
import React from 'react';
import {
  ArrowDownWideNarrow,
  Code2,
  Combine,
  Columns3,
  Database,
  FileSpreadsheet,
  FileText,
  FileStack,
  FileInput,
  FileUp,
  Filter,
  FolderTree,
  Layers,
  ListOrdered,
  Scale,
  Server,
  Sigma,
  Sparkles,
  StickyNote,
} from 'lucide-react';
import type { NodeType } from '../../types/fiscow';
import type { NodeTypeText } from '../../content/labels';

export type ToolCategoryId =
  | 'entrada'
  | 'preparacao'
  | 'organizacao'
  | 'formulas'
  | 'analise'
  | 'fiscal'
  | 'saida'
  | 'anotacoes';

export const TOOL_CATEGORIES: { id: ToolCategoryId; nome: string; descricao: string }[] = [
  { id: 'entrada', nome: 'Entrada de dados', descricao: 'De onde os dados vêm: notas XML, SPED, Parquet, CSV ou banco de dados.' },
  { id: 'preparacao', nome: 'Preparação', descricao: 'Escolher colunas, limpar os dados e unir tabelas.' },
  { id: 'organizacao', nome: 'Organização', descricao: 'Filtrar e ordenar as linhas.' },
  { id: 'formulas', nome: 'Fórmulas', descricao: 'Criar e calcular colunas.' },
  { id: 'analise', nome: 'Análise', descricao: 'Resumir, somar e classificar.' },
  { id: 'fiscal', nome: 'Conferência fiscal', descricao: 'Regras e alíquotas com base legal.' },
  { id: 'saida', nome: 'Saída e relatórios', descricao: 'Tabela tratada, planilha e Dossiê.' },
  { id: 'anotacoes', nome: 'Anotações', descricao: 'Comentários no canvas.' },
];

export interface ToolDef {
  type: NodeType;
  categoria: ToolCategoryId;
  /** Nome curto da lista (o título completo vem dos textos por modo). */
  nome: string;
  icon: (cls: string) => React.ReactNode;
  /** Palavras extras para a busca (sinônimos). */
  busca?: string;
  especialistaOnly?: boolean;
  /** false: fica fora da barra (as origens de dados aparecem dentro da caixa Input, Spec 0024). */
  naBarra?: false;
  /** Chave da entrada na barra quando ela não é um tipo de caixa próprio (ex.: "input"). */
  chave?: string;
  /** Textos da barra quando diferem dos do tipo de caixa criado. */
  textos?: NodeTypeText;
}

export const TOOL_CATALOG: ToolDef[] = [
  {
    type: 'ingest_nfe_xml',
    chave: 'input',
    categoria: 'entrada',
    nome: 'Input',
    icon: (c) => <FileInput className={c} />,
    busca: 'entrada importar trazer arquivo pasta xml nfe notas sped txt efd parquet csv planilha banco sqlite erp',
    textos: {
      paleta: 'Input',
      titulo: 'Input (entrada de dados)',
      dica: 'Traz os dados para o fluxo. No painel da caixa, escolha a origem: notas XML, SPED (.txt), Parquet, CSV ou banco de dados.',
    },
  },
  // Origens da caixa Input: fora da barra, mas com ícone e nome para o canvas e os painéis
  { type: 'ingest_nfe_xml', categoria: 'entrada', nome: 'Notas fiscais (XML)', icon: (c) => <FileUp className={c} />, naBarra: false },
  { type: 'ingest_sped', categoria: 'entrada', nome: 'Arquivo SPED', icon: (c) => <FolderTree className={c} />, naBarra: false },
  { type: 'ingest_parquet', categoria: 'entrada', nome: 'Arquivos Parquet', icon: (c) => <FileStack className={c} />, naBarra: false },
  { type: 'ingest_csv', categoria: 'entrada', nome: 'Arquivos CSV', icon: (c) => <FileSpreadsheet className={c} />, naBarra: false },
  { type: 'ingest_database', categoria: 'entrada', nome: 'Banco de dados', icon: (c) => <Server className={c} />, naBarra: false },
  { type: 'select_columns', categoria: 'preparacao', nome: 'Selecionar colunas', icon: (c) => <Columns3 className={c} />, busca: 'select renomear tipo remover ordem colunas' },
  { type: 'data_cleaning', categoria: 'preparacao', nome: 'Limpeza de dados', icon: (c) => <Sparkles className={c} />, busca: 'cleaning espaços maiúsculas duplicadas vazios nulos' },
  { type: 'union', categoria: 'preparacao', nome: 'Unir tabelas', icon: (c) => <Combine className={c} />, busca: 'union empilhar juntar combinar append várias entradas' },
  { type: 'audit_filter', categoria: 'organizacao', nome: 'Filtro', icon: (c) => <Filter className={c} />, busca: 'separar condição e ou where' },
  { type: 'sort_rows', categoria: 'organizacao', nome: 'Ordenar', icon: (c) => <ArrowDownWideNarrow className={c} />, busca: 'ordenação sort crescente decrescente' },
  { type: 'formula', categoria: 'formulas', nome: 'Fórmula', icon: (c) => <Sigma className={c} />, busca: 'calcular nova coluna expressão se concatenar' },
  { type: 'sql_transform', categoria: 'formulas', nome: 'Consulta SQL', icon: (c) => <Code2 className={c} />, busca: 'sql query', especialistaOnly: true },
  { type: 'group_aggregate', categoria: 'analise', nome: 'Agregação', icon: (c) => <Layers className={c} />, busca: 'resumir agrupar soma média contagem total' },
  { type: 'rank_rows', categoria: 'analise', nome: 'Ranking', icon: (c) => <ListOrdered className={c} />, busca: 'posição classificação top' },
  { type: 'legal_rule_apply', categoria: 'fiscal', nome: 'Conferir impostos', icon: (c) => <Scale className={c} />, busca: 'regra alíquota icms pis cofins' },
  { type: 'lake_publish', categoria: 'saida', nome: 'Tabela tratada (Lake)', icon: (c) => <Database className={c} />, busca: 'salvar data lake parquet' },
  { type: 'export_csv', categoria: 'saida', nome: 'Planilha (CSV)', icon: (c) => <FileSpreadsheet className={c} />, busca: 'excel exportar' },
  { type: 'dossier_export', categoria: 'saida', nome: 'Dossiê', icon: (c) => <FileText className={c} />, busca: 'relatório pdf' },
  { type: 'note', categoria: 'anotacoes', nome: 'Anotação', icon: (c) => <StickyNote className={c} />, busca: 'nota comentário' },
];

export function toolDef(type: NodeType): ToolDef | undefined {
  return TOOL_CATALOG.find((t) => t.type === type && !t.chave);
}

/** Normaliza para busca: minúsculas e sem acento. */
export function normalizar(texto: string): string {
  return texto.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
}
