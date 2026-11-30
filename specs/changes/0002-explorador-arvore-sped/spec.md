# Spec 0002: Parser SPED e Explorador visual em árvore

## Contexto de domínio (para quem não é da área)

Um arquivo SPED é como um **livro com capítulos (blocos), seções (registros pai) e parágrafos
(registros filho)**. Cada linha começa com um código de registro (`C100`, `C170`...), e o
**Guia Prático** da Receita define o **nível** de cada código. A primeira linha (`0000`, nível 0) é
a capa, as linhas `X001` abrem os blocos (nível 1) e assim por diante. O pai de uma linha é **a linha
anterior mais próxima com nível menor**.

```text
0000  Abertura do arquivo (empresa, período)            nível 0
├─ 0001  Abertura do Bloco 0                            nível 1
│  ├─ 0150  Participante (cliente/fornecedor)           nível 2
│  └─ 0200  Produto                                     nível 2
├─ C001  Abertura do Bloco C                            nível 1
│  └─ C100  Nota fiscal                                 nível 2
│     ├─ C170  Item da nota                             nível 3
│     └─ C190  Resumo por CST/CFOP/alíquota             nível 3
├─ C990  Encerramento do Bloco C                        nível 1
└─ 9999  Encerramento do arquivo                        nível 0
```

## Histórias de usuário

### H1: Entender o arquivo de relance (P1, MVP)
**Como** empresário leigo, **quero** abrir um SPED e ver um mapa dos blocos com frases simples,
**para** entender o que a minha empresa declarou.

**Cenários**
1. **Dado** um arquivo EFD ICMS/IPI válido, **Quando** abro no Explorador, **Então** vejo um cartão
   por bloco presente, com nome amigável ("Bloco C: Notas fiscais de mercadorias"), a contagem dos
   principais registros em linguagem natural e um ícone de status (✓ íntegro / ⚠ alertas).
2. **Dado** o mapa, **Quando** clico em um bloco, **Então** a árvore abre já expandida nesse bloco.

### H2: Navegar pais e filhos (P1, MVP)
**Como** auditor, **quero** expandir uma nota C100 e ver seus C170 e C190, **para** conferir a
composição da nota.

**Cenários**
1. **Dado** um C100 com 3 itens, **Quando** expando, **Então** vejo os 3 C170 e os C190 na ordem
   original, cada um com um rótulo legível ("Item 2: PARAFUSO M6, R$ 1.234,56").
2. **Dado** um arquivo com mais de 1 milhão de linhas, **Quando** expando qualquer nó, **Então** os
   filhos aparecem em menos de 300 ms (carregamento sob demanda e lista virtualizada).
3. **Dado** um nó selecionado, **Quando** uso as setas ←/→/↑/↓, **Então** navego e expando ou
   recolho pelo teclado (padrão ARIA *treeview*).
4. **Dado** a busca "chave 3524...", "C170 NCM 7318" ou "linha 15234", **Então** a árvore expande o
   caminho até cada resultado e o destaca.

### H3: Entender um registro (P1)
**Cenários**
1. **Dado** um C170 selecionado, **Então** a Ficha mostra cada campo com o nome oficial (`VL_ITEM`),
   o nome amigável ("Valor do item"), uma explicação de uma frase, o valor formatado em pt-BR e, no
   Modo Especialista, a linha bruta `|C170|...|` e o número da linha.
2. **Dado** um campo com código (CFOP, CST, NCM), **Então** o código tem uma dica com o significado
   vinda do glossário e das tabelas declarativas.

### H4: Ver problemas estruturais na árvore (P2)
**Cenários**
1. **Dado** um C170 sem C100 antes dele no bloco, **Então** ele aparece sob o pai real (ex.: C001)
   com o selo ⚠ e a explicação "Este item não está ligado a nenhuma nota".
   *Decisão de implementação:* manter o registro na posição real em vez de um nó virtual, porque
   isso mostra ao usuário onde a linha está de fato no arquivo.
2. **Dado** um 9900 que declara `C170 = 100`, mas o arquivo tem 98 linhas C170, **Então** o mapa e o
   nó 9900 mostram a divergência.
3. **Dado** um C100 cuja soma dos C190 (`VL_OPR`) difere de `VL_DOC` em mais de R$ 0,01, **Então**
   o C100 recebe o selo ⚠ com os dois valores.
4. **Dado** os selos de um nó filho, **Então** o pai mostra um contador agregado ("2 alertas abaixo").

### H5: Usar o SPED no fluxo (P2)
**Cenários**
1. **Dado** a caixa "Importar SPED" no canvas, **Quando** executo, **Então** ela produz tabelas por
   registro com as colunas `arquivo`, `linha`, `linha_pai`, `reg` e os campos nomeados, disponíveis
   para Filtro, Regra, SQL e Data Lake.
2. **Dado** um C100 com `CHV_NFE` presente em um lote de XML importado, **Então** a Ficha oferece
   "Ver XML correspondente".

## Requisitos funcionais
- **RF-001**: O leiaute DEVE ser declarativo e versionado (`COD_VER` do registro 0000 escolhe o
  leiaute). Um leiaute desconhecido usa o mais próximo e emite um alerta.
- **RF-002**: O parser DEVE ler em streaming, com encoding `latin-1` como padrão (detecção de UTF-8
  com BOM) e sem carregar o arquivo inteiro como texto em memória.
- **RF-003**: A hierarquia DEVE ser montada por algoritmo de pilha a partir de `nivel`, em O(n).
- **RF-004**: O Explorador DEVE ser somente leitura.
- **RF-005**: Cada nó DEVE expor `linha` para rastreabilidade (Constituição, Art. V §3).
- **RF-006**: Campos que podem conter CPF (por exemplo, `0150.CPF`) DEVEM aparecer mascarados por
  padrão (Spec 0001, H4).
- **RF-007**: A API de árvore DEVE ser paginada: `GET /api/sped/{id}/nodes?parent=<linha>&offset&limit`.

## Requisitos não funcionais
- **RNF-001**: Arquivo de 1 GB processado em menos de 60 s em uma máquina de referência (8 GB de RAM,
  SSD), com pico de memória abaixo de 1,5 GB.
  *Medido na v0.1.1:* 1 milhão de linhas (123 MB) abre em 12,5 s, o que projeta cerca de 100 s por GB.
  A navegação (filhos, Ficha e busca) fica entre 56 e 82 ms. **Meta ainda não atingida.** O próximo
  passo é fazer o split dos campos de forma vetorizada (Polars) em vez de linha a linha em Python.
- **RNF-002**: A árvore é acessível por teclado e leitor de tela (`role="tree"`, `aria-expanded`,
  `aria-level`).
- **RNF-003**: Testes property-based garantem que nenhuma entrada malformada trava o parser.

## Entidades-chave
- **Leiaute**: versão, lista de registros (código, nome oficial, nome amigável, descrição simples,
  nível, ocorrência, pai esperado, campos).
- **NóSped**: linha, registro, nível, linha do pai, rótulo amigável, contagem de filhos, alertas.
- **AlertaEstrutural**: código, severidade, explicação simples, linhas envolvidas.

## Casos de borda
- Linhas em branco, linhas sem `|` final ou com `|` dentro de um campo.
- Arquivos com assinatura digital no final (bloco após o 9999).
- Dois arquivos do mesmo período (retificadora): mostrar ambos lado a lado é escopo futuro.

## Critérios de sucesso
- **CS-001**: Um usuário leigo em teste de usabilidade responde "quantas notas de entrada e de saída
  há no arquivo?" em menos de 1 minuto.
- **CS-002**: 100% das fixtures com inconsistências plantadas são sinalizadas.

## Glossário novo
| Termo | Explicação simples | Fonte oficial |
|---|---|---|
| EFD ICMS/IPI | Arquivo mensal em que a empresa informa ao Fisco suas notas, estoques e apuração de ICMS/IPI | Guia Prático EFD ICMS/IPI (Portal SPED) |
| Registro | Uma linha do arquivo SPED, identificada por um código como C100 | Guia Prático, Seção 2 |
| Nível hierárquico | A "profundidade" do registro: define quem é pai de quem | Guia Prático, Seção 2 |
| Bloco | Um capítulo do arquivo agrupando registros do mesmo assunto (0, B, C, D, E, G, H, K, 1, 9) | Guia Prático |
