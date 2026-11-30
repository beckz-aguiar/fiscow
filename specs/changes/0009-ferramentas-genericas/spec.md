# Spec 0009: Ferramentas genéricas, barra Ferramentas e padrão de configuração (v0.2.3)

- **Status:** Implementada (v0.2.3) · **Data:** 2026-11-30
- **Origem:** pedido do usuário para a 0.2.3 (11 itens). Restrições: preservar o que funciona, não
  replicar Alteryx/KNIME nem copiar sua identidade, não criar regras fiscais nas ferramentas
  genéricas, não tocar em SPED/regras fiscais, só dados sintéticos nos testes, sem dependências novas.

| Item | História |
|---|---|
| 1. "Caixas" → "Ferramentas" | H1 |
| 2.1 Fórmula / criar colunas | H2 |
| 2.2 Selecionar colunas | H2 |
| 2.3 Ordenar | H2 |
| 2.4 Ranking | H2 |
| 2.5 Limpeza de dados | H2 |
| 2.6 Filtro com E/OU e operadores por tipo | H2 |
| 2.7 Agregação configurável | H2 |
| 3. Padrão de configuração | H3 |
| 4. Barra lateral por categorias | H4 |
| 5. Busca de ferramentas | H5 |
| 6. Execução em sequência | H6 |
| 7. Várias guias independentes | H7 |
| 8. Desempenho | H8 |
| 9–11. Sem SPED/regra fiscal; versão 0.2.3; publicação | — |

## Decisões
- **Empates no Ranking:** o usuário escolhe (Competição, padrão; Densa; Sequencial).
- **Linguagem da Fórmula:** estilo de planilha em pt-BR: `[coluna]`, `;` entre argumentos, vírgula
  decimal, funções em português. Tokenizador e analisador próprios geram expressões Polars:
  **nada de `eval`**, nada de SQL, sem rede ou aleatoriedade.
- **Conversão de tipos sem perda silenciosa:** trocar o tipo (Selecionar colunas, Fórmula) nunca
  apaga valores; se algum não converte, a execução para e mostra exemplos.
- **Limpeza transparente:** nada automático. Linhas removidas (vazias ou duplicadas) vão para
  Excluídos com o motivo, como no Filtro.
- **Compatibilidade:** Filtro sem `logica` = E (como antes). Agregação sem `agregacoes` mantém os
  "totais padrão das notas" (modo clássico). Fluxos salvos em versões anteriores abrem e rodam iguais.
- **Filtro e tipos:** o valor digitado é convertido para o tipo da coluna (números com vírgula
  decimal, datas dd/mm/aaaa ou aaaa-mm-dd, Verdadeiro/Falso). Valor que não converte gera erro claro
  em vez de comparação falsa. A conferência de alíquotas (regras fiscais) **não** usa essa conversão.
- **Colunas de entrada:** vêm da última execução (só o esquema, sem ler os dados) ou, sob demanda
  ("Carregar colunas"), de uma prévia que executa só as etapas anteriores numa pasta temporária.
- **Desempenho:** a arquitetura atual (cada etapa materializa o resultado e grava no DuckDB da
  execução) foi mantida; não houve refatoração para streaming (fora do escopo, ver Pendências).

## Histórias

### H1: Ferramentas
- Todo texto visível que dizia "caixa(s)" passa a "ferramenta(s)" (Estúdio, ajuda da Vaquinha,
  inspetor, mensagens de erro, glossário, trilhas, Guia do Usuário). Nomes internos não mudam.

### H2: Ferramentas novas e ampliadas
- **Fórmula:** nome, tipo (automático ou escolhido), expressão. Funções: SE, E, OU, NAO, CONCATENAR,
  MAIUSCULA, MINUSCULA, ARRUMAR, ESQUERDA, DIREITA, TAMANHO, CONTEM, SUBSTITUIR, TEXTO, NUMERO,
  ARRED, ABS, VAZIO, NULO. Uma fórmula pode usar a coluna criada pela anterior. Divisão por zero
  resulta em valor ausente. Exemplos prontos: valor fixo, conta entre colunas, condição, juntar textos.
- **Selecionar colunas:** manter/remover, reordenar, renomear, trocar tipo, busca por nome, marcar
  todas/nenhuma; opção de manter colunas novas que surgirem depois.
- **Ordenar:** vários critérios com prioridade e direção; estável; ausentes no fim.
- **Ranking:** coluna, direção, nome da coluna de posição, geral ou por grupos, modo de empate.
  Não muda a ordem das linhas; ausentes ficam sem posição.
- **Limpeza de dados:** remover espaços, maiúsculas/minúsculas, substituir (exato ou trecho), vazio
  → ausente, preencher ausentes, remover linhas vazias, remover duplicadas; por coluna; na ordem da
  lista; cada tratamento mostra em linguagem simples o que fará.
- **Filtro:** E/OU; colunas reais da entrada; operadores conforme o tipo da coluna.
- **Agregação:** agrupar por colunas da entrada; cálculos soma, contagem, contagem de distintos,
  média, mínimo, máximo, com nome do resultado; modo clássico preservado.

### H3: Padrão de configuração
- Cabeçalho com ícone, nome e descrição curta; colunas que chegam (com a origem); parâmetros;
  validação; **Aplicar/Cancelar**.
- A edição é um rascunho: nada muda no fluxo até Aplicar; Cancelar volta ao salvo; "Alterações não
  aplicadas" sinaliza o rascunho. Ao aplicar, o backend confere com as colunas reais; com erro, a
  configuração anterior (válida) é mantida e as mensagens explicam o problema.
- Ferramenta com configuração incompleta mostra o selo **Configurar** no canvas.

### H4: Barra Ferramentas
- Categorias: Entrada de dados, Preparação, Organização, Fórmulas, Análise, Conferência fiscal, Saída
  e relatórios, Anotações. Recolhíveis (lembradas), nenhuma vazia, rolagem interna, dicas ao passar
  o mouse, destaque discreto da ferramenta selecionada, e a barra pode virar uma faixa de ícones.

### H5: Busca
- Campo "Buscar ferramenta..." acima das categorias; procura no nome, descrição, categoria e
  sinônimos, sem diferenciar acentos ("rank" acha Ranking); Esc ou "x" limpa e restaura a lista;
  Enter com um único resultado adiciona; buscar não altera o fluxo.

### H6: Execução em sequência
- Cada ferramenta lê a saída da anterior e grava a própria; nenhuma altera etapas anteriores.
  Erros dizem qual ferramenta e o que corrigir (HTTP 400 com a mensagem).

### H7: Guias independentes
- As ferramentas e suas configurações ficam no fluxo da guia; trocar de guia não mistura nada.

### H8: Desempenho
- Medição com dados sintéticos (cadeia completa de 8 etapas, i5-10400F, 16 GB): 99,5 MB / 1,1 mi de linhas em 6,9 s com pico de 1,4 GB; 1,0 GB / 4,9 mi de linhas em 38,6 s com pico de 6,9 GB (leitura do SQLite: 24,2 s). O conector SQLite limita a 5 mi de linhas (0.2.2).

## Pendências
- **Streaming / processamento em partes:** com ~1 GB a memória cresce (cada etapa materializa o
  resultado). Reduzir isso exige mudar a arquitetura do executor (LazyFrame/streaming ou DuckDB do
  início ao fim), decisão técnica a tomar à parte.
- **Fórmulas de data** (diferença entre datas, mês, ano) e funções adicionais: definir a lista.
- **Junção/combinação de tabelas** (join/union) não fazia parte do escopo.
