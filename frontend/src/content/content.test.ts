import { describe, expect, it } from 'vitest';
import type { NodeExecutionSummary } from '../types/fiscow';
import { GLOSSARY, glossaryForColumn, searchGlossary } from './glossary';
import { columnTitle, NODE_TEXT, officialColumnName } from './labels';
import { nodeNarrative } from './narratives';
import { TRAIL_TEMPLATES } from './templates';

function summary(partial: Partial<NodeExecutionSummary>): NodeExecutionSummary {
  return {
    node_id: 'n',
    node_type: 'audit_filter',
    label: 'Filtro',
    descricao_simples: '',
    base_legal: { dispositivo_legal: '' },
    input_count: 0,
    approved_count: 0,
    excluded_count: 0,
    duration_ms: 1,
    metrics: {},
    applied_rules: [],
    ...partial,
  } as NodeExecutionSummary;
}

describe('narrativas determinísticas (Spec 0003, H3)', () => {
  it('descreve o filtro com números e motivo', () => {
    const text = nodeNarrative(summary({ input_count: 5, approved_count: 4, excluded_count: 1 }));
    expect(text).toBe('4 de 5 seguiram. 1 foi separado — veja o motivo na aba Excluídos.');
  });

  it('é determinística: mesma entrada, mesma frase', () => {
    const s = summary({ input_count: 10, approved_count: 7, excluded_count: 3 });
    expect(nodeNarrative(s)).toBe(nodeNarrative(s));
  });

  it('explica a regra fiscal em reais e no sentido certo', () => {
    const text = nodeNarrative(
      summary({
        node_type: 'legal_rule_apply',
        input_count: 3,
        approved_count: 3,
        metrics: { itens_divergentes: 2, itens_conformes: 1, total_diferenca: -12.5, tributo: 'ICMS' },
      }),
    );
    expect(text).toContain('1 conforme e 2 com diferença');
    expect(text).toContain('a menos');
    expect(text).toMatch(/R\$\s?12,50/);
  });

  it('separa os itens sem dados e fora da vigência dos conferidos (Spec 0015)', () => {
    const text = nodeNarrative(
      summary({
        node_type: 'legal_rule_apply',
        input_count: 6,
        approved_count: 4,
        excluded_count: 2,
        metrics: {
          itens_conformes: 3,
          itens_divergentes: 0,
          itens_dados_insuficientes: 1,
          itens_fora_vigencia: 2,
          total_diferenca: 0,
          tributo: 'PIS',
        },
      }),
    );
    expect(text).toContain('Conferi 3 itens');
    expect(text).toContain('1 item ficou sem conferir por falta de dados');
    expect(text).toContain('2 itens estão fora da vigência');
  });

  it('não narra sem execução', () => {
    expect(nodeNarrative(undefined)).toBeNull();
  });
});

describe('glossário central (Constituição Art. VII §2)', () => {
  const NFE_COLUMNS = [
    'arquivo', 'chave_nfe', 'numero_nf', 'serie', 'uf_emit', 'cnpj_emit', 'cpf_emit',
    'razao_emit', 'uf_dest', 'cnpj_dest', 'cpf_dest', 'razao_dest', 'status_nfe', 'c_stat',
    'n_item', 'c_prod', 'x_prod', 'ncm', 'cfop', 'cst_icms', 'v_prod', 'v_bc_icms', 'p_icms',
    'v_icms', 'v_prod_cabecalho', 'v_nf_cabecalho', 'motivo_exclusao', 'regra_id',
    'valor_esperado', 'diferenca', 'situacao_fiscal', 'aliquota_esperada',
    // Composição completa do valor (Spec 0017, H10)
    'crt', 'tp_nf', 'fin_nfe', 'tp_op', 'v_desc', 'v_frete', 'v_seg', 'v_outro', 'p_red_bc_icms',
    'v_icms_deson', 'ind_deduz_deson', 'v_fcp', 'v_bc_st', 'p_icms_st', 'v_icms_st', 'v_fcp_st',
    'v_icms_mono_reten', 'cst_ipi', 'v_bc_ipi', 'p_ipi', 'v_ipi', 'v_ipi_devol', 'cst_pis', 'v_bc_pis',
    'p_pis', 'v_pis', 'v_pis_st', 'ind_soma_pis_st', 'cst_cofins', 'v_bc_cofins', 'p_cofins', 'v_cofins',
    'v_cofins_st', 'ind_soma_cofins_st', 'v_ii', 'v_icms_uf_dest', 'v_icms_uf_remet', 'v_fcp_uf_dest',
    'v_bc_ibs_cbs', 'p_ibs_uf', 'v_ibs_uf', 'p_ibs_mun', 'v_ibs_mun', 'p_cbs', 'v_cbs', 'v_serv_cabecalho',
    'v_nf_w16_calculado',
  ];

  it('cobre pelo menos 90% das colunas da NF-e (CS-002)', () => {
    const covered = NFE_COLUMNS.filter((c) => glossaryForColumn(c));
    expect(covered.length / NFE_COLUMNS.length).toBeGreaterThanOrEqual(0.9);
  });

  it('encontra verbetes por coluna, inclusive totais', () => {
    expect(glossaryForColumn('v_bc_icms')?.id).toBe('base_calculo');
    expect(glossaryForColumn('total_v_icms')?.id).toBe('icms');
    expect(glossaryForColumn('CFOP')?.id).toBe('cfop');
  });

  it('busca ignora acentos e maiúsculas', () => {
    expect(searchGlossary('aliquota').map((e) => e.id)).toContain('aliquota');
    expect(searchGlossary('SPED').length).toBeGreaterThan(0);
  });

  it('explicações simples têm até 240 caracteres', () => {
    for (const entry of GLOSSARY) expect(entry.simples.length).toBeLessThanOrEqual(240);
  });
});

describe('textos das ferramentas e colunas (Spec 0025: uma apresentação só)', () => {
  it('toda ferramenta tem nome e dica simples e o detalhe técnico', () => {
    for (const texts of Object.values(NODE_TEXT)) {
      expect(texts.titulo).toBeTruthy();
      expect(texts.dica).toBeTruthy();
      expect(texts.nomeTecnico).toBeTruthy();
      expect(texts.tecnico).toBeTruthy();
    }
    expect(NODE_TEXT.audit_filter.titulo).toBe('Separar o que importa');
  });

  it('colunas: nome simples, com o nome oficial do documento à parte', () => {
    expect(columnTitle('v_bc_icms')).toBe('Base de cálculo');
    // NF-e: tag do XML conforme o Manual de Orientação do Contribuinte
    expect(officialColumnName('v_bc_icms')).toBe('ICMS.vBC');
    expect(officialColumnName('chave_nfe')).toBe('chNFe');
    // SPED: nome do campo no Guia Prático; campo do registro pai com o código do registro
    expect(officialColumnName('VL_DOC')).toBe('VL_DOC');
    expect(officialColumnName('c100_NUM_DOC')).toBe('C100.NUM_DOC');
    // Coluna calculada pelo Fiscow: mesmo padrão em maiúsculas
    expect(officialColumnName('valor_esperado')).toBe('VALOR_ESPERADO');
  });
});

describe('trilhas prontas (Spec 0003, H6)', () => {
  const profile = {
    razao_social: '',
    cnpj: '',
    uf_sede: 'SP',
    ramo_atividade: 'industria' as const,
    regime_tributario: 'lucro_real' as const,
    caracteristicas: [],
  };

  it('cada trilha gera um grafo válido com anotações explicando os passos', () => {
    for (const trail of TRAIL_TEMPLATES.filter((t) => t.id !== 'conferir_icms')) {
      const graph = trail.build(profile);
      const ids = new Set(graph.nodes.map((n) => n.id));
      for (const edge of graph.edges) {
        expect(ids.has(edge.source) && ids.has(edge.target)).toBe(true);
      }
      expect(graph.nodes.some((n) => n.type === 'note')).toBe(true);
    }
  });
});
