# Capacidade: Raio-X do imposto (visão Dinheiro)

> Verdade atual do Fiscow (origem: [Spec 0017](../changes/0017-raio-x-do-imposto/spec.md)).
> Cada cenário abaixo tem teste automatizado; a coluna "Teste" aponta onde.

## O que faz

Mostra, num diagrama de Sankey, para onde vai cada real das notas fiscais (XML) ou dos itens do
SPED (C170), enviados pela mesma entrada (Spec 0019); com os dois, também concilia as notas com a escrituração: grupo → composição do valor → tributo e regra → situação da conferência. É uma segunda
visão da mesma execução do Estúdio (Processo × Dinheiro), determinística e auditável.

## Cenários

| # | Dado / Quando / Então | Teste |
|---|---|---|
| 1 | Dado um lote de notas, quando o usuário as envia, então o Fiscow deduz empresa, CRT e alíquotas e pergunta só o que falta (no máximo duas perguntas), uma vez por empresa | `backend/tests/test_raiox_api.py`, `frontend/src/features/dinheiro/dinheiro.test.tsx` |
| 2 | Dada uma sugestão (ex.: PIS de 1,65% → Lucro Real), então ela aparece marcada com o motivo e só vale depois da escolha do usuário | `dinheiro.test.tsx` |
| 3 | Dado o fluxo automático, então ele confere ICMS (interestadual, com 4% dos importados, e interno pela alíquota geral dos 27 estados), o cálculo de IPI, ICMS-ST e FCP e PIS/COFINS conforme o regime; com "Não sei", PIS/COFINS ficam "aguardando o regime"; no Simples, "recolhido no DAS" | `test_raiox_api.py` |
| 4 | Dada uma nota, então as fatias somam o total: mercadoria líquida (desconto e desoneração deduzida), tributos por dentro, por fora e acréscimos; o que sobra é "não explicado" | `test_raiox_fatias.py` |
| 5 | Dado um campo ausente, então não há faixa (o vazio não vira zero) e o resumo conta o item | `test_raiox_fatias.py` |
| 6 | Dado o cenário "Como deveria ser", então os impostos vêm da regra e o preço fica fixo (muda o "valor sem tributos") | `test_raiox_fatias.py`, `test_raiox_layout.py` |
| 7 | Dado o cenário "Comparar", então o total das notas não muda e só as faixas tributo → situação mostram a parte comum e a diferença | `test_raiox_layout.py`, `dinheiro.test.tsx` |
| 8 | Dado o mesmo lote, então o desenho é idêntico (layout determinístico no backend, ids estáveis entre cenários, colunas que fecham, sem sobreposição, "Outros" acima de 12 grupos) | `test_raiox_layout.py` |
| 9 | Dada uma faixa com regra, então a regra abre por cima da análise na versão usada no cálculo e avisa se mudou depois | `test_raiox_api.py`, `dinheiro.test.tsx` |
| 10 | Dada a entrada pelo SPED (C170), então os nós trazem o campo de origem e o link abre o campo exato no Guia SPED | `test_raiox_api.py`, `dinheiro.test.tsx` |
| 11 | Dada uma situação de diferença, então a tela e o Dossiê mostram a mesma orientação, com fontes | `test_raiox_api.py`, `dinheiro.test.tsx` |
| 12 | Dado um item em "Entender esta linha", então aparece o Sankey do item; sem notas no fluxo, voltam as barras | `dinheiro.test.tsx` |
| 13 | Dado o Dossiê, então a seção "Caminho do dinheiro" traz o Sankey (SVG) e um exemplo de antes e depois por tipo de diferença | `test_raiox_api.py`, `test_dossier_visual.py` |
| 15 | Dado um lote só com TXT do SPED, então a empresa vem do 0000, o regime do 0110 (como sugestão) e o gráfico sai dos itens (C170) de uma escrituração, com uma entrada por arquivo e Unir tabelas | `test_raiox_sped.py` |
| 16 | Dados XML e SPED da empresa no mesmo lote, então o gráfico vem das notas e a conciliação XML × SPED mostra confere, valores diferentes, situação diferente, só no XML e só no SPED, com os campos e os itens que diferem | `test_raiox_sped.py`, `conciliacao.test.tsx` |
| 14 | Dado o gráfico, então ele abre ajustado à tela e o zoom (botões ou Ctrl + roda) amplia com rolagem e arrasto | `dinheiro.test.tsx` |

## Desempenho (máquina de referência i5-10400F, 16 GB; `scripts/benchmark_raiox.py`)

| Lote | Até o primeiro gráfico |
|---|---|
| 1 nota | 0,55 s |
| 1.000 notas (5.000 itens), arquivos recém-criados | 4,5 s |
| 1.000 notas, arquivos já lidos antes | cerca de 2,6 s |

## Limites conhecidos

- ICMS interno pela alíquota geral de cada estado: produtos com alíquota própria e benefícios
  fiscais aparecem como diferença a analisar. IPI, ICMS-ST e FCP: só o cálculo (base × alíquota
  informada), não a alíquota do produto. DIFAL e II: só informativos.
- Pelo SPED, frete, seguro e o total do documento (C100) não entram; não há "não explicado".
- Simulação de oportunidades: ainda não. Conciliação: XML × SPED (C100/C170), ainda sem SPED × SPED nem apuração (C190/E110).
