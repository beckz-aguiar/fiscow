# Proposta 0017 — Raio-X do imposto: o caminho do dinheiro em Sankey

- **Status:** Proposta · **Data:** 2026-11-30 · **Prioridade:** P1 (reprioriza a 0.3, a pedido do usuário)
- **Spec:** [spec.md](spec.md)

## Problema
O Fiscow é correto e auditável, mas quem não conhece o processo fiscal não consegue **ver** o
resultado. O canvas mostra *como* os dados são tratados (o método); falta mostrar, de forma
imediata, *para onde vai cada real* da nota, *qual tributação foi aplicada* e *se ela está certa*.

## Proposta
Uma segunda visão da análise, com o mesmo destaque do canvas: um **diagrama de Sankey** que parte
do valor total das notas e se divide em mercadoria, impostos "por dentro" e "por fora", cada faixa
com a **regra aplicada** (clicável, na versão usada no cálculo) e a **situação** da conferência.
O usuário sobe as notas, responde no máximo duas perguntas didáticas (só na primeira vez por
empresa) e vê o gráfico, sem montar fluxo. O gráfico também mostra **como deveria ser** pela regra e
a **comparação** entre os dois.

Junto, a aba "Guias SPED" é separada em duas: **Guias SPED** (como preencher o arquivo) e
**Regras tributárias** (quanto o imposto deveria ser e por quê), para onde os links das faixas levam.

## Valor
- Didática: o leigo entende em segundos que o imposto está dentro do preço e onde há diferença.
- Confiança: cada faixa tem regra com fonte, versão e um processo auditável por trás (o canvas).
- Diferenciação: nenhuma ferramenta mostra a nota fiscal assim.

## Fora de escopo (desta mudança)
- Simulação de oportunidades e créditos (cenários hipotéticos): fase seguinte.
- Conciliação entre fontes (XML × SPED × apuração × guia paga).
- Conferência de IBS/CBS (aguarda alíquotas definitivas); o leiaute já é previsto.
