# Spec 0023: guia passo a passo, porquê do imposto a mais/a menos e registros numa tabela única

- **Status:** Implementada (v0.3.8, a publicar) · **Data:** 2026-12-04
- **Origem:** pedido do usuário, em três itens: (1) um guia dentro da ferramenta, aberto sozinho na
  primeira vez e que dá para fechar; (2) no Sankey, o porquê de ser imposto a mais ou a menos, como
  já acontece com a explicação da lei; (3) em Cadastros SPED, escolher quais registros consolidar
  (ex.: C170, D190, G110) numa tabela única, sem duplicar valores, para o Power BI.
- **Prioridade:** P2.

## 1. Guia passo a passo
- `frontend/src/features/tour/GuiaPassoAPasso.tsx`: dez passos; cada um destaca um elemento da tela
  (seletor CSS, atributos `data-tour` no `App.tsx`) com recorte iluminado e cartão ao lado, sem
  cobrir o alvo (embaixo, em cima, à direita ou à esquerda, o que couber). Sem alvo visível, o
  cartão fica no centro.
- Abre sozinho na primeira execução, **depois** da escolha do modo (Essencial/Especialista); começa
  pelo Estúdio, na visão Processo, onde estão as partes apresentadas.
- Fechar: botão **Fechar guia**, o X ou **Esc**; setas do teclado navegam. Clicar fora não fecha.
- Fechar ou concluir grava `fiscow.tour.v1` no `localStorage`; sem armazenamento, o guia não insiste.
- **Menu → Guia passo a passo** reabre.

## 2. Por que é imposto a mais ou a menos
- `GET /api/runs/{run_id}/dinheiro/porque?no=&filtros=` → `list[ExplicacaoDiferenca]`, a partir das
  fatias do Raio-X. As fatias passam a guardar `base_calculo`, `aliquota_aplicada` e
  `aliquota_esperada` da conferência; um cache de versão anterior (sem essas colunas) é recalculado.
- Agrupa os itens a mais/a menos do nó por tributo, situação e regra e monta uma frase
  determinística: valores na nota e pela regra, diferença, e a causa quando dá para saber:
  - alíquotas diferentes: "A nota usou 20% sobre a base de R$ 2.000,00; a regra manda 18%.";
  - mesma alíquota: "o valor destacado não é a base vezes a alíquota: a conta da nota não fecha.";
  - com mais de um item, um exemplo (a primeira nota e item, em ordem estável).
- Na visão Dinheiro, o quadro **Por que é imposto a mais/a menos** fica nos detalhes do nó, logo
  depois da explicação da situação, com a **base legal** da regra (abre a regra por cima).
- Sem IA, sem rede: mesma execução, mesmas frases.

## 3. Registros consolidados numa tabela única (Cadastros SPED)
Revisado depois do teste do usuário: a escolha vem **depois** de trazer os arquivos (o Fiscow mostra
os registros que eles têm) e os escolhidos vão para **uma tabela só**, no formato da consulta de
referência do usuário (análise de operações em DuckDB), para o Power BI.

### Entrada
- Ao juntar um arquivo, além do bloco 0, `app/engine/cadastros_consolidacao.py::ler_linhas` guarda
  na tabela `linhas(sha, linha, registro, pai, estab, raw)` cada linha (menos X001, X990 e bloco 9),
  em lotes: `pai` = número da linha do último registro um nível acima; `estab` = CNPJ do 0000 ou,
  na EFD-Contribuições, do 0140 / X010 do bloco. `linhas_lidas(sha)` marca o que foi lido. O
  arquivo enviado pela interface pode ser apagado: a consolidação usa só a base.
- Arquivo que entrou numa versão anterior (sem linhas): ao trazê-lo de novo, as linhas são lidas
  (`atualizados`); o resumo traz `arquivos_sem_registros`.
- Medido: arquivo de 60 MB (420 mil linhas) entra em ~2 s e a base cresce ~15 MB.

### Escolha
- O resumo traz `registros_disponiveis` (registro, nome, bloco, escriturações, arquivos e linhas,
  só arquivos vigentes). A aba **Registros consolidados** lista por bloco, com caixas de marcar;
  vêm marcados os da consulta de referência que existirem (C170, C190, C590, D190, D590, G110).
  Depois de trazer arquivos novos, a página abre nessa aba.
- `POST /api/cadastros/consolidar {registros}` (códigos `^[0-9A-Z]{4}$`, só os disponíveis; vazio
  desfaz) → `Consolidacao` (por Base: linhas do SPED, linhas da tabela, duplicadas).

### A tabela (`consolidado` na base)
- Colunas comuns: `Base`, `Escrituracao`, `CNPJ`, `Ano`, `Mes`, `Periodo`, `Entrada_Saida`
  (IND_OPER do registro ou do pai), `CFOP`, `CST_ICMS`, `ALIQ_ICMS/ST/IPI`, `VL_ITEM` (VL_ITEM ou
  VL_OPR), `VL_DESC`, `VL_BC_ICMS`, `VL_ICMS` (G110: ICMS_APROP), `VL_BC_ICMS_ST`, `VL_ICMS_ST`,
  `VL_BC_IPI`, `VL_IPI`, `COD_PART`, `NOME`, `CNPJ_Participante`, `COD_ITEM`, `DESCR_ITEM`,
  `COD_CTA`, `NOME_CTA`, `Nacional_Internacional` (CFOP 3xxx/7xxx), `UF_Filial`, `COD_MUN_Filial`,
  `Municipio_Origem/Destino` (código IBGE, pela entrada/saída) e `Linhas_Origem`.
- Campos com prefixo: `<REG>F_<CAMPO>` do registro e do pai; `0150F_*`, `0200F_*` e `0500F_*` pelo
  código do participante, do item e da conta, no mesmo arquivo e estabelecimento (o 0500 pela posição
  do Guia Prático, porque o leiaute embutido está incompleto).
- Agrupamento: C170 por IND_OPER, COD_SIT, participante, DT_DOC, DT_E_S, NUM_ITEM, item, CFOP, CST,
  alíquotas, CST_IPI e conta; C190 por IND_OPER, COD_SIT, participante, datas, CST, CFOP e alíquota;
  C590/D590 pelo documento + CFOP + CST + alíquota; D190 por participante, conta e IND_FRT + CST,
  CFOP e alíquota; G110 por estabelecimento e mês; demais registros pelas colunas que não são valor
  (linhas iguais viram uma). Sempre por Base, escrituração, CNPJ, Ano e Mes. Soma: campos `dinheiro`
  e quantidades `decimal` (não alíquotas nem indicadores). Outros campos: o valor quando é o mesmo
  no grupo; vazio quando o grupo junta valores diferentes.
- Sem duplicar: valores em reais do pai só na 1ª linha de cada documento (menor número de linha, por
  arquivo e pai), em cada Base; documento (C100, C500, D100, D500, pelas chaves da consulta) que está
  na EFD ICMS/IPI fica de fora na EFD-Contribuições (registros sem documento: a mesma linha); só
  arquivos vigentes.
- Determinística: ordem por Base (código), escrituração (ICMS/IPI antes), CNPJ, período, arquivo e
  linha. Refeita quando arquivos entram ou saem; limpar a base apaga. Medido: 420 mil linhas
  (C100/C170/C190) consolidadas em ~7 s.
- Leitura: `GET /api/cadastros/consolidado?busca=&base=&offset=&limit=&revelar=` (títulos das colunas
  do Guia Prático), `.../csv` (vírgula decimal). CPF (`0150F_CPF` e outros campos pessoais do
  leiaute) mascarado salvo pedido. Data Lake: `cadastros_registros_consolidados`, com a rota.
- Verbete novo: **Tabela consolidada**.
- Os SPEDs de exemplo (`scripts/gerar_exemplo_cadastros.py`) passaram a ter notas fictícias
  (C100/C170/C190; na EFD-Contribuições, abaixo do C010 de cada estabelecimento).

## Testes
- `backend/tests/test_raiox_sped.py::test_porque_a_mais_e_a_menos_explica_a_conta`.
- `backend/tests/test_cadastros_sped.py`: registros encontrados; totais iguais aos dos arquivos;
  cabeçalho só na 1ª linha; nota nas duas escriturações uma vez; agrupamento como a consulta (duas
  notas na mesma combinação); CPF mascarado; determinismo; tabela refeita ao entrar/sair arquivo e
  com a retificadora; arquivo de versão anterior; código inválido; API, CSV e Lake.
- `frontend/src/features/dinheiro/dinheiro.test.tsx` (quadro do porquê),
  `frontend/src/features/cadastros/cadastros.test.tsx` (escolha depois de trazer os arquivos e tabela única),
  `frontend/src/features/tour/guia.test.tsx` (navegação, Esc, lembrar que foi visto).
