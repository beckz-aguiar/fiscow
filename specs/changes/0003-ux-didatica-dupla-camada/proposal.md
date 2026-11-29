# Proposta 0003: UX didática em dupla camada (Essencial × Especialista)

- **Status:** Aprovada para especificação
- **Data:** 2026-11-29
- **Capacidades afetadas:** todas as telas

## Problema

A interface atual foi desenhada a partir da engine: as caixas da paleta se chamam "XML", "Filtro",
"Regra" e "SQL", os nós mostram `✕ 3 excl.` e as colunas aparecem como `cst_icms` e `v_bc_icms`. Para
o auditor isso funciona, mas o leigo não sabe por onde começar nem o que significa o resultado.

## Proposta: 8 melhorias, por ordem de impacto e esforço

| # | Melhoria | Para quem | Esforço |
|---|---|---|---|
| U1 | **Seletor de modo Essencial / Especialista** na barra superior. O modo Essencial esconde SQL e YAML, usa rótulos amigáveis e mostra resumos em frases. O modo Especialista mostra códigos e dados brutos. | Ambos | M |
| U2 | **Glossário central + `<Termo>`**: um componente que sublinha termos técnicos e mostra a definição simples, um exemplo e um link oficial. Também é usado nos cabeçalhos da tabela (`v_bc_icms` vira "Base de cálculo do ICMS", com o código visível no modo Especialista). | Leigo | P |
| U3 | **Narrativa de resultado por caixa**: além dos badges, cada nó executado ganha uma frase ("Das 5 notas, 1 foi separada porque estava cancelada"). As frases são geradas por template determinístico (sem IA) a partir de `NodeExecutionSummary`. | Leigo | P |
| U4 | **Trilhas prontas (templates de análise)**: "Conferir alíquotas de ICMS", "Achar notas canceladas escrituradas", "Explorar meu SPED". Montam o fluxo inteiro em um clique, com uma explicação de cada passo. | Leigo | M |
| U5 | **Linhagem visual do registro** (*data lineage*): ao clicar em uma linha da tabela, aparece o caminho que ela percorreu (XML → Filtro ✓ → Regra ⚠ divergência de R$ 2,40). Os excluídos mostram onde e por que saíram. | Ambos | M |
| U6 | **Funil de aprovação** no topo do painel de dados: barras horizontais mostrando entrada → aprovados → excluídos por motivo, clicáveis para filtrar. | Ambos | P |
| U7 | **Composição de valor** (cascata/waterfall) para divergências: valor do produto → base de cálculo → alíquota esperada × aplicada → ICMS esperado × destacado. | Ambos | M |
| U8 | **Estados vazios que ensinam + tour inicial** integrados à Vaquinha Guia ("Comece aqui: carregue o exemplo com 5 notas didáticas"). | Leigo | P |

A **árvore SPED** (Spec 0002) é a nona peça e segue os mesmos componentes (U1 e U2).

## Fora de escopo
- Internacionalização para outros idiomas (só deixamos os textos centralizados).
- Redesenho da identidade visual (os tokens atuais são mantidos).
