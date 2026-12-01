/**
 * Conteúdo didático da Reforma Tributária do Consumo (Spec 0014), exibido na seção "Reforma
 * Tributária" da aba Regras tributárias (Spec 0017).
 *
 * É material de consulta: nada daqui entra no caminho de cálculo do Fiscow. Cada item traz a base
 * legal e a situação na data de revisão. O que ainda depende de decisão (resolução do Senado,
 * conversão de medida provisória, regulamentação) fica marcado como "pendente" e não como regra
 * definitiva. Ao revisar, atualize REVISADO_EM e as situações.
 */

export const REVISADO_EM = '30/11/2026';

export type Situacao = 'vigente' | 'previsto' | 'pendente';

export interface Fonte {
  titulo: string;
  url?: string;
}

export const FONTES = {
  ec132: { titulo: 'Emenda Constitucional nº 132/2023', url: 'https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/emc132.htm' },
  lc214: { titulo: 'Lei Complementar nº 214/2025', url: 'https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp214.htm' },
  lc227: { titulo: 'Lei Complementar nº 227/2026 (Comitê Gestor do IBS)', url: 'https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp227.htm' },
  rfbEntenda: {
    titulo: 'Receita Federal: Entenda a Reforma Tributária do Consumo',
    url: 'https://www.gov.br/receitafederal/pt-br/acesso-a-informacao/acoes-e-programas/programas-e-atividades/reforma-consumo/entenda',
  },
  secom2027: {
    titulo: 'Secom: as regras que passam a valer a partir de 2027 (nov/2026)',
    url: 'https://www.gov.br/secom/pt-br/acompanhe-a-secom/noticias/2026/11/reforma-tributaria-entenda-as-regras-que-passam-a-valer-a-partir-de-2027-3',
  },
  tcuCbs: {
    titulo: 'Senado Notícias: TCU calcula alíquota da CBS em 11,3% para 2027 (Acórdão TCU 2933/2026)',
    url: 'https://www12.senado.leg.br/noticias/materias/2026/10/28/reforma-tributaria-tcu-calcula-aliquota-da-cbs-em-11-3-para-2027',
  },
  mp1399: { titulo: 'Medida Provisória nº 1.399/2026 (Imposto Seletivo), DOU de 4/11/2026' },
  simples: {
    titulo: 'Receita Federal: CGSN define prazos de opção pelo regime regular do IBS e da CBS para 2027',
    url: 'https://www.gov.br/receitafederal/pt-br/assuntos/noticias/2026/abril/cgsn-define-prazos-de-opcao-pelo-simples-nacional-e-pelo-regime-regular-do-ibs-e-da-cbs-para-2027',
  },
} satisfies Record<string, Fonte>;

/** Visão geral em linguagem simples. */
export const RESUMO = {
  titulo: 'Reforma Tributária do Consumo',
  paragrafos: [
    'A reforma troca cinco tributos sobre o consumo (PIS, COFINS, IPI, ICMS e ISS) por um IVA dual: a CBS, federal, e o IBS, de estados e municípios. Junto vem o Imposto Seletivo, sobre produtos prejudiciais à saúde ou ao meio ambiente.',
    'O imposto passa a ser cobrado no destino (onde está quem compra), com crédito amplo do que foi pago nas etapas anteriores (não cumulatividade plena). A troca é gradual: começa com um teste em 2026, a CBS assume o lugar do PIS e da COFINS em 2027 e o ICMS e o ISS somem só em 2033.',
  ],
  base: [FONTES.ec132, FONTES.lc214, FONTES.lc227],
};

export interface Sigla {
  sigla: string;
  nome: string;
  explicacao: string;
  base?: string;
}

export const SIGLAS: Sigla[] = [
  { sigla: 'RTC', nome: 'Reforma Tributária do Consumo', explicacao: 'Nome usado pela Receita Federal para o conjunto de mudanças nos tributos sobre bens e serviços.', base: 'EC 132/2023; LC 214/2025' },
  { sigla: 'IVA dual', nome: 'Imposto sobre Valor Agregado em dois tributos', explicacao: 'O modelo da reforma: um imposto federal (CBS) e um subnacional (IBS) com as mesmas regras de base, crédito e destino.', base: 'EC 132/2023' },
  { sigla: 'CBS', nome: 'Contribuição sobre Bens e Serviços', explicacao: 'Tributo federal que substitui o PIS e a COFINS. Cobrada de verdade a partir de 2027.', base: 'CF art. 195, V; LC 214/2025' },
  { sigla: 'IBS', nome: 'Imposto sobre Bens e Serviços', explicacao: 'Tributo de estados, Distrito Federal e municípios que substitui o ICMS e o ISS, de forma gradual entre 2029 e 2033.', base: 'CF art. 156-A; LC 214/2025' },
  { sigla: 'IS', nome: 'Imposto Seletivo', explicacao: 'Tributo federal sobre bens e serviços prejudiciais à saúde ou ao meio ambiente (como cigarros, bebidas alcoólicas e açucaradas, veículos e bens minerais). Começa em 2027.', base: 'CF art. 153, VIII; LC 214/2025' },
  { sigla: 'CGIBS', nome: 'Comitê Gestor do IBS', explicacao: 'Entidade de estados e municípios que regulamenta, arrecada e distribui o IBS e uniformiza sua interpretação.', base: 'LC 227/2026' },
  { sigla: 'Alíquota de referência', nome: 'Alíquota padrão de cada tributo', explicacao: 'A alíquota que mantém a arrecadação. A da CBS para 2027 é calculada pelo TCU e fixada por resolução do Senado.', base: 'EC 132/2023; LC 214/2025' },
  { sigla: 'CST IBS/CBS', nome: 'Código de Situação Tributária do IBS e da CBS', explicacao: 'Código, em cada item da nota, que diz como o IBS e a CBS se aplicam (tributação integral, redução, isenção, diferimento...).', base: 'Notas Técnicas dos documentos fiscais eletrônicos' },
  { sigla: 'cClassTrib', nome: 'Código de Classificação Tributária', explicacao: 'Detalha o CST: aponta o artigo da lei que fundamenta o tratamento do item (por exemplo, uma redução de 60%).', base: 'Notas Técnicas dos documentos fiscais eletrônicos' },
  { sigla: 'Split payment', nome: 'Pagamento cindido', explicacao: 'No pagamento eletrônico, a parte do tributo é separada e vai direto ao Fisco, sem passar pelo caixa do vendedor.', base: 'LC 214/2025, arts. 31 a 36' },
  { sigla: 'Cashback', nome: 'Devolução a famílias de baixa renda', explicacao: 'Parte da CBS e do IBS pagos por famílias inscritas no CadÚnico é devolvida a elas.', base: 'LC 214/2025' },
  { sigla: 'Regimes diferenciados', nome: 'Reduções de alíquota', explicacao: 'Alguns bens e serviços pagam menos: redução de 30% ou 60% da alíquota, ou alíquota zero (como a cesta básica nacional).', base: 'LC 214/2025' },
  { sigla: 'Regimes específicos', nome: 'Regras próprias por setor', explicacao: 'Setores com cálculo próprio, como combustíveis, serviços financeiros, planos de saúde, imóveis e apostas.', base: 'LC 214/2025' },
];

export interface Etapa {
  ano: string;
  titulo: string;
  itens: string[];
  situacao: Situacao;
  base: Fonte[];
}

export const LINHA_DO_TEMPO: Etapa[] = [
  {
    ano: '2026',
    titulo: 'Ano de teste',
    situacao: 'vigente',
    itens: [
      'CBS de 0,9% e IBS de 0,1% informados nos documentos fiscais, sem mudar o que se paga hoje.',
      'Quem cumpre as obrigações acessórias (preenche os campos nos documentos) fica dispensado de recolher esses valores.',
      'Notas do regime regular passam a trazer, por item, o CST e o cClassTrib do IBS e da CBS.',
    ],
    base: [FONTES.ec132, FONTES.lc214, FONTES.rfbEntenda],
  },
  {
    ano: '2027',
    titulo: 'A CBS assume o lugar do PIS e da COFINS',
    situacao: 'previsto',
    itens: [
      'Fim do PIS e da COFINS; a CBS passa a ser cobrada, 0,1 ponto percentual abaixo da alíquota de referência (em 2027 e 2028).',
      'IPI com alíquota zero, exceto produtos com industrialização incentivada na Zona Franca de Manaus.',
      'Começa o Imposto Seletivo.',
      'IBS segue simbólico: 0,1% (0,05% estadual e 0,05% municipal) em 2027 e 2028.',
      'Optantes do Simples Nacional podem escolher recolher o IBS e a CBS pelo regime regular, por semestre.',
    ],
    base: [FONTES.ec132, FONTES.lc214, FONTES.secom2027, FONTES.simples],
  },
  {
    ano: '2028',
    titulo: 'Mesmas regras de 2027',
    situacao: 'previsto',
    itens: ['CBS cheia (menos 0,1 ponto), IBS de 0,1%, ICMS e ISS sem mudança.'],
    base: [FONTES.ec132, FONTES.lc214],
  },
  {
    ano: '2029 a 2032',
    titulo: 'Troca gradual do ICMS e do ISS pelo IBS',
    situacao: 'previsto',
    itens: [
      'As alíquotas do ICMS e do ISS caem para 90% (2029), 80% (2030), 70% (2031) e 60% (2032) do valor atual.',
      'O IBS sobe na mesma proporção.',
    ],
    base: [FONTES.ec132, FONTES.rfbEntenda],
  },
  {
    ano: '2033',
    titulo: 'Novo sistema completo',
    situacao: 'previsto',
    itens: ['Fim do ICMS e do ISS. Ficam a CBS, o IBS e o Imposto Seletivo.'],
    base: [FONTES.ec132],
  },
];

export interface Mudanca {
  titulo: string;
  texto: string;
}

/** O que muda a partir de 2027 para quem trabalha com documentos fiscais e o SPED. */
export const MUDANCAS_2027: Mudanca[] = [
  {
    titulo: 'Notas fiscais (NF-e, NFC-e, CT-e, NFS-e)',
    texto: 'Os grupos de IBS e CBS de cada item (e do Imposto Seletivo, quando o produto estiver sujeito a ele) deixam de ser só informativos: a CBS destacada passa a ser o tributo devido e gera crédito para quem compra.',
  },
  {
    titulo: 'PIS e COFINS',
    texto: 'Deixam de existir para fatos a partir de 1º/1/2027. A EFD-Contribuições continua valendo para os períodos até dezembro de 2026; acompanhe no Portal SPED as orientações sobre o leiaute e o encerramento.',
  },
  {
    titulo: 'Apuração da CBS',
    texto: 'A CBS é apurada pela Receita Federal a partir dos documentos fiscais eletrônicos (apuração assistida), com débitos e créditos que o contribuinte confere e ajusta.',
  },
  {
    titulo: 'ICMS e IPI no SPED Fiscal',
    texto: 'A EFD ICMS/IPI continua: o ICMS existe até 2032. O IPI fica com alíquota zero para quase todos os produtos.',
  },
  {
    titulo: 'Crédito amplo',
    texto: 'Em regra, tudo o que a empresa adquire com CBS e IBS destacados gera crédito, desde que o tributo tenha sido pago (inclusive pelo split payment), salvo bens de uso e consumo pessoal.',
  },
];

export interface Pendencia {
  titulo: string;
  texto: string;
  base: Fonte[];
}

/** O que ainda não está definido na data de revisão. */
export const PENDENCIAS: Pendencia[] = [
  {
    titulo: 'Alíquota da CBS em 2027',
    texto: 'O TCU calculou a alíquota de referência em 11,3% (Acórdão 2933/2026). Ela depende de resolução do Senado; sem resolução no prazo, vale o percentual do TCU. A CBS cobrada em 2027 fica 0,1 ponto abaixo da referência.',
    base: [FONTES.tcuCbs, FONTES.lc214],
  },
  {
    titulo: 'Alíquotas do Imposto Seletivo',
    texto: 'A MP 1.399/2026 fixou as alíquotas de 2027, com efeitos a partir de 2/2/2027. Uma medida provisória precisa ser convertida em lei pelo Congresso; os valores podem mudar.',
    base: [FONTES.mp1399],
  },
  {
    titulo: 'Split payment',
    texto: 'Previsto na LC 214/2025, começa de forma gradual e opcional. A data de obrigatoriedade depende de regulamentação da Receita Federal e do Comitê Gestor.',
    base: [FONTES.lc214],
  },
];

/** Relação com o que o Fiscow faz hoje. */
export const NO_FISCOW: string[] = [
  'A ferramenta Conferir impostos confere ICMS, PIS e COFINS. As conferências de PIS e COFINS valem para fatos até 31/12/2026.',
  'O Fiscow ainda não confere CBS, IBS nem Imposto Seletivo: essas regras entram quando as alíquotas estiverem definidas, sempre com dispositivo legal, vigência e fonte.',
  'Esta aba é material de consulta: nada dela entra nos cálculos.',
];
