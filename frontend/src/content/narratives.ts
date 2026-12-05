/**
 * Narrativa de resultado por caixa (Spec 0003, H3).
 * Gerada por TEMPLATE DETERMINÍSTICO a partir do resumo da execução — nunca por IA (RF-002).
 */
import type { NodeExecutionSummary } from '../types/fiscow';

const int = (n: number) => n.toLocaleString('pt-BR');
const brl = (n: unknown) =>
  Number(n ?? 0).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });

function plural(n: number, um: string, varios: string): string {
  return `${int(n)} ${n === 1 ? um : varios}`;
}

export function nodeNarrative(summary: NodeExecutionSummary | undefined): string | null {
  if (!summary) return null;
  const m = summary.metrics ?? {};
  const { input_count: entrada, approved_count: ok, excluded_count: fora } = summary;

  switch (summary.node_type) {
    case 'ingest_nfe_xml': {
      const notas = Number(m.notas_unicas ?? 0);
      const problemas = Number(m.total_erros_dq ?? 0) + Number(m.total_alertas_dq ?? 0);
      const base = `Li ${plural(Number(m.arquivos_lidos ?? 0), 'arquivo', 'arquivos')}: ${plural(
        notas,
        'nota',
        'notas',
      )} com ${plural(entrada, 'item', 'itens')}.`;
      const dup = fora > 0 ? ` ${plural(fora, 'item duplicado foi separado', 'itens duplicados foram separados')}.` : '';
      const dq = problemas > 0 ? ` O check-up achou ${plural(problemas, 'ponto', 'pontos')} de atenção.` : ' Nenhum problema no check-up.';
      return base + dup + dq;
    }
    case 'ingest_sped': {
      const reg = String(m.registro ?? '');
      const alertas = Number(m.alertas_estruturais_arquivo ?? 0);
      const base = `Li ${plural(entrada, `registro ${reg}`, `registros ${reg}`)} do SPED.`;
      const sep = fora > 0 ? ` ${plural(fora, 'tem', 'têm')} erro de estrutura e ${fora === 1 ? 'foi separado' : 'foram separados'}.` : '';
      const arq = alertas > 0 ? ` O arquivo inteiro tem ${plural(alertas, 'alerta', 'alertas')} (veja no Explorador SPED).` : '';
      return base + sep + arq;
    }
    case 'ingest_database':
      return `Li ${plural(entrada, 'linha', 'linhas')} da tabela ${String(m.tabela ?? '')} do banco ${String(m.banco ?? '')}.`;
    case 'ingest_parquet': {
      const arqs = Number(m.arquivos_lidos ?? 0);
      return `Li ${plural(entrada, 'linha', 'linhas')} de ${plural(arqs, 'arquivo Parquet', 'arquivos Parquet')}.`;
    }
    case 'ingest_csv': {
      const arqs = Number(m.arquivos_lidos ?? 0);
      return `Li ${plural(entrada, 'linha', 'linhas')} de ${plural(arqs, 'arquivo CSV', 'arquivos CSV')}, todas as colunas como texto.`;
    }
    case 'audit_filter':
      if (entrada === 0) return 'Nada chegou até aqui.';
      if (fora === 0) return `Todos os ${int(entrada)} registros atenderam às condições.`;
      return `${int(ok)} de ${int(entrada)} seguiram. ${plural(fora, 'foi separado', 'foram separados')} — veja o motivo na aba Excluídos.`;
    case 'legal_rule_apply': {
      const div = Number(m.itens_divergentes ?? 0);
      const conf = Number(m.itens_conformes ?? 0);
      const dif = Number(m.total_diferenca ?? 0);
      const tributo = String(m.tributo ?? 'imposto');
      const insuf = Number(m.itens_dados_insuficientes ?? 0);
      const foraVig = Number(m.itens_fora_vigencia ?? 0);
      const extras = [
        insuf > 0 && `${plural(insuf, 'item ficou', 'itens ficaram')} sem conferir por falta de dados`,
        foraVig > 0 && `${plural(foraVig, 'item está', 'itens estão')} fora da vigência das regras (veja nos Excluídos)`,
      ].filter(Boolean);
      const nota = extras.length ? ` ${extras.join('; ')}.` : '';
      if (ok === 0) return `Nenhum item se enquadrou nas regras deste pacote.${nota}`;
      const testados = conf + div;
      if (testados === 0) return `Nenhum item pôde ser conferido.${nota}`;
      if (div === 0) return `Conferi ${plural(testados, 'item', 'itens')}: todos com o ${tributo} esperado pela regra.${nota}`;
      const sentido = dif > 0 ? 'a mais' : 'a menos';
      return `Conferi ${plural(testados, 'item', 'itens')}: ${int(conf)} ${conf === 1 ? 'conforme' : 'conformes'} e ${int(div)} com diferença. No total, ${brl(Math.abs(dif))} de ${tributo} ${sentido} do que a regra indica.${nota}`;
    }
    case 'group_aggregate':
      return `Resumi ${plural(entrada, 'registro', 'registros')} em ${plural(ok, 'grupo', 'grupos')}.`;
    case 'sql_transform':
      return `A consulta devolveu ${plural(ok, 'linha', 'linhas')} a partir de ${int(entrada)}.`;
    case 'union': {
      const n = Number(m.entradas ?? 0);
      return `Juntei ${plural(n, 'tabela', 'tabelas')} em uma só, com ${plural(ok, 'linha', 'linhas')} e ${plural(Number(m.colunas_saida ?? 0), 'coluna', 'colunas')}.`;
    }
    case 'export_csv':
      return `${plural(ok, 'linha pronta', 'linhas prontas')} para a planilha.`;
    case 'lake_publish':
      return `Tabela "${String(m.tabela ?? '')}" salva no Data Lake com ${plural(Number(m.linhas ?? ok), 'linha', 'linhas')} e a rota de tratamento (${plural(Number(m.rota_passos ?? 0), 'passo', 'passos')}).`;
    case 'dossier_export':
      return `Relatório montado com ${plural(ok, 'linha', 'linhas')} de memória de cálculo.`;
    case 'formula': {
      const cols = Array.isArray(m.colunas_criadas) ? (m.colunas_criadas as string[]) : [];
      return `Calculei ${plural(cols.length, 'coluna', 'colunas')} (${cols.join(', ')}) em ${plural(ok, 'linha', 'linhas')}.`;
    }
    case 'select_columns':
      return `Deixei ${plural(Number(m.colunas_saida ?? 0), 'coluna', 'colunas')} na tabela.`;
    case 'sort_rows':
      return `Ordenei ${plural(ok, 'linha', 'linhas')} por ${plural(Number(m.criterios ?? 0), 'critério', 'critérios')}.`;
    case 'rank_rows':
      return `Dei a posição de ${plural(ok, 'linha', 'linhas')} na coluna ${String(m.coluna_posicao ?? '')}.`;
    case 'data_cleaning':
      return fora > 0
        ? `Apliquei ${plural(Number(m.tratamentos ?? 0), 'tratamento', 'tratamentos')}; ${plural(fora, 'linha foi removida', 'linhas foram removidas')} (veja Excluídos).`
        : `Apliquei ${plural(Number(m.tratamentos ?? 0), 'tratamento', 'tratamentos')} em ${plural(ok, 'linha', 'linhas')}.`;
    default:
      return null;
  }
}
