# Spec 0024: Fiscow em qualquer tamanho de tela, entrada Parquet e várias entradas de uma vez

- **Status:** Implementada (v0.3.9) · **Data:** 2026-12-05
- **Origem:** pedido do usuário depois de usar o Fiscow num notebook:
  1. em telas menores, as opções do topo ficaram umas sobre as outras e a vaquinha da ajuda ficou
     grande e desproporcional: o Fiscow deve se adequar a qualquer tamanho de tela;
  2. trazer arquivos **Parquet** (por exemplo, os blocos do SPED já baixados em Parquets separados);
  3. trazer **várias entradas de uma vez**, escolhendo uma pasta, sem montar caixinha por caixinha.
  4. (depois de testar) uma entrada só na barra lateral, **Input**, com a origem escolhida no painel
     (XML, SPED `.txt`, Parquet, CSV ou banco de dados), para a barra não ficar cheia de opções.
- **Prioridade:** P1 (item 1 impede o uso em notebook), P2 (itens 2 e 3).

## 1. Qualquer tamanho de tela

### Problema medido
Numa janela de 1093 × 590 (notebook 1366 × 768 com escala de 125%), a barra superior não cabe
numa linha: o seletor **Processo / Dinheiro** fica por baixo de **Essencial / Especialista** e não
pode ser clicado; o nome do fluxo é cortado; as abas quebram em duas linhas. A vaquinha tem altura
fixa (96 px) e o painel de ajuda tem tamanho fixo (350 × 470 px), maior que parte da tela útil.

### Requisitos
- **R1.1** A barra superior nunca sobrepõe elementos, em nenhuma largura a partir de 640 px. Os
  elementos se reorganizam por faixas de largura da janela:
  | Largura | Comportamento |
  |---|---|
  | ≥ 1440 px | tudo numa linha (como hoje) |
  | < 1440 px | os controles do Estúdio (nome do fluxo, Processo / Dinheiro, Desfazer / Refazer, aviso de estado) passam para uma **segunda faixa** logo abaixo da barra |
  | < 1100 px | abas com rótulos curtos (Guias, Regras, Cadastros, Estúdio); **Dados locais** e **Dossiê** só com ícone |
  | < 860 px | logotipo sem o nome; **Executar** só com ícone; as abas rolam na horizontal se faltar espaço |
  Botões que ficam só com ícone mantêm o nome acessível (leitor de tela) e a dica ao passar o mouse.
- **R1.2** Nenhum texto da barra quebra em duas linhas.
- **R1.3** A vaquinha tem altura proporcional à janela, entre 48 e 96 px; o balão "Precisa de ajuda?"
  e o painel de ajuda nunca passam do tamanho da janela (largura e altura), com rolagem interna.
- **R1.4** Os passos do guia passo a passo continuam encontrando os elementos (atributos `data-tour`)
  em qualquer faixa de largura.
- **R1.5** Telas e janelas (Guias SPED, Regras, Cadastros, Dinheiro, Dossiê, Data Lake) são
  conferidas em 1093 × 590 e 1280 × 680; o que sobrepuser é corrigido.

### Cenários
- **Dado** a janela com 1093 px de largura, **quando** abro o Estúdio, **então** vejo Processo /
  Dinheiro na segunda faixa e consigo clicar em cada um.
- **Dado** a janela com 1440 px, **então** a barra fica numa linha só, como antes.
- **Dado** a janela com 590 px de altura, **então** a vaquinha tem no máximo 60 px de altura e o
  painel de ajuda cabe inteiro na janela.

## 2. Entrada Parquet

- **R2.1** Nova ferramenta de entrada **Arquivos Parquet** (`ingest_parquet`), na categoria Entrada
  de dados. Configuração: `source_path`, o caminho de **um arquivo `.parquet`** ou de **uma pasta**.
  - Pasta: lê todos os `.parquet` dela e das subpastas, como **uma tabela só** (o mesmo layout em
    vários arquivos, por exemplo partições). Colunas de partição no estilo `ano=2024/` viram colunas.
  - Os arquivos são lidos em ordem de caminho (sem diferenciar maiúsculas), na ordem das linhas de
    cada arquivo: a mesma pasta dá sempre a mesma tabela (Constituição: determinismo).
  - Arquivos com colunas diferentes se juntam pela união das colunas; o que falta fica vazio (nulo),
    nunca zero. Tipos compatíveis são alargados (ex.: inteiro + decimal → decimal).
- **R2.2** Somente leitura. Antes de ler, o Fiscow confere a assinatura do formato (`PAR1` no
  começo e no fim do arquivo); arquivo que não é Parquet gera mensagem clara, sem travar o fluxo.
  Limite de 20 milhões de linhas por caixa, com mensagem que orienta dividir a pasta.
- **R2.3** Rastreabilidade: o SHA-256 de cada arquivo lido entra no **manifesto da execução**; a
  **rota de tratamento** registra a origem "Arquivos Parquet", com o caminho, a quantidade de
  arquivos, linhas e um hash do lote (hash dos hashes, em ordem de caminho).
- **R2.4** No painel da caixa: escolher arquivo ou pasta (diálogo do Windows ou caminho digitado),
  **Conferir** mostra arquivos, linhas e colunas (nome e tipo) antes de executar.
- **R2.5** Glossário: verbete **Parquet**.

### Cenários
- **Dado** `C170.parquet` com 3 linhas, **quando** executo a caixa, **então** ela entrega as 3
  linhas, com as colunas e tipos do arquivo, e o manifesto traz o SHA-256 do arquivo.
- **Dado** uma pasta com `part-1.parquet` e `part-0.parquet`, **então** as linhas de `part-0` vêm
  antes das de `part-1`.
- **Dado** um `.txt` renomeado para `.parquet`, **então** a caixa avisa que o arquivo não é Parquet.

## 3. Várias entradas de uma vez

- **R3.1** Janela **Trazer vários de uma vez** (na barra Ferramentas, em Entrada de dados, e no
  Menu): escolher **uma pasta** ou **vários arquivos** Parquet.
- **R3.2** O Fiscow lista o que encontrou, **sem ler os dados** (só os metadados do Parquet):
  - cada arquivo `.parquet` no primeiro nível da pasta é **uma entrada**;
  - cada subpasta com arquivos Parquet (em qualquer profundidade) é **uma entrada** (a subpasta
    inteira, como em R2.1);
  - para cada entrada: nome, arquivos, linhas, colunas e tamanho; as ilegíveis aparecem com o motivo
    e ficam desmarcadas.
- **R3.3** O usuário marca as entradas (todas vêm marcadas) e confirma: o Fiscow cria **uma caixa
  Arquivos Parquet por entrada**, com o nome do arquivo ou da subpasta (ex.: `C170`, `0150`; o
  prefixo `chave=` de partição sai do nome), empilhadas na coluna de entradas do canvas, sem ligações.
  A criação é uma única ação de Desfazer.
- **R3.4** Pastas grandes: no máximo 500 entradas listadas, com aviso se houver mais.

### Cenários
- **Dado** uma pasta com `C100.parquet`, `C170.parquet` e a subpasta `0150/` com dois Parquets,
  **quando** escolho a pasta, **então** vejo 3 entradas (C100, C170, 0150) e, ao confirmar, 3 caixas.
- **Dado** que desmarco C100, **então** só C170 e 0150 viram caixas.
- **Dado** que crio as caixas e aperto Ctrl+Z, **então** as 3 caixas saem de uma vez.

## 4. Uma entrada só: Input

### Requisitos
- **R4.1** A categoria **Entrada de dados** da barra Ferramentas tem uma ferramenta só, **Input**
  (mais o botão "Trazer vários de uma vez..."). A busca acha o Input por "xml", "sped", "parquet",
  "csv", "banco" etc.
- **R4.2** O painel do Input começa por **De onde vêm os dados?**: XML (NF-e), SPED (.txt), Parquet,
  CSV e Banco de dados. Trocar a origem troca o tipo da caixa no backend (cada origem continua sendo
  uma etapa própria, com seu manifesto e sua rota), mantendo id, posição e ligações, num passo de
  Desfazer. Um Input novo começa como XML, com o lote de exemplo.
- **R4.3** Nova origem **CSV** (etapa `ingest_csv`): um `.csv` ou uma pasta (subpastas incluídas,
  uma tabela só, ordem de caminho). Separador automático (o mais frequente na primeira linha entre
  `;`, `,`, tabulação e `|`; empate → `;`) ou escolhido; codificação automática (UTF-8, senão
  Windows-1252) ou escolhida. **Todas as colunas entram como texto** (sem perder zeros à esquerda);
  vazio fica nulo; cabeçalhos vazios ou repetidos ganham nome único. Limite de 1 GB por caixa.
  SHA-256 de cada arquivo no manifesto; rota de tratamento com a origem "Arquivos CSV". Rota
  `POST /api/csv/inspect` para o "Conferir".
- **R4.4** Verbete **CSV** no glossário.

### Cenários
- **Dado** a barra Ferramentas, **então** Entrada de dados mostra só **Input**.
- **Dado** um Input ligado a um Filtro, **quando** troco a origem para CSV, **então** a ligação continua.
- **Dado** `vendas.csv` salvo pelo Excel (ponto e vírgula, Latin-1) com CNPJ `01234567000189`,
  **quando** confiro, **então** vejo "ponto e vírgula (;)", "Windows-1252 (Latin-1)" e o CNPJ com o zero.

## Fora de escopo
- Ler Parquet direto de nuvem (S3, Azure) ou por rede: o Fiscow é local-first.
- Várias entradas de uma vez para SPED `.txt` e XML (cada caixa SPED precisa de um registro; os XMLs
  já entram por pasta numa caixa só). Pode vir numa próxima mudança.

## Testes
- Backend: leitura de arquivo e pasta (ordem, partições, união de colunas, nulos), assinatura
  inválida, limite de linhas, listagem de pasta (entradas, nomes, ilegíveis, limite), manifesto e
  rota de tratamento, rota da API.
- Frontend: faixas da barra superior (segunda faixa, rótulos curtos, nomes acessíveis), tamanho da
  vaquinha, janela de várias entradas (marcar, desmarcar, criar caixas, desfazer).
- Input: seletor de origem (cinco origens, troca mantendo id e posição), barra só com Input, busca,
  painel CSV; CSV no backend (separador, BOM, Latin-1, cabeçalhos, pasta, erros, fluxo, API).
- Conferência visual em 1093 × 590, 1280 × 680 e 1440 × 900, claro e escuro.
