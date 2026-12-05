<p align="center"><img src="img/00-logo.png" alt="Fiscow" width="380" /></p>

# Guia do Usuário: Fiscow

**Versão do guia:** 0.4.0 · **Aplica-se a:** Fiscow 0.4.0 para Windows

> O Fiscow ajuda a **revisar notas fiscais eletrônicas (NF-e)** e os arquivos do **SPED** de forma
> visual, explicando cada passo. Ele também **ensina** como as seis escriturações do SPED se organizam
> (EFD ICMS/IPI, EFD-Contribuições, ECD, ECF, EFD-Reinf e e-Financeira) e quais regras e alíquotas
> valem para cada uma, sempre a partir dos guias oficiais mais recentes. Ele roda **só no seu computador**: nenhum arquivo é enviado
> para a internet.
>
> O Fiscow **apoia** a revisão tributária e **não substitui** a análise de um contador ou advogado
> tributarista habilitado.

---

## Sumário

1. [Para quem é este guia](#1-para-quem-é-este-guia)
2. [Instalação](#2-instalação)
3. [Conhecendo a tela](#3-conhecendo-a-tela)
4. [Nomes simples e códigos oficiais](#4-nomes-simples-e-códigos-oficiais)
5. [Sua primeira análise em 1 minuto](#5-sua-primeira-análise-em-1-minuto)
6. [Conceitos essenciais](#6-conceitos-essenciais)
7. [As ferramentas](#7-as-ferramentas)
8. [Trazendo suas próprias notas fiscais](#8-trazendo-suas-próprias-notas-fiscais)
9. [Entendendo os resultados](#9-entendendo-os-resultados)
10. [Explorador SPED: o arquivo do Fisco em árvore](#10-explorador-sped-o-arquivo-do-fisco-em-árvore)
11. [Guias SPED e Regras tributárias](#11-guias-sped-e-regras-tributárias)
12. [Trilhas prontas](#12-trilhas-prontas)
13. [Perfil da empresa e oportunidades fiscais](#13-perfil-da-empresa-e-oportunidades-fiscais)
14. [Dossiê Executivo: o relatório final](#14-dossiê-executivo-o-relatório-final)
15. [Data Lake: guardar e compartilhar resultados](#15-data-lake-guardar-e-compartilhar-resultados)
16. [Salvar e reabrir fluxos](#16-salvar-e-reabrir-fluxos)
17. [Privacidade e onde ficam seus dados](#17-privacidade-e-onde-ficam-seus-dados)
18. [Problemas comuns](#18-problemas-comuns)
19. [Glossário](#19-glossário)
20. [Atualizar e desinstalar](#20-atualizar-e-desinstalar)

---

## 1. Para quem é este guia

| Se você é... | Comece por |
|---|---|
| **Empresário ou gestor** que quer entender os impostos da empresa | Seções [4](#4-nomes-simples-e-códigos-oficiais), [5](#5-sua-primeira-análise-em-1-minuto), [9](#9-entendendo-os-resultados), [11](#11-guias-sped-e-regras-tributárias) e [12](#12-trilhas-prontas) |
| **Estudante** de contabilidade ou direito tributário | Seções [5](#5-sua-primeira-análise-em-1-minuto) a [7](#7-as-ferramentas), [10](#10-explorador-sped-o-arquivo-do-fisco-em-árvore), [11](#11-guias-sped-e-regras-tributárias) e o [Glossário](#19-glossário) |
| **Auditor, contador ou analista fiscal** | Seções [7](#7-as-ferramentas) a [11](#11-guias-sped-e-regras-tributárias) e [15](#15-data-lake-guardar-e-compartilhar-resultados) |

Palavras técnicas aparecem em **negrito** na primeira vez e estão explicadas no
[Glossário](#19-glossário). Dentro do app, termos com **sublinhado pontilhado** mostram a explicação
quando você passa o mouse ou chega até eles com a tecla Tab.

---

## 2. Instalação

### Requisitos

- Windows 10 ou 11 (64 bits)
- Cerca de 600 MB livres em disco
- **Microsoft Edge WebView2**, que já vem no Windows 11 e na maioria dos Windows 10 atualizados
  (se faltar, baixe gratuitamente em *microsoft.com/edge/webview2*)
- **Não precisa** de internet, de permissão de administrador nem de Python ou Node instalados

### Qual arquivo baixar?

Na página de **Releases** do projeto há dois formatos. Escolha um:

| Arquivo | Quando usar |
|---|---|
| `Fiscow-0.4.0-setup.exe` (**Instalador**, recomendado) | Uso no dia a dia. Cria atalhos no Menu Iniciar (inclusive para este guia) e pode ser desinstalado pelo Windows. |
| `Fiscow-0.4.0-portable.zip` (**Portátil**) | Para testar sem instalar ou usar a partir de um pendrive ou pasta de rede. |

### Instalando (Instalador)

1. Dê duplo clique em `Fiscow-0.4.0-setup.exe`.
2. Se o Windows mostrar **"O Windows protegeu o computador"** (SmartScreen), clique em
   **Mais informações → Executar assim mesmo**. O aviso aparece porque o instalador ainda não tem
   assinatura digital de código, e não indica vírus. Se quiser, confira a integridade do arquivo
   (veja abaixo).
3. Siga o assistente (em português). A instalação é feita só para o seu usuário, em
   `%LOCALAPPDATA%\Programs\Fiscow`.
4. Marque **"Abrir o Fiscow agora"** e conclua.

### Ao abrir o Fiscow

Uma pequena tela com o logo e a versão aparece enquanto o programa carrega e some sozinha quando
a janela principal fica pronta.

Na primeira vez começa o **guia passo a passo**: um passeio pela tela em nove passos, destacando
cada parte (as áreas, as ferramentas, o canvas, Executar fluxo, Processo e Dinheiro, Dossiê e o
Menu). Use **Próximo** e
**Anterior** (ou as setas do teclado) e feche quando quiser em **Fechar guia** ou com **Esc**. Ele
não abre sozinho de novo; para rever, use **Menu → Guia passo a passo**.

### Usando a versão Portátil

1. Clique com o botão direito em `Fiscow-0.4.0-portable.zip` → **Extrair tudo...**
2. Abra a pasta extraída `Fiscow` e dê duplo clique em **`Fiscow.exe`**.

> ⚠️ Não execute o `Fiscow.exe` de dentro do `.zip` sem extrair, porque o programa não vai funcionar.

### Conferindo a integridade do download (opcional)

Cada release traz o arquivo `SHA256SUMS.txt`. Para conferir, abra o PowerShell na pasta do download
e rode:

```powershell
Get-FileHash .\Fiscow-0.4.0-setup.exe -Algorithm SHA256
```

O código exibido deve ser **idêntico** ao que está no `SHA256SUMS.txt`.

---

## 3. Conhecendo a tela

![Tela principal do Fiscow com os elementos numerados](img/01-tela-anotada.png)

*Tela principal depois de executar o fluxo de exemplo (tema claro).*

| Nº | Elemento | Para que serve |
|---|---|---|
| 1 | **Menu** | Criar, abrir e salvar fluxos, carregar o exemplo, abrir as **Trilhas prontas**, o **Perfil da empresa**, o **Data Lake**, o **Explorador SPED** e ligar ou desligar a Vaquinha Guia. |
| 2 | **Guias SPED / Regras tributárias / Cadastros SPED / Estúdio** | Alterna entre os **Guias SPED** (como preencher o arquivo do SPED), as **Regras tributárias** (alíquotas e conferências, com a base legal; veja a [seção 11](#11-guias-sped-e-regras-tributárias)), os **Cadastros SPED** (vários arquivos SPED numa base só; veja a [seção 10](#cadastros-sped-vários-arquivos-numa-base-só)) e o **Estúdio** (onde você monta e executa as análises). |
| 3 | **Desfazer / Refazer** | Desfaz ou refaz a última mudança no fluxo (também com Ctrl+Z e Ctrl+Y). Veja os [atalhos de teclado](#atalhos-de-teclado). |
| 4 | **Dados locais** | Selo de privacidade: explica onde ficam seus dados, mostra ou mascara CPF e apaga os dados de uma análise. |
| 5 | **Tema** | Alterna entre o tema claro e o escuro. A paleta (**Grafite e lima**, a padrão, ou **Clássica**) fica em **Menu → Aparência**. |
| 6 | **Executar fluxo** | Roda a análise inteira, ferramenta por ferramenta. |
| 7 | **Dossiê** | Abre o relatório final (habilitado depois de executar um fluxo que tenha a ferramenta de relatório). |
| 8 | **Ferramentas** | Lista por categorias, com busca ("Buscar ferramenta..."). Clique ou arraste uma ferramenta para o canvas. **Dados** abre ou fecha a tabela; **Excluir** remove a ferramenta selecionada. |
| 9 | **Canvas** | Onde fica o passo a passo da análise. Depois de executar, cada ferramenta mostra uma **frase explicando o resultado**. Use a roda do mouse para zoom e arraste o fundo para mover a visão. |
| 10 | **Painel de configuração** | Aparece ao clicar numa ferramenta: mostra o que ela faz, as opções e a base legal. Arraste a borda esquerda para alargar. |
| 11 | **Tabela de dados** | Mostra o resultado da ferramenta selecionada, com abas, busca, filtros e as ferramentas de explicação (veja a [seção 9](#9-entendendo-os-resultados)). |
| 12 | **Guias de fluxo** | Cada fluxo aberto fica numa guia; o **+** abre um fluxo novo (veja [vários fluxos ao mesmo tempo](#vários-fluxos-ao-mesmo-tempo)). |
| 13 | **Processo / Dinheiro** | Troca a visão: **Processo** mostra o passo a passo da análise no canvas; **Dinheiro** mostra o caminho do dinheiro das notas (veja [o caminho do dinheiro](#o-caminho-do-dinheiro-visão-dinheiro)). |

No canto inferior direito fica a **Vaquinha Guia 🐄**, sentadinha esperando. Passe o mouse e ela
pergunta, num balão, se você precisa de ajuda; clique nela: ela acena e abre uma ajuda rápida
por tópicos (inclusive os **atalhos de teclado**). Ao fechar a ajuda, ela volta a esperar sentada. A busca da ajuda também procura no glossário
(experimente digitar "CFOP").

![A Vaquinha Guia com o balão "Precisa de ajuda?"](img/16-vaquinha-sentada.png)

*A Vaquinha Guia. Se preferir, desligue-a em Menu.*

**Telas menores (notebooks).** A barra de cima se reorganiza conforme a largura da janela, sem
sobrepor nada: abaixo de 1440 px, o nome do fluxo, **Processo / Dinheiro** e **Desfazer / Refazer**
passam para uma segunda faixa logo abaixo; em janelas mais estreitas, as abas ganham nomes curtos
(Guias, Regras, Cadastros) e **Dados locais**, **Dossiê** e **Executar** ficam só com o ícone (passe
o mouse para ver o nome). A vaquinha e a ajuda também diminuem para caber na tela.

![Mesma tela no tema escuro](img/11-modo-escuro.png)

*O tema escuro, mais confortável para longas sessões.*

---

## 4. Nomes simples e códigos oficiais

O Fiscow tem uma tela só para todo mundo: ele usa nomes simples e explica cada resultado, mas
sempre mostra, ao lado, o código que o Fisco usa. Assim quem está aprendendo entende, e quem já
trabalha com isso encontra o que procura.

| Onde | O que aparece |
|---|---|
| Ferramentas | O nome simples ("Separar o que importa") e uma dica. No painel de cada ferramenta, **Detalhe técnico** mostra o nome técnico (Filtro Auditável, Regra YAML) e como ela funciona por dentro. |
| Resultado na ferramenta | Uma frase: *"4 de 6 seguiram. 2 foram separados..."* |
| Colunas da tabela | O nome simples ("Base de cálculo") e, embaixo, o nome oficial do documento: a tag do XML da NF-e (`ICMS.vBC`, `nNF`) ou o campo do Guia do SPED (`VL_DOC`, `C100.NUM_DOC`). |
| Situação da conferência | "Imposto a mais", "Conforme"...; o código (`DIVERGENTE_A_MAIOR`) aparece ao passar o mouse. |
| Explorador SPED | Cada campo com a explicação, a posição e o código do campo, o código por trás do valor e a **linha original do arquivo**. |
| Consulta avançada (SQL) | Disponível para todos, na categoria Fórmulas. |

![Tabela com o nome simples e o código oficial de cada coluna](img/03-nomes-e-codigos.png)

*Cada coluna mostra o nome simples e, embaixo, o código oficial.*

---

## 5. Sua primeira análise em 1 minuto

O Fiscow já abre com um **fluxo de exemplo** montado sobre 5 notas fiscais fictícias e didáticas
(uma venda interna, uma interestadual, uma remessa, uma nota cancelada e uma duplicada).

1. Clique em **▶ Executar fluxo**, no canto superior direito.
2. Leia a frase que aparece em cada ferramenta. Ela resume o que aconteceu ali.
3. Dê **duplo clique** em uma ferramenta para ver os dados dela na tabela de baixo.
4. Na tabela, alterne entre as abas **Resultantes** (o que seguiu adiante) e **Excluídos**. Na aba
   Excluídos, a coluna "Por que foi separado" explica o motivo de cada registro.
5. **Clique numa linha** da tabela: abre o painel **Entender esta linha**, com o caminho que ela
   percorreu e, nas conferências, a conta do imposto passo a passo.
6. Clique em **Dossiê** para ver o relatório final, pronto para salvar ou enviar.

Se o fluxo de exemplo sumir, use **Menu → Carregar exemplo (5 XMLs)** ou **Menu → Trilhas prontas**.

---

## 6. Conceitos essenciais

### Fluxo
Um **fluxo** é a sua receita de análise: uma sequência de ferramentas ligadas por setas. Os dados entram
pela primeira ferramenta e passam de uma para a outra, como numa linha de produção.

### Ferramenta
Cada **ferramenta** faz **uma** tarefa: ler notas, ler o SPED, separar, conferir uma regra, somar, gerar
relatório. Para ligar duas ferramentas, arraste a bolinha da **direita** de uma até a bolinha da
**esquerda** da outra.

### Resultantes e Excluídos (a Trilha de Exclusões)
O Fiscow **nunca apaga dados em silêncio**. Quando uma ferramenta separa um registro, ele vai para a lista
de **Excluídos** com o **motivo** anotado. Assim você e qualquer revisor conseguem ver exatamente o
que ficou de fora e por quê. Isso é a **trilha de auditoria**.

### Determinístico
Os mesmos arquivos com o mesmo fluxo **sempre** produzem o mesmo resultado. Não há inteligência
artificial nem sorteio nos cálculos, e as frases explicativas são montadas por modelos fixos, então
qualquer pessoa pode refazer a análise e chegar aos mesmos números. Valores em reais são calculados
com precisão exata de centavos.

### Base legal
As regras fiscais do Fiscow citam o **dispositivo legal** (lei, decreto ou artigo), o período de
**vigência** e a **fonte** onde o texto pode ser conferido (Planalto, Senado, Secretaria da Fazenda
ou Portal SPED). Você sempre sabe em que norma cada conferência se baseia.

A vigência é aplicada de verdade: cada nota é conferida pela regra que valia **na data de emissão**
(no SPED, a data do documento). Por exemplo, as regras de PIS e COFINS valem até 31/12/2026, porque
em 2027 essas contribuições dão lugar à CBS. Uma nota de 2027 não é conferida por elas e vai para os
**Excluídos** com o motivo.

### Dado ausente não vira zero
Se uma nota não informa a base de cálculo, a alíquota ou o valor do imposto (por exemplo, um item
isento), o Fiscow **não** supõe que o valor seja zero. O item aparece com o resultado **Dados
insuficientes**, fica fora dos totais da conferência e, no Dossiê, o campo vazio aparece como "—".

---

## 7. As ferramentas

A barra **Ferramentas**, à esquerda, organiza tudo por categoria: **Entrada de dados**,
**Preparação**, **Organização**, **Fórmulas**, **Análise**, **Conferência fiscal**, **Saída e
relatórios** e **Anotações**. Clique no nome da categoria para recolhê-la ou abri-la (o Fiscow lembra
a escolha); o botão no alto da barra a reduz a uma faixa só de ícones. Passe o mouse sobre uma
ferramenta para ver o que ela faz.

Em **Entrada de dados** há uma ferramenta só, o **Input**. Arraste-o para o canvas e, no painel da
direita, escolha em **De onde vêm os dados?** a origem: **XML (NF-e)**, **SPED (.txt)**, **Parquet**,
**CSV** ou **Banco de dados**. Trocar a origem mantém a caixinha no lugar e as ligações dela. Um Input
novo começa como XML, com o lote de exemplo.

![Barra Ferramentas com categorias e busca](img/25-barra-ferramentas.png)

### Buscando uma ferramenta
Digite no campo **Buscar ferramenta...** parte do nome, da descrição ou um sinônimo: `rank` mostra o
**Ranking**, `formula` (com ou sem acento) mostra a **Fórmula**, `duplicadas` mostra a **Limpeza de
dados**. Só aparecem as categorias com resultado. **Esc** ou o **x** limpam a busca e a lista volta
inteira; com um único resultado, **Enter** já adiciona a ferramenta. Buscar não mexe no fluxo.

### O que cada ferramenta faz
Entre parênteses, o título da ferramenta no canvas.

| Ferramenta | O que faz, em palavras simples | Exemplo de uso |
|---|---|---|
| **Input · XML (NF-e)** (Trazer notas fiscais) | Lê os arquivos XML das notas e faz um **check-up de integridade** automático. | Descobrir notas duplicadas, canceladas ou com numeração faltando. |
| **Input · SPED (.txt)** (Trazer arquivo SPED) | Lê o arquivo mensal do **SPED Fiscal** (EFD ICMS/IPI) ou do **SPED Contribuições** (EFD-Contribuições), reconhecendo qual é sozinho, e entrega a tabela de **um tipo de registro**, como os itens das notas (C170) ou os resumos (C190). | Somar o valor das operações por CFOP declarado ao Fisco. |
| **Input · Parquet** (Trazer arquivos Parquet) | Lê um arquivo `.parquet` ou uma pasta de Parquets (inclusive particionada) e entrega a tabela. | Levar ao fluxo os blocos SPED que você já tem em Parquet, como `C170.parquet`. |
| **Input · CSV** (Trazer planilha CSV) | Lê um arquivo `.csv` ou uma pasta de CSVs e entrega a tabela, com todas as colunas como texto. | Levar ao fluxo um relatório de vendas exportado do ERP. |
| **Input · Banco de dados** (Trazer de um banco de dados) | Lê uma tabela de um banco de dados SQLite, sem alterar nada nele. | Levar ao fluxo a tabela de notas exportada pelo sistema de gestão (ERP). |
| **Selecionar colunas** (Escolher colunas) | Mantém ou remove colunas, muda a ordem, renomeia e troca o tipo. Tem busca para tabelas com muitas colunas. | Ficar só com nota, item, CFOP e valor, renomeando `v_prod` para `valor`. |
| **Limpeza de dados** (Limpar os dados) | Aplica, na ordem da lista, só os tratamentos que você escolher: tirar espaços, padronizar maiúsculas, substituir valores, tratar vazios, remover linhas vazias ou duplicadas. | Transformar " sp " em "SP" antes de agrupar por estado. |
| **Unir tabelas** | Junta as linhas de duas ou mais tabelas, uma embaixo da outra, combinando as colunas pelo nome. Uma coluna que só existe numa das tabelas fica vazia nas linhas das outras. Opcionalmente, anota em `origem_etapa` de onde cada linha veio. | Juntar as notas de duas pastas (ou de dois bancos) antes de filtrar e conferir. |
| **Filtro** (Separar o que importa) | Deixa passar só o que atende às condições, combinadas com **E** (todas) ou **OU** (pelo menos uma). O resto vai para os Excluídos com o motivo. | Seguir apenas com notas **autorizadas** pela SEFAZ. |
| **Ordenar** (Ordenar linhas) | Ordena por uma ou mais colunas, cada uma crescente ou decrescente; a primeira manda e as seguintes desempatam. | Por UF e, dentro dela, do maior para o menor valor. |
| **Fórmula** (Calcular uma coluna) | Cria ou recalcula colunas com fórmulas no estilo das planilhas: contas, textos e condições. | `SE([v_prod] > 1000; "Alto"; "Normal")` |
| **Consulta SQL** (Consulta avançada) | Transforma os dados da ferramenta anterior com uma consulta somente de leitura (a tabela se chama `input`). | `SELECT ncm, SUM(v_prod) FROM input GROUP BY ncm` |
| **Agregação** (Resumir e somar) | Resume as linhas por grupo. Use os **totais padrão das notas** ou escolha os cálculos: soma, contagem, média, mínimo e máximo. | Total de ICMS e quantidade de notas por **CFOP**. |
| **Ranking** (Fazer um ranking) | Dá a posição de cada linha (1º, 2º...) pelo valor de uma coluna, geral ou por grupo. | Os produtos de maior valor em cada UF. |
| **Conferir impostos** (Conferir impostos) | Confere se o imposto (ICMS, PIS ou COFINS) bate com a alíquota prevista em lei. As regras e alíquotas ficam na aba **Regras tributárias**, onde podem ser editadas. | Verificar se as vendas internas em SP usaram ICMS de 18%, ou se o PIS do Lucro Real usou 1,65%. |
| **Tabela tratada (Lake)** (Salvar tabela tratada) | Grava o resultado da etapa anterior como **tabela tratada** no Data Lake, com a **rota de tratamento** ao lado: de onde os dados vieram e o que cada ferramenta fez. | Guardar as saídas de ICMS já conferidas para consultar depois. |
| **Planilha (CSV)** (Gerar planilha) | Gera uma planilha que abre no Excel em português. | Enviar a lista de divergências para o cliente. |
| **Dossiê** (Gerar relatório) | Monta o relatório final com resumo, rota de tratamento, memória de cálculo, tabelas tratadas, glossário e oportunidades. | Entregar o resultado da revisão. |
| **Anotação** | Um bloco de texto livre no canvas. | Registrar premissas: "Período analisado: jan a mar". |

As ferramentas de **Preparação**, **Organização**, **Fórmulas** e **Análise** são genéricas: servem
para qualquer tabela e não contêm regra fiscal. As conferências com base legal ficam em **Conferência
fiscal**.

### Configurando uma ferramenta
Clique na ferramenta e use o **painel da direita**. As ferramentas de preparação, organização,
fórmulas e análise seguem o mesmo padrão:

1. **Cabeçalho** com o ícone, o nome e o que a ferramenta faz.
2. **Colunas que chegam**: depois de executar o fluxo, aparecem sozinhas. Antes disso, clique em
   **Carregar colunas**: o Fiscow executa só as etapas anteriores, sem gravar nada, para descobrir
   as colunas e os tipos.
3. **Opções** da ferramenta, com as colunas reais em listas.
4. **Aplicar** grava a configuração; **Cancelar** volta ao que estava. Enquanto você não aplica, o
   painel mostra **Alterações não aplicadas** e o fluxo continua com a configuração anterior.
5. Se algo não estiver certo (coluna que não existe, fórmula com erro, nome repetido), o painel
   explica o problema e **a configuração anterior continua valendo** até você aplicar uma válida.

![Painel padrão de uma ferramenta, com Aplicar e Cancelar](img/26-painel-ferramenta.png)

Uma ferramenta nova, ou com configuração incompleta, mostra o selo **Configurar** no canvas.

Cada ferramenta lê o resultado da anterior e entrega o seu para a próxima; nenhuma altera as etapas
anteriores. Para ver o resultado de qualquer etapa, dê duplo clique nela.

#### Fórmula
Escreva a fórmula como numa planilha em português:

- Colunas entre colchetes: `[v_prod]`. Argumentos separados por **ponto e vírgula**. Decimais com
  **vírgula**: `[v_prod] * 0,18`.
- Exemplos: valor fixo `"Revisado"`; conta `[v_prod] - [v_desc]`; condição
  `SE([v_prod] > 1000; "Alto"; "Normal")`; juntar textos `CONCATENAR([uf_emit]; "-"; [uf_dest])`.
- Funções: SE, E, OU, NAO, CONCATENAR, MAIUSCULA, MINUSCULA, ARRUMAR, ESQUERDA, DIREITA, TAMANHO,
  CONTEM, SUBSTITUIR, TEXTO, NUMERO, ARRED, ABS, VAZIO e NULO. Use **+ Coluna…** e **+ Função…**
  para inseri-las sem digitar.
- Escolha o **tipo** da nova coluna ou deixe **automático**. Se algum valor não puder ser convertido,
  o Fiscow avisa com exemplos em vez de apagar o valor. Divisão por zero resulta em valor ausente.
- Uma fórmula pode usar a coluna criada pela fórmula de cima.

#### Ranking: empates
Com os valores 100, 90, 90 e 80:

| Modo | Posições | Quando usar |
|---|---|---|
| **Competição** (padrão) | 1, 2, 2, 4 | Como em campeonatos: empatados dividem a posição e a seguinte é pulada. |
| **Densa** | 1, 2, 2, 3 | Empatados dividem a posição, sem pular números. |
| **Sequencial** | 1, 2, 3, 4 | Cada linha ganha uma posição; no empate vale a ordem em que as linhas chegaram. |

#### Filtro: E e OU
Com **E**, a linha passa só se atender a **todas** as condições; com **OU**, basta **uma**. Os
operadores mudam conforme o tipo da coluna: "contém texto" só aparece para textos; "maior que" para
números e datas. Escreva números como `1500` ou `1.500,50` e datas como `31/12/2024`. Antes de
carregar as colunas, a lista sugere os campos usuais das notas (XML) e do SPED.

### Atalhos de teclado

| Atalho | O que faz |
|---|---|
| **Ctrl+Z** | Desfaz a última mudança no fluxo (mover, ligar, excluir, editar uma ferramenta...) |
| **Ctrl+Y** ou **Ctrl+Shift+Z** | Refaz o que foi desfeito |
| **Ctrl+C** / **Ctrl+X** / **Ctrl+V** | Copia, recorta e cola a ferramenta selecionada (a cópia ganha "(cópia)" no nome) |
| **Ctrl+D** | Duplica a ferramenta selecionada |
| **Delete** | Exclui a ferramenta ou a ligação selecionada |
| **Ctrl+S** | Salva o fluxo |
| **Esc** | Tira a seleção |

Para excluir uma ferramenta com o mouse, passe o mouse sobre ela e clique no **x** do canto:

![Botão x para excluir uma ferramenta](img/21-excluir-caixa.png)

Dentro de campos de texto, os atalhos funcionam no próprio texto. Com o painel **Entender esta
linha** aberto, **Ctrl+C** copia a linha inteira da tabela, com os títulos, pronta para colar no Excel.

---

## 8. Trazendo suas próprias notas fiscais

1. Clique na ferramenta **Trazer notas fiscais** no canvas.
2. No painel da direita, faça **uma** destas opções:
   - **Arraste** os arquivos `.xml` para a área pontilhada;
   - clique em **Escolher XMLs** e selecione os arquivos;
   - clique em **Abrir Pasta** para usar uma pasta inteira (inclusive de rede).
3. O Fiscow mostra na hora **quantos XMLs encontrou**.
4. Clique em **▶ Executar fluxo**.

> ℹ️ Ao arrastar ou escolher arquivos, cada XML pode ter até 25 MB e cada envio até 20 mil arquivos
> (2 GB no total). Para lotes maiores, use **Abrir Pasta**, que lê os arquivos direto da pasta.

### Trazendo dados de um banco de dados

No painel do **Input**, escolha **De onde vêm os dados? → Banco de dados**:

1. Em **Arquivo do banco**, escolha o arquivo SQLite (`.db`, `.sqlite`) ou digite o caminho.
2. Clique em **Conectar**: aparecem as tabelas e views, com a quantidade de linhas.
3. Escolha a **tabela a importar**. Ela entra no fluxo como qualquer outra entrada.

![Conexão com banco de dados na área de importação](img/23-banco-de-dados.png)

*O banco é aberto somente para leitura: nada nele é alterado.*

> ℹ️ Nesta versão o Fiscow se conecta a bancos **SQLite**. Bancos de servidor (SQL Server,
> PostgreSQL e outros) dependem de uma decisão técnica e virão numa próxima versão.

### Trazendo arquivos Parquet

Se você já tem os dados em **Parquet** (por exemplo, cada bloco do SPED num arquivo: `0150.parquet`,
`C100.parquet`, `C170.parquet`), arraste um **Input** e escolha **De onde vêm os dados? → Parquet**:

1. No painel da direita, clique em **Escolher arquivo** (um `.parquet`) ou **Escolher pasta** (uma
   pasta com vários arquivos de uma mesma tabela), ou digite o caminho.
2. Clique em **Conferir**: o Fiscow mostra quantos arquivos, linhas e colunas encontrou.
3. Ligue a caixinha às próximas ferramentas e execute o fluxo.

Numa pasta, todos os arquivos `.parquet` (inclusive em subpastas) viram **uma tabela só**. Colunas que
faltam num arquivo ficam vazias nas linhas dele. Subpastas no formato `ano=2024` viram uma coluna
(`ano`). O **manifesto** guarda o código de cada arquivo lido.

#### Vários de uma vez

Para não criar caixinha por caixinha, clique em **Trazer vários de uma vez...** (abaixo de **Entrada
de dados**) ou em **Menu → Trazer vários arquivos de uma vez...**:

1. Escolha a **pasta** onde estão os Parquets (ou escolha os arquivos) e clique em **Ler pasta**.
2. O Fiscow lista cada entrada: cada arquivo `.parquet` solto na pasta e cada subpasta com Parquets,
   com linhas, colunas e tamanho. Um arquivo que não é Parquet aparece com o motivo e fica desmarcado.
3. Deixe marcadas as que quer (use **Marcar todas** / **Desmarcar todas**) e clique em **Criar N
   caixinhas**. Cada entrada vira uma caixinha **Input** (Parquet) no canvas, já com o nome do bloco
   (C100, C170...). **Desfazer** (Ctrl+Z) remove todas de uma vez.

![Janela Trazer vários de uma vez com os blocos do SPED em Parquet](img/38-varios-de-uma-vez.png)

*Cada Parquet da pasta vira uma caixinha; os que você desmarcar ficam de fora.*

> ℹ️ Cada entrada pode ter até 500 arquivos e 20 milhões de linhas. Os arquivos são lidos direto do
> seu computador e não são alterados.

### Trazendo planilhas CSV

Arraste um **Input** e escolha **De onde vêm os dados? → CSV**:

1. Clique em **Escolher arquivo** (um `.csv`) ou **Escolher pasta** (todos os CSVs dela e das
   subpastas viram uma tabela só), ou digite o caminho.
2. **Separador** e **Codificação** ficam em **Automático**: o Fiscow usa o caractere que mais aparece
   na primeira linha (ponto e vírgula, vírgula, tabulação ou barra) e reconhece arquivos salvos pelo
   Excel em português (Latin-1). Se a tabela vier com uma coluna só, escolha o separador certo.
3. Clique em **Conferir** para ver linhas, colunas, separador e codificação.

A primeira linha do arquivo traz o nome das colunas. **Todas as colunas entram como texto**, para o
CNPJ, o CFOP e o NCM não perderem os zeros do começo. Para fazer contas, troque o tipo em
**Selecionar colunas** (por exemplo, `VL_ITEM` para Moeda). Campos vazios ficam vazios, nunca zero.

![Input com a origem CSV: separador e codificação reconhecidos](img/37-input-csv.png)

*O Input com a origem CSV depois de Conferir: linhas, colunas, separador e codificação.*

> ℹ️ Cada caixinha CSV lê até 1 GB. Para volumes maiores, prefira Parquet.

### O que o check-up de integridade verifica

| Verificação | Por que importa |
|---|---|
| **Chave de acesso duplicada** | A mesma nota contada duas vezes infla os totais. |
| **Nota cancelada ou denegada** | Uma nota cancelada não deveria entrar em apurações. |
| **Cabeçalho × itens** | A soma dos itens deveria bater com o total da nota. |
| **Lacunas na numeração** | Números pulados podem indicar notas que faltam no lote. |
| **XML inválido ou inseguro** | Arquivos com construções que NF-e legítimas não usam são ignorados por segurança. |

Os achados aparecem no selo ⚠ da ferramenta, na aba **Integridade** da tabela e no Dossiê.

> 💡 **Dica:** os XMLs podem ser baixados do portal da SEFAZ do seu estado, do sistema de gestão (ERP)
> da empresa ou fornecidos pelo contador.

---

## 9. Entendendo os resultados

### O caminho do dinheiro (visão Dinheiro)

No topo do Estúdio há duas visões da mesma análise: **Processo** (o canvas, com as etapas do
fluxo) e **Dinheiro** (o Raio-X do imposto). O Estúdio abre em Dinheiro.

1. **Arraste os arquivos**: as notas fiscais (XML), os arquivos do SPED (TXT, EFD ICMS/IPI ou
   EFD-Contribuições) ou os dois. Também dá para escolher a pasta ou usar o **exemplo** (notas + SPED).
   A tela mostra o que chegou; TXT que não é EFD aparece como ignorado, com o motivo.
2. Na primeira vez para uma empresa, o Fiscow faz **no máximo duas perguntas**, explicando por que
   precisa de cada uma: qual das empresas do lote é a sua e qual é o regime de PIS e COFINS (Lucro
   Real, Presumido, Simples ou "Não sei"). Quando as notas indicam uma resposta, ela aparece marcada
   como **sugestão**, com o motivo, mas só vale depois que você escolhe. As respostas ficam
   guardadas: da próxima vez, o gráfico aparece direto.
3. O gráfico mostra o **valor total** se dividindo em quatro colunas: o grupo (operação, produto,
   NCM, nota, cliente...), a composição do valor (mercadoria, impostos por fora, frete...), cada
   tributo e a **situação** da conferência (✓ conforme, ▲ imposto a mais, ▼ imposto a menos, sem
   regra, sem dados...).

![Visão Dinheiro: o caminho do dinheiro das notas de exemplo](img/28-raiox-dinheiro.png)

*As notas de exemplo: R$ 5.800, dos quais R$ 795 de ICMS; R$ 35 foram cobrados a menos.*

| Ação | Como fazer |
|---|---|
| Entrar num grupo | Clique no grupo da primeira coluna; a trilha no topo mostra onde você está e volta a qualquer nível |
| Mudar o recorte | **Ver por**: operação, produto, NCM, nota, cliente ou fornecedor, estado de destino, item |
| Ver a regra aplicada | Clique num tributo e depois na regra: ela abre **por cima**, na versão usada no cálculo, com um aviso se mudou depois |
| Ver os itens de uma faixa | Clique na faixa: a tabela logo abaixo lista as notas e os itens dela |
| Ver o gráfico corrigido | **Como deveria ser**: os impostos pelos valores da regra; o preço fica igual e muda o **valor sem tributos** |
| Ver a diferença no próprio gráfico | **Comparar**: em cada tributo conferido, a parte cheia é o que a nota e a regra têm em comum, o **tracejado** é o que falta (imposto a menos) e a parte **destacada** é o que sobra (imposto a mais); a situação mostra "na nota → pela regra" |
| Saber **por que** é imposto a mais ou a menos | Clique na situação (▲ Imposto a mais ou ▼ Imposto a menos), ou num tributo ou grupo: o quadro **Por que é imposto a mais/a menos** mostra a conta de cada regra, por exemplo "a nota destacou ICMS de R$ 400,00 e a regra indica R$ 360,00: R$ 40,00 a mais. A nota usou 20% sobre a base de R$ 2.000,00; a regra manda 18%". Quando a alíquota é a mesma, ele diz que a conta da nota não fecha (o valor não é a base vezes a alíquota). A **base legal** abre a regra por cima |
| Saber como uma diferença costuma ser resolvida | Clique na situação (por exemplo, ▼ Imposto a menos): aparece a orientação, com as fontes |
| Ver de onde veio um valor do SPED | Com o SPED como entrada, clique no tributo e em **O que é este campo no Guia SPED**: o campo exato abre por cima da análise |
| Abrir o gráfico pela etapa | Selecione uma etapa **Conferir impostos** no Processo e mude para Dinheiro: o tributo conferido por ela já vem selecionado |
| Aproximar ou afastar o gráfico | Botões **−** e **+** acima do gráfico ou **Ctrl + roda do mouse**; ampliado, **arraste** para navegar. **Ajustar à tela** mostra o gráfico inteiro de novo |
| Ler tudo sem o gráfico | **Ver em tabela** |
| Ver a etapa que conferiu | No chip da regra, o ícone de fluxo leva à etapa na visão **Processo** |

![Zoom: o gráfico ampliado, com a barra de zoom no canto](img/31-raiox-zoom.png)

*O gráfico abre ajustado à tela; o zoom vai de 50% a 300%.*

![Perguntas antes de gerar o gráfico](img/29-raiox-perguntas.png)

![Comparar: o que falta e o que sobra em cada tributo](img/30-raiox-comparar.png)

*No modo Comparar, o total das notas não muda; a situação mostra o valor na nota e pela regra.*

O caminho do dinheiro também aparece em **Entender esta linha** (aba "Como foi calculado"),
para um item só, e no **Dossiê**, na seção **Caminho do dinheiro (Raio-X)**, com um exemplo de
"como está × como deveria ser" para cada tipo de diferença e a orientação com as fontes.

### Conciliação XML × SPED

Quando o lote traz as notas **e** o SPED da empresa, aparece no topo da visão Dinheiro a
alternância **Caminho do dinheiro | Conciliação XML × SPED**. A conciliação procura cada nota
(pela chave) no registro C100 do SPED e, quando o SPED detalha os itens (C170), compara item a item:

| Situação | O que quer dizer |
|---|---|
| ⚠ **Valores diferentes** | A nota foi escriturada, mas algum valor não bate (total, mercadorias, desconto, ICMS, ICMS-ST, IPI, PIS ou COFINS). Na entrada, o ICMS escriturado é o crédito e pode ser menor que o destacado (ex.: uso e consumo) |
| ⊗ **Situação diferente** | Cancelada num lado e válida no outro |
| ↑ **Só no XML** | A nota é da empresa e do período, mas não foi escriturada |
| ↓ **Só no SPED** | Escriturada, mas o XML não veio no lote (normalmente só falta o arquivo) |
| ✓ **Confere** | Mesma situação e mesmos valores (tolerância de R$ 0,01) |

![Conciliação XML × SPED: a NF 1002 tem ICMS diferente no item 2](img/35-conciliacao-xml-sped.png)

Clique num quadro para filtrar e numa nota para ver a comparação campo a campo. Notas do lote
fora do período dos arquivos SPED não são conciliadas (a tela diz quantas). **Exportar CSV** leva
a lista para o Excel.

> ℹ️ Só com o SPED, o gráfico sai dos itens (C170) de uma escrituração (a EFD ICMS/IPI, quando
> houver): somar as duas contaria o mesmo item duas vezes. A empresa vem do registro 0000 e o
> regime de PIS/COFINS, do 0110 da EFD-Contribuições, como sugestão.

> ℹ️ A visão Dinheiro lê notas fiscais (XML) ou os itens do SPED (registro C170). Pelo SPED, frete,
> seguro e o total do documento ficam no registro C100 e ainda não entram no gráfico.

> ℹ️ As conferências cobrem o ICMS interestadual (com os 4% dos importados), o ICMS interno pela
> alíquota geral de cada um dos 27 estados, o cálculo do IPI, do ICMS-ST e do FCP e o PIS e a COFINS
> de alíquota básica. O que não tem regra aparece como **sem regra**, à vista, nunca escondido.
> DIFAL, IBS e CBS aparecem como informativos: não fazem parte do total da nota. Veja o quadro
> completo em **Regras tributárias → O que o Fiscow confere**.

### O funil: quanto seguiu e por quê

Quando uma ferramenta separa registros, aparece acima da tabela uma **barra** mostrando quantos
**entraram**, quantos **seguiram** (verde) e quantos foram **separados** (vermelho), com uma etiqueta
para cada motivo. **Clique numa etiqueta** para ver só os registros separados por aquele motivo.

![Funil de aprovação acima da tabela](img/04-funil-e-tabela.png)

*Na ferramenta de separação do exemplo: 6 itens entraram, 4 seguiram e 2 foram separados por motivos diferentes.*

### "Entender esta linha": de onde veio e como foi calculado

**Clique em qualquer linha da tabela.** Ao lado dela abre o painel **Entender esta linha**, com duas
abas:

- **De onde veio?** mostra o caminho que aquela linha percorreu: o arquivo de origem e, para cada
  ferramenta, se ela **seguiu adiante**, foi **separada** (com o motivo e a regra) ou **não chegou** àquela
  etapa.
- **Como foi calculado** aparece nas linhas de conferência de imposto e mostra a conta por extenso.

![Painel Entender esta linha, aba De onde veio?](img/05-de-onde-veio.png)

*A remessa (CFOP 5949) entrou pelo arquivo XML, foi separada no filtro por estar fora do escopo de vendas e não chegou à conferência.*

O caminho funciona para linhas de notas (chave + item) e do SPED (arquivo + linha). Em tabelas de
**resumo** (ferramenta "Resumir e somar") cada linha já é um total, então não há um caminho individual.

Na tabela da ferramenta **Conferir impostos**, a aba **Como foi calculado** compara o imposto **esperado**
pela regra, o imposto **da nota** e a **diferença**, e logo abaixo vem cada passo da conta:

![Painel Entender esta linha, aba Como foi calculado](img/06-entender-o-calculo.png)

*Base de R$ 2.000,00 × 18% = R$ 360,00 esperados; a nota destacou R$ 400,00 (20%): R$ 40,00 a mais.*

O texto final diz o que a diferença pode significar (crédito a recuperar, imposto a regularizar ou
benefício fiscal não previsto na regra). Ele é um **ponto de atenção para investigar com seu
contador**, e não uma conclusão. A mesma explicação vale para PIS e COFINS.

Cada item conferido recebe um destes resultados:

| Resultado | O que significa |
|---|---|
| **Conforme** | A diferença está dentro da tolerância da regra. |
| **Imposto a mais** / **Imposto a menos** | A nota destacou mais ou menos imposto do que a regra indica. |
| **Dados insuficientes** | Falta base, alíquota ou valor na nota; não deu para conferir. O painel diz qual campo faltou. |

Itens emitidos **fora da vigência** das regras e itens que não se enquadram em nenhuma regra vão para
os **Excluídos**, cada um com o seu motivo. A frase da etapa e o Dossiê mostram quantos itens foram
conferidos e quantos ficaram de fora, separadamente.

### Recursos da tabela

| Ação | Como fazer |
|---|---|
| Ver os dados de uma ferramenta | Duplo clique na ferramenta, ou selecione-a e clique em **Dados** |
| Alternar resultantes/excluídos | Abas **Resultantes** e **Excluídos** no topo da tabela; na ferramenta de notas há também **Integridade** (check-up) |
| Entender uma coluna | Passe o mouse (ou chegue com Tab) no ícone **ⓘ** ao lado do nome da coluna |
| Buscar em tudo | Campo de busca da tabela |
| Filtrar uma coluna (como no Excel) | Passe o mouse no título da coluna e clique no **funil** |
| Ordenar | Clique no nome da coluna (crescente → decrescente → original) |
| Alargar uma coluna | Arraste a borda direita do título |
| Aumentar a altura da tabela | Arraste a borda de cima da tabela |
| Entender uma linha | Clique na linha (abre o painel **Entender esta linha**) |
| Copiar um valor | Duplo clique na célula |
| Copiar a linha inteira | Clique na linha e use **Ctrl+C** |
| Ver mais linhas | Em etapas grandes, clique em **Carregar mais** na faixa amarela acima do rodapé |

> 📏 A tabela carrega **500 linhas por vez**. Quando a etapa tem mais do que isso, uma faixa avisa
> quantas linhas estão carregadas: a busca, os filtros e a ordenação da tabela valem **só para as
> linhas carregadas**. Para filtrar todas, use a ferramenta **Filtro** no fluxo ou exporte a planilha
> CSV.

---

## 10. Explorador SPED: o arquivo do Fisco em árvore

O **SPED Fiscal (EFD ICMS/IPI)**, o **SPED Contribuições (EFD-Contribuições)**, a **ECD** (contabilidade)
e a **ECF** (IRPJ e CSLL) são arquivos de texto, com milhares de linhas no formato
`|C100|1|0|...|`. Cada linha é um **registro**, e os registros se organizam como um livro: **blocos**
(capítulos), **registros pai** (seções) e **registros filho** (parágrafos). Uma nota fiscal (C100), por
exemplo, tem logo abaixo dela os seus itens (C170) e os seus resumos por imposto (C190).

Abra pelo **Menu → Explorador SPED (árvore)** ou pelo botão **Abrir no Explorador** da ferramenta SPED. Ele
começa com um **arquivo de exemplo fictício** que tem 3 problemas plantados de propósito, para você
aprender a encontrá-los. Use **Abrir meu arquivo .txt** para explorar o seu: o Fiscow reconhece
sozinho qual das quatro escriturações ele é.

> 🔒 O Explorador é **somente leitura**: o arquivo original nunca é alterado.

### Mapa do arquivo

No topo, cada bloco com dados vira um cartão com uma frase em português, por exemplo *"7 notas fiscais,
4 itens de nota e 7 resumos por CST/CFOP (2 de entrada e 5 de saída)"*. O selo do cartão diz se o
bloco está **íntegro** ou quantos **alertas** tem. Clique num cartão para abrir o bloco na árvore.

![Mapa do arquivo SPED](img/07-explorador-sped-mapa.png)

*O Mapa resume o arquivo em segundos. A faixa vermelha lista os problemas de estrutura encontrados.*

### Árvore e Ficha do registro

Na esquerda fica a **árvore**: clique na seta (ou use as setas do teclado) para expandir um registro
e ver os filhos. Os números à direita dizem quantos filhos cada registro tem. Um selo ⚠ marca
registros com problema, e "N abaixo" avisa que há problemas dentro de um registro fechado.

Na direita fica a **Ficha** do registro selecionado: o caminho até ele (clicável), o que o registro
representa, os alertas e **cada campo com nome, explicação e valor já formatado** (datas, reais,
códigos traduzidos como "Saída" ou "Documento regular").

![Árvore e Ficha do registro](img/08-explorador-sped-arvore-ficha.png)

*Busca por "000104": a nota foi encontrada, a árvore abriu até ela e a Ficha mostra por que os resumos não fecham com o total.*

### Busca

| Digite | Para encontrar |
|---|---|
| `C170` | Todos os registros desse tipo |
| `linha 120` | A linha 120 do arquivo |
| `000104`, uma chave de acesso ou um nome | Qualquer linha que contenha o texto |

### Problemas que o Explorador encontra

| Alerta | O que significa |
|---|---|
| **Registro sem o registro pai** | Um item (C170) ou resumo (C190) solto, sem a nota (C100) logo acima. |
| **Resumos não somam o total do documento** | A soma dos C190 de uma nota é diferente do valor total dela (VL_DOC). |
| **Contagem do registro não confere** | O bloco 9 (registro 9900) declara uma quantidade de linhas diferente da real. |
| **Total de linhas do bloco/arquivo não confere** | Os encerramentos (X990 e 9999) não batem com o arquivo. |
| **Linha em branco ou fora do padrão** | Linhas que o PVA da Receita rejeitaria. |

Além desses, o Explorador aplica as **regras extraídas do Guia Prático oficial** (valores permitidos,
somas, códigos cadastrados, datas no período). Você liga, desliga e ajusta essas regras na aba
**Guias SPED** (veja a [seção 11](#11-guias-sped-e-regras-tributárias)).

> ℹ️ O Explorador faz **validações estruturais e de conteúdo**. A validação oficial completa continua
> sendo a do PVA da Receita Federal.

### Levando o SPED para um fluxo

A ferramenta **Trazer arquivo SPED** entrega uma tabela de **um registro** (escolha no painel da direita).
Ao enviar o arquivo, ela reconhece sozinha a escrituração (EFD ICMS/IPI ou EFD-Contribuições), o mês
e o estabelecimento: o cartão mostra, por exemplo, "EFD-Contribuições · 03/2026 · 0001-95", e a lista
de registros passa a ser a daquela escrituração ("Mais usados" primeiro). O nome da caixinha
acompanha o arquivo enquanto você não der outro; para renomear, use o campo **Nome da etapa**, no topo
do painel (vale para qualquer ferramenta).
Itens e resumos trazem também a chave, o número e o tipo (entrada/saída) da nota pai, em colunas
`c100_*`. Linhas com problema de estrutura vão direto para a aba **Excluídos**, com o motivo.

Para **trocar o arquivo** sem refazer o fluxo, arraste outro `.txt` para o quadro "Arquivo atual" do
painel (ou use **Trocar arquivo**), ou solte o arquivo direto sobre a caixinha no canvas. As ligações,
o registro escolhido e o nome da caixinha continuam; depois, execute o fluxo de novo. O mesmo vale
para as notas fiscais (**Trocar XMLs**).

### Cadastros SPED: vários arquivos numa base só

A aba **Cadastros SPED** junta os cadastros de vários arquivos SPED (EFD ICMS/IPI e
EFD-Contribuições, de vários meses e estabelecimentos) numa base só, para consultar os
estabelecimentos, os participantes (clientes e fornecedores) e os produtos com a classificação
fiscal ao longo das competências.

1. **Arraste os arquivos**, clique em **Escolher arquivos** ou **Escolher uma pasta** (as subpastas
   também são lidas). Para conhecer a tela, use **Experimentar com o exemplo**.
2. O Fiscow monta os cadastros com o **bloco 0** de cada arquivo (registros 0000, 0140, 0150, 0190,
   0200 e 0205) e guarda as linhas dos demais registros, para você consolidar depois; nunca altera
   os arquivos. Cada arquivo entra uma vez; uma **retificadora** vale no lugar da
   original da mesma competência.
3. O quadro **Competências por estabelecimento** mostra, mês a mês, quais escriturações a base tem de
   cada estabelecimento, e marca os meses que **faltam**.
4. Nas abas **Produtos**, **Participantes** e **Estabelecimentos**, cada cadastro aparece na versão
   mais recente, com a primeira e a última competência em que aparece e quantas mudanças teve. Busque
   por código, descrição, NCM, CNPJ... e filtre por estabelecimento, tipo do item ou só os que
   mudaram. **Exportar CSV** gera uma planilha para o Excel.
5. Clique num cadastro para ver o **histórico por competência**: a célula que mudou fica destacada.
6. A aba **Mudanças** lista o que mudou de uma competência para outra (por exemplo, o NCM de um
   produto) e as **divergências** entre a EFD ICMS/IPI e a EFD-Contribuições do mesmo mês. As
   **mudanças fiscais** (NCM, tipo do item, CEST, alíquota, documento, IE...) vêm primeiro.

#### Registros consolidados: uma tabela só para o Power BI

Depois de trazer os arquivos, o Fiscow abre a aba **Registros consolidados** com os **registros
encontrados nos arquivos**, separados por bloco, com quantas linhas cada um tem, em quantos arquivos e
em qual escrituração. Os registros mais usados na análise de operações (C170, C190, C590, D190, D590
e G110) já vêm marcados quando os arquivos os têm. Marque ou desmarque e clique em **Consolidar**.

Os registros escolhidos viram **uma tabela única**, para analisar a empresa no Power BI sem subir
vários arquivos:

- A coluna **Base** diz de que registro veio cada linha. As **colunas comuns** juntam as bases:
  `CNPJ` (estabelecimento), `Ano`, `Mes`, `Periodo`, `Entrada_Saida`, `CFOP`, `CST_ICMS`,
  as alíquotas, os valores (`VL_ITEM`, `VL_BC_ICMS`, `VL_ICMS`, `VL_ICMS_ST`, `VL_IPI`...), o
  participante (`COD_PART`, `NOME`), o item (`COD_ITEM`, `DESCR_ITEM`), a conta contábil e os
  municípios de origem e destino.
- Os demais campos vêm com o **prefixo do registro**: `C170F_VL_ITEM`, `C100F_DT_DOC` (da nota),
  `0150F_NOME` (do participante), `0200F_COD_NCM` (do item), `0500F_NOME_CTA` (da conta).
- **Agrupada**: os valores são somados por documento, CFOP, CST e alíquota, como na consulta de
  análise de operações (o C170 também por item, número do item, data e participante; o G110 por
  estabelecimento e mês). A coluna `Linhas_Origem` mostra quantas linhas do SPED foram somadas em
  cada linha. Um campo que muda dentro do grupo (por exemplo, o número da nota quando o grupo junta
  duas notas) fica vazio.
- **Sem duplicar**: o valor do cabeçalho da nota (`C100F_VL_DOC`, `C500F_VL_DOC`, `D100F_VL_DOC`...)
  entra só na 1ª linha de cada documento; a nota que está na EFD ICMS/IPI e na EFD-Contribuições
  entra uma vez (a da EFD ICMS/IPI); a retificadora vale no lugar da original; um arquivo enviado
  duas vezes conta uma vez. O quadro de resumo diz quantas linhas do SPED entraram, quantas linhas a
  tabela ficou e quantas foram deixadas de fora por já estarem na outra escrituração.
- Filtre por **Base**, busque em todas as colunas e use **Exportar CSV** (vírgula decimal, para o
  Excel e o Power BI).
- Arquivos novos ou removidos **refazem a tabela sozinhos**, com os mesmos registros. Para mudar a
  escolha, marque outros registros e consolide de novo; **Desfazer consolidação** apaga a tabela.
- Os arquivos que entraram numa versão anterior do Fiscow não têm os registros guardados: o aviso
  diz quantos são. Traga-os de novo e o Fiscow lê os registros sem duplicar os cadastros.
- No envio ao Data Lake, a tabela vai como `cadastros_registros_consolidados`.

![Cadastros SPED: competências, alerta de mudanças e produtos](img/33-cadastros-sped.png)

![Histórico de um produto: o NCM mudou em fevereiro](img/34-cadastros-historico.png)

#### Enviar os cadastros para o Data Lake

O botão **Enviar para o Data Lake** grava a base na pasta do Data Lake escolhida no Fiscow (Menu →
Data Lake), em seis tabelas (mais a tabela consolidada, se houver registros consolidados):

| Tabela | O que tem |
|---|---|
| `cadastros_produtos` | Cada produto na versão mais recente (NCM, tipo do item, CEST...), com a primeira e a última competência e quantas mudanças teve |
| `cadastros_participantes` | Cada cliente e fornecedor na versão mais recente |
| `cadastros_estabelecimentos` | Cada CNPJ da empresa |
| `cadastros_produtos_por_competencia` | Cada produto, mês a mês e por escrituração, com o arquivo de origem |
| `cadastros_participantes_por_competencia` | Cada participante, mês a mês |
| `cadastros_mudancas` | O que mudou entre competências e o que diverge entre as escriturações |

Cada tabela leva a **rota de tratamento** (os arquivos SPED de origem, com a impressão digital), e o
Lake ganha **consultas prontas**: produtos que mudaram de NCM, mudanças fiscais por competência,
divergências entre escriturações, produtos sem NCM válido e produtos por tipo do item. Cada envio
substitui as tabelas anteriores pela foto atual da base. O CPF sai sempre mascarado.

![Cadastros enviados ao Data Lake, com as consultas prontas](img/36-cadastros-data-lake.png)

Para **cruzar o cadastro com as notas**, publique a tabela tratada das notas por um fluxo (ferramenta
**Tabela tratada**) e use o SQL do Data Lake. Por exemplo, para notas de saída cujo NCM é diferente do
NCM do cadastro do produto (troque `icms_saidas_conferido` pelo nome da sua tabela):

```sql
SELECT n.chave_nfe, n.n_item, n.c_prod, n.ncm AS ncm_na_nota,
       p.cod_ncm AS ncm_no_cadastro, p.descr_item
FROM icms_saidas_conferido n
JOIN cadastros_produtos p
  ON p.estabelecimento = n.cnpj_emit AND p.cod_item = n.c_prod
WHERE n.ncm <> p.cod_ncm
```

> ℹ️ O código do produto só coincide nas notas emitidas pela própria empresa: nas notas de compra,
> o código que aparece é o do fornecedor.

> 🔒 O CPF de participantes pessoa física aparece mascarado na tela e no CSV; use **Mostrar CPF**
> só quando precisar. A base fica no seu computador; **Arquivos na base → Esvaziar a base** apaga a
> base, nunca os arquivos originais.

---

## 11. Guias SPED e Regras tributárias

São duas abas de consulta, no topo da tela, que respondem a perguntas diferentes:

| Aba | Pergunta que responde | O que tem |
|---|---|---|
| **Guias SPED** | Como o arquivo do SPED deve ser **preenchido**? | Registros, campos, validações e versões dos guias oficiais |
| **Regras tributárias** | **Quanto** o imposto deveria ser, e por quê? | Alíquotas, condições, vigência, base legal e fonte das conferências; a Reforma Tributária |

Uma comparação: a lei diz quanto você deve pagar; o Guia diz como preencher o formulário que
informa isso ao Fisco.

### A aba Guias SPED

A aba **Guias SPED** é um livro de consulta sobre as **seis escriturações do
SPED**. Tudo vem dos **guias e manuais oficiais** publicados no Portal SPED (gov.br/sped), e as
regras que você vê ali são **as mesmas que rodam** no Explorador SPED e nas ferramentas do Estúdio.

| Escrituração | O que é | Documento oficial |
|---|---|---|
| **EFD ICMS/IPI** (SPED Fiscal) | Notas, apuração do ICMS e do IPI e estoque, todo mês | Guia Prático |
| **EFD-Contribuições** | PIS e COFINS, todo mês | Guia Prático |
| **ECD** | A contabilidade completa (plano de contas, Livro Diário, demonstrações), uma vez por ano | Manual de Orientação do Leiaute |
| **ECF** | Apuração do IRPJ e da CSLL (e-Lalur, e-Lacs), uma vez por ano | Manual de Orientação do Leiaute |
| **EFD-Reinf** | Retenções na fonte e outras informações, evento por evento | Manual de Orientação do Usuário |
| **e-Financeira** | Movimentações financeiras e previdência privada, informadas por bancos e seguradoras | Manual, Anexos II a IV |

As quatro primeiras são arquivos de texto com **registros**; a EFD-Reinf e a e-Financeira são
enviadas em XML, por **eventos** (grupos de informações com seus campos). Escolha a escrituração no
seletor da esquerda e navegue pelas partes:

| Parte | O que mostra |
|---|---|
| **Visão geral** | Quem entrega, quando, o formato do arquivo e como ele se organiza, como um livro (capa, capítulos, seções e parágrafos). |
| **Registros e campos** | Cada registro do arquivo com a explicação de cada campo, os valores permitidos e o pai e os filhos dele. |
| **Regras de validação** | O que o Fiscow confere na estrutura e no conteúdo, agrupado em temas. |
| **Versões e atualizações** | Qual versão de cada guia está em uso, com o link para a fonte, e o botão para atualizar. |

![Guias SPED: visão geral](img/12-guias-visao-geral.png)

*A visão geral do SPED Fiscal: o arquivo explicado como um livro e os blocos (capítulos).*

![Guias SPED: visão geral da ECF](img/19-guias-ecf.png)

*A ECF, com os blocos com os nomes oficiais do manual. No alto, o documento e a versão usados.*

### Editando as regras de validação

Cada regra mostra uma explicação simples e, em **Texto oficial do Guia**, a frase original do Guia
Prático. Você pode:

- **desligar** uma regra que não se aplica à sua empresa (o interruptor à esquerda);
- mudar a **severidade** (Erro, Alerta ou Aviso);
- ajustar a **tolerância em reais** das regras de soma (por exemplo, aceitar diferenças de centavos).

![Guias SPED: regras de validação](img/13-guias-regras.png)

*As regras agrupadas por tema. Os números mostram quantas estão ligadas em cada grupo.*

Regras alteradas ganham a etiqueta **editada**. O botão **Restaurar padrão do Guia** desfaz todas as
suas mudanças daquele SPED.

### Versões e atualização dos guias

Os órgãos publicam versões novas dos guias de tempos em tempos. Em **Versões e atualizações** você
vê a versão em uso de cada um e se ela veio com o Fiscow ou foi atualizada por você.

1. Clique em **Verificar atualizações**: o Fiscow consulta o Portal SPED e mostra, para cada
   escrituração, se está **em dia** ou se há uma **versão nova**.
2. Clique em **Atualizar** (todas) ou no **Atualizar** de uma linha. Uma **barra de progresso** mostra
   cada etapa: consultar, baixar o documento oficial, ler registros e regras e conferir o resultado.
3. Pronto: a versão nova passa a valer nas próximas análises.

![Versões dos guias](img/18-guias-versoes.png)

*Todas as escriturações em dia com o Portal SPED.*

> 🔒 A consulta e o download só acontecem quando você clica, direto do site oficial (gov.br), sem
> enviar nenhum dado seu. Se o documento novo vier num formato que o Fiscow não consegue ler bem, a
> atualização é recusada e a versão atual continua valendo. **Restaurar** volta ao guia que veio com
> o Fiscow.

### A aba Regras tributárias

A aba abre em **O que o Fiscow confere**: um quadro com cada tributo (ICMS, ICMS-ST, FCP, DIFAL,
IPI, PIS, COFINS, ISS, Imposto de Importação, IBS e CBS), em notas fiscais e no SPED, com o nível da
conferência e o que ainda falta:

| Nível | O que quer dizer |
|---|---|
| ✓ **Alíquota da lei** | Compara o imposto da nota com a alíquota que a lei indica para a operação |
| 🧮 **Cálculo da nota** | Confere se a conta fecha (base × alíquota informada), mas não se a alíquota é a certa para o produto |
| ⊖ **Ainda não confere** | O Fiscow mostra o valor, mas não tem regra para conferi-lo |

![O que o Fiscow confere](img/32-regras-cobertura.png)

*Clique no nome de um pacote para abrir as regras dele.*

> ⚖️ Por que nem tudo é "alíquota da lei"? A alíquota do IPI depende do produto (a TIPI tem
> milhares de linhas), a do ISS depende do município e a do ICMS-ST de margens e acordos entre
> estados. Nesses casos o Fiscow confere o cálculo e diz isso com clareza: uma situação
> **conforme** vale só para o que a regra confere. As alíquotas gerais de ICMS dos estados vêm de
> levantamento com a base legal de cada um; confirme na legislação estadual antes de usar um
> resultado em autuação ou pedido de restituição.

Nas demais seções ficam as regras que a ferramenta **Conferir impostos** usa: cada uma com a alíquota, a
condição em que vale, a vigência, o dispositivo legal e a fonte. É também para cá que levam os
links de regra do Estúdio: no painel de **Conferir impostos**, clique na base legal de uma regra
para abri-la já destacada.

> 📝 Por que duas abas? Antes, alíquotas e validações do arquivo ficavam juntas nos Guias SPED, o
> que misturava "como preencher" com "quanto pagar". Agora cada pergunta tem o seu lugar.

### Alíquotas e conferências

Em **Regras tributárias → Alíquotas e conferências**, escolha um pacote (por exemplo, "PIS no Lucro Real") e ajuste a
alíquota, a condição em que ela vale, a base legal, a **fonte**, a vigência (**desde** e **até**;
deixe "até" vazio se a regra continua valendo) e a tolerância. Use
**Duplicar a última regra** para criar outra e **Salvar** para gravar. **Restaurar** volta ao padrão
do Fiscow.

![Regras tributárias: alíquotas e conferências](img/14-guias-aliquotas.png)

*Cada pacote diz onde se aplica (notas fiscais ou SPED) e qual campo confere.*

> 🔒 Suas edições ficam guardadas **à parte**, na pasta de dados do Fiscow no seu computador. Os
> arquivos originais do Fiscow não são alterados, então sempre é possível restaurar o padrão.

> ⚖️ Toda regra continua com **dispositivo legal**, **vigência** e **fonte**. Ao mudar uma alíquota,
> atualize também a base legal e a fonte para o Dossiê citar a norma certa. Quando a lei muda, prefira
> encerrar a regra antiga (campo **até**) e criar uma nova a partir da data da mudança: assim notas
> antigas continuam conferidas pela regra da época.

### Reforma Tributária

A seção **Reforma Tributária**, na aba Regras tributárias, explica, em linguagem simples, a troca de PIS, COFINS, IPI, ICMS e ISS
pela **CBS** (federal) e pelo **IBS** (estados e municípios), mais o **Imposto Seletivo**:

- **Linha do tempo:** 2026 (teste, sem cobrança), 2027 (a CBS substitui o PIS e a COFINS, IPI zerado
  fora da Zona Franca e início do Imposto Seletivo), 2029 a 2032 (o ICMS e o ISS diminuem enquanto o
  IBS cresce) e 2033 (fim do ICMS e do ISS).
- **As novas siglas**, cada uma com a base legal.
- **O que muda a partir de 2027** nas notas fiscais e no SPED.
- **Ainda em definição:** o que depende de decisão (alíquota da CBS de 2027, alíquotas do Imposto
  Seletivo, split payment), sem apresentar como regra definitiva.

Cada item mostra a **fonte** (Constituição, leis complementares, Receita Federal) e a data em que a
situação foi revisada. É material de consulta: nada dele entra nos cálculos, e o Fiscow ainda não
confere CBS, IBS nem Imposto Seletivo.

![Regras tributárias: Reforma Tributária](img/27-guias-reforma.png)

---

## 12. Trilhas prontas

Para começar sem medo, use **Menu → Trilhas prontas**. Cada trilha monta um fluxo completo, com
arquivos de exemplo e uma **anotação explicando cada passo**.

![Trilhas prontas](img/09-trilhas-prontas.png)

*As trilhas disponíveis. Depois de carregar, é só clicar em Executar fluxo.*

| Trilha | O que faz |
|---|---|
| **Conferir alíquotas de ICMS** | Confere o ICMS de cada item contra a lei, mostra as diferenças em reais e salva a tabela tratada no Data Lake. |
| **Achar notas canceladas ou fora do escopo** | Separa notas que não deveriam entrar nas apurações. |
| **Explorar meu SPED** | Abre o Explorador SPED e resume as notas declaradas por CFOP. |
| **Conferir PIS e COFINS no SPED Contribuições** | Confere as alíquotas básicas do Lucro Real (PIS 1,65% e COFINS 7,6%) nos itens C170 e salva a conferência do PIS como tabela tratada. |

Um fluxo novo e vazio (**Menu → Novo fluxo em branco**) também mostra as trilhas no canvas, junto
com a caixinha **Explorar livremente**: em vez de um caminho pronto, você começa pela base que tem
(**Notas fiscais (XML)**, **Arquivo SPED** ou **Banco de dados**). A entrada entra no canvas com o
painel aberto para escolher os seus arquivos, e o tratamento fica por sua conta, por exemplo:
Selecionar colunas → Limpeza de dados → Filtro → Agregação → Planilha (CSV).

---

## 13. Perfil da empresa e oportunidades fiscais

O Dossiê fica mais útil quando o Fiscow conhece a empresa analisada.

1. Abra **Menu → Perfil Fiscal da Empresa**.
2. Clique em **Detectar pelos XMLs**. O Fiscow preenche razão social, CNPJ, estado e sinais
   encontrados nas notas (operações interestaduais, exportação, ICMS-ST e um ramo sugerido).
3. Revise e complete o **regime tributário** (Lucro Real, Presumido ou Simples Nacional) e as
   **características** da operação (por exemplo, uso de materiais intermediários, energia elétrica
   na produção ou frete sobre compras).
4. Salve. No próximo Dossiê aparecerão **oportunidades fiscais** compatíveis com o perfil, cada uma
   com um guia prático e a base legal.

> As oportunidades são **pontos de atenção para investigar** com seu contador, e não uma garantia de
> crédito ou de economia.

---

## 14. Dossiê Executivo: o relatório final

1. Execute um fluxo que tenha a ferramenta **Gerar relatório**.
2. Clique em **Dossiê** na barra superior.
3. Confira a prévia, que segue o tema claro ou escuro escolhido.
4. Clique em **Baixar PDF** para guardar ou enviar, ou salve em **HTML** (abre em qualquer navegador)
   ou em **Markdown** (texto, ideal para versionar ou editar).

O Dossiê traz: o resumo em linguagem simples, os números de cada etapa, o check-up de integridade, a
memória de cálculo das regras com base legal, a trilha de exclusões e as oportunidades do perfil.
Ele também traz a **rota de tratamento** (de onde vieram os dados, com a impressão digital SHA-256
de cada arquivo, e o que cada ferramenta fez), as **tabelas tratadas** salvas no Data Lake e um
**glossário** com os termos usados na análise, para quem não é da área.

Logo no começo, três **indicadores visuais** resumem a análise:

- **Resultado das conferências:** quantos itens conferem e quantos têm divergência, e o imposto da
  nota ao lado do imposto esperado pela lei;
- **Onde está a diferença:** a diferença somada por regra; à direita do zero, imposto a mais na nota
  (possível crédito); à esquerda, a menos (possível débito);
- **Caminho dos dados:** quanto do que entrou em cada etapa seguiu adiante.

![Indicadores visuais do Dossiê](img/20-dossie-graficos.png)

*Todo número dos gráficos também aparece escrito, inclusive no PDF.*

### Escolhendo o conteúdo do Dossiê

Você decide o que entra no relatório: indicadores, gráficos, oportunidades, memória de cálculo,
etapas, rota de tratamento, tabelas tratadas, glossário, registros separados, integridade e
fundamentação legal. Escolha na ferramenta **Gerar relatório** (seção **Conteúdo do Dossiê**) ou, com o
Dossiê aberto, no botão **Conteúdo**. A escolha fica salva no fluxo e vale para a prévia, o HTML, o
Markdown e o PDF.

![Escolhendo o conteúdo do Dossiê](img/24-dossie-conteudo.png)

> 🖨️ O PDF sai sempre em **A4, com fundo branco** e cores neutras, mesmo que você use o tema escuro;
> só as cores das situações (conforme, a mais, a menos) continuam. As seções seguem de uma página
> para a outra sem deixar páginas meio vazias, e cartões, linhas de tabela e gráficos não são
> cortados no meio.

> ℹ️ O PDF é gerado no seu computador pelo Microsoft Edge (que já vem no Windows), sem internet. Se
> o Edge não estiver disponível, salve em HTML e use **Imprimir → Salvar como PDF** no navegador.

> 🔒 O Dossiê contém **dados fiscais confidenciais**. Compartilhe apenas com quem tem autorização.

---

## 15. Data Lake: guardar e compartilhar resultados

O **Data Lake** é uma pasta onde o Fiscow guarda tabelas de resultado em formato **Parquet** e
consultas SQL reutilizáveis, para você ou sua equipe.

- **Salvar a tabela tratada no fluxo:** ligue a ferramenta **Salvar tabela tratada** ao fim do fluxo. A
  cada execução ela grava a tabela no Lake junto com a **rota de tratamento**.
- **Publicar um resultado avulso:** depois de executar, selecione a ferramenta e clique em **Publicar no
  Lake** na barra da tabela. Em ambos os casos, CPFs são gravados **mascarados**.
- **Ver a rota de tratamento:** no catálogo do Lake, clique em **Ver rota de tratamento** abaixo da
  tabela. A rota mostra a origem dos dados e cada passo, com as condições e regras aplicadas.
- **Consultar:** abra **Menu → Data Lake & Queries SQL**, escreva uma consulta e execute.
- **Compartilhar com a equipe:** em **Pasta do Lake**, aponte para uma pasta compartilhada (rede
  interna, OneDrive ou SharePoint). Todos com acesso à pasta veem as mesmas tabelas e consultas.

![Rota de tratamento de uma tabela tratada](img/15-rota-de-tratamento.png)

*A rota da tabela `icms_saidas_conferido`: notas fiscais → filtro → conferência → tabela tratada.*

> 🔒 As consultas rodam num **ambiente isolado**: só enxergam as tabelas do Lake e da análise, e não
> conseguem ler nem gravar outros arquivos do computador. Mesmo assim, prefira consultas
> (`.query.json`) de **fontes de confiança**.

---

## 16. Salvar e reabrir fluxos

- **Menu → Salvar fluxo (.fiscow.json):** guarda a receita da análise (ferramentas, ligações e
  configurações). **As notas fiscais não vão dentro do arquivo**, só a indicação de onde estão.
- **Menu → Abrir fluxo (.fiscow.json):** reabre uma receita salva.
- **Menu → Novo fluxo em branco:** começa do zero.

O arquivo `.fiscow.json` é pequeno e pode ser enviado a colegas para que eles repitam a mesma análise
sobre os próprios arquivos.

> 🛟 Se você fechar o Fiscow com fluxos que não foram salvos, ele pergunta antes: **Voltar ao
> Fiscow**, **Salvar fluxo** ou **Fechar sem salvar**. Sem nada pendente, fecha direto. Arquivos
> enviados aos Cadastros SPED e ao Data Lake ficam guardados de qualquer forma.

> 🔄 **Fluxos de versões anteriores** abrem normalmente: o Fiscow os atualiza para o formato novo e
> avisa o que mudou. Por exemplo, se uma ferramenta recebia duas tabelas ligadas direto, ele inclui
> uma **Unir tabelas** antes dela, com o mesmo resultado. Salve o fluxo para guardar a atualização.
> Um fluxo salvo por uma versão **mais nova** do Fiscow não abre: atualize o programa.

### Ligando as ferramentas
A maioria das ferramentas trabalha com **uma tabela só** e aceita uma ligação de entrada. Para usar
duas ou mais tabelas, ligue todas a uma **Unir tabelas** e ligue a Unir tabelas à próxima
ferramenta. O **Dossiê** aceita várias ligações. As ferramentas de entrada de dados (notas, SPED e
banco) não recebem ligações. Se uma ligação não for possível, o Fiscow explica o motivo.

### Manifesto da execução
Depois de executar, **Menu → Baixar manifesto da execução** salva um arquivo `.json` com o registro
da análise: o nome e o código de integridade (SHA-256) de cada arquivo lido, a versão e o código de
cada pacote de regras usado, o fluxo, as contagens de cada etapa e a versão do Fiscow. Ele prova de
onde vieram os números e permite refazer a análise. O manifesto guarda só o **nome** dos arquivos,
nunca o caminho nem o conteúdo, e é apagado junto com a análise.

### Vários fluxos ao mesmo tempo

Cada fluxo aberto fica numa **guia** no alto da área de trabalho. Clique no **+** para abrir um
fluxo novo e clique numa guia para voltar a outro: cada fluxo guarda as próprias ferramentas, o
resultado da execução, o Dossiê e o histórico de desfazer. Para fechar, use o **x** da guia.

![Dois fluxos abertos em guias](img/22-varios-fluxos.png)

> ℹ️ As guias valem enquanto o Fiscow está aberto. Salve cada fluxo (**Menu → Salvar fluxo**) para
> reabri-lo depois. Durante uma execução, a troca de guia fica bloqueada até o fluxo terminar.

---

## 17. Privacidade e onde ficam seus dados

Clique no selo **Dados locais** no topo da tela:

![Selo de privacidade](img/10-privacidade.png)

*O selo explica onde ficam os dados, controla a exibição de CPF e permite apagar a análise.*

- **Nada sai do seu computador.** O Fiscow não envia notas, SPED nem resultados para a internet: não
  tem login, propaganda nem coleta de uso. Só outro programa ou site com a "chave" da sessão
  consegue conversar com o motor do Fiscow, e essa chave muda a cada vez que o app abre.
- **CPF mascarado.** Notas e SPED podem trazer o CPF de clientes pessoa física, que é **dado pessoal**
  pela **LGPD**. O Fiscow mostra como `***.456.789-**` na tabela, nas planilhas, no Data Lake e na
  Ficha do SPED. Para ver completo, marque **Exibir documentos pessoais completos**. A opção vale só
  até fechar o app.
- **Apagar uma análise.** **Apagar dados desta análise** remove os resultados da execução e as cópias
  dos XMLs/SPED enviados para ela. Seus arquivos originais não são tocados.
- **Limpeza automática.** Ao abrir, o Fiscow apaga análises e envios com **mais de 30 dias**.

Os arquivos de trabalho ficam em:

| Pasta | O que contém |
|---|---|
| `%LOCALAPPDATA%\Fiscow\runs` | Resultados de cada execução e arquivos SPED processados |
| `%LOCALAPPDATA%\Fiscow\uploads` | Cópias dos XMLs e SPED enviados por arrastar e soltar ou pelo botão de envio |
| `%LOCALAPPDATA%\Fiscow\cadastros` | A base dos **Cadastros SPED** (os cadastros e as linhas dos arquivos que você juntou, e a tabela consolidada) |
| `%LOCALAPPDATA%\Fiscow\datalake` | Data Lake padrão (se você não escolher outra pasta) |
| `%LOCALAPPDATA%\Fiscow\logs` | Registro técnico do app (sem conteúdo de notas nem documentos pessoais) |

Para abrir, cole `%LOCALAPPDATA%\Fiscow` na barra de endereço do Explorador de Arquivos.

> Para a equipe de TI: o prazo da limpeza automática pode ser alterado pela variável de ambiente
> `FISCOW_RETENTION_DAYS` (0 desliga a limpeza).

---

## 18. Problemas comuns

| Sintoma | Solução |
|---|---|
| "O Windows protegeu o computador" ao instalar | **Mais informações → Executar assim mesmo** (veja a [seção 2](#2-instalação)). |
| A janela abre em branco | Instale ou atualize o **Microsoft Edge WebView2 Runtime** e reabra. |
| O portátil não abre | Extraia o `.zip` inteiro antes. Não rode de dentro do arquivo compactado. |
| "Sessão inválida. Feche e abra o Fiscow novamente." | O motor interno foi reiniciado. Feche e abra o app. |
| "0 XMLs encontrados" | Confira se a pasta tem arquivos terminados em `.xml` diretamente nela (não em subpastas). |
| "O arquivo passa de 25 MB" ou "O lote passa de 2 GB" | Use **Abrir Pasta** em vez de arrastar os arquivos. |
| "... trabalha com uma tabela só e já recebe uma ligação" | Para juntar duas tabelas, ligue as duas a uma **Unir tabelas** e ligue a Unir tabelas à ferramenta. |
| Uma ferramenta fica com erro | Verifique se ela está **ligada** a uma ferramenta anterior e se a configuração está completa (o painel da direita indica o problema). |
| "Esta consulta tenta acessar arquivos..." | Consultas SQL só podem ler as tabelas da análise (`input`) e do Data Lake. Use apenas `SELECT` ou `WITH`. |
| "A consulta excedeu o tempo limite" | A consulta passou de 30 segundos. Filtre ou resuma os dados antes. |
| "... uma linha tem mais colunas que o cabeçalho" (CSV) | O separador lido não é o do arquivo. No painel do Input, escolha o **Separador** certo e clique em **Conferir**. |
| A tabela do CSV veio com uma coluna só | Mesmo caso: escolha o **Separador** certo (ponto e vírgula, vírgula, tabulação ou barra). |
| Acentos estranhos no CSV (Ã§, Ã£) | Escolha a **Codificação** UTF-8; se forem pontos de interrogação, escolha Latin-1. |
| "... não é um arquivo Parquet válido" | O arquivo tem a extensão `.parquet` mas não é Parquet (ou está incompleto). Gere-o de novo ou desmarque-o. |
| O Explorador SPED diz "Selecione um arquivo .txt" | O SPED Fiscal é um arquivo `.txt`. Arquivos `.zip` precisam ser extraídos antes. |
| Itens com o resultado "Dados insuficientes" | A nota não informa base, alíquota ou valor do imposto (comum em itens isentos ou com CST sem tributação). Abra **Entender esta linha** para ver o campo que faltou. |
| Itens nos Excluídos com "Fora da vigência" | A nota foi emitida fora do período da regra (ex.: PIS/COFINS em 2027). Confira a data de emissão ou ajuste a vigência em **Regras tributárias → Alíquotas e conferências**. |
| Uma célula do CSV começa com um apóstrofo (') | É proposital: textos que começam com `=`, `+`, `-` ou `@` recebem o apóstrofo para o Excel não executá-los como fórmula. |
| O antivírus bloqueou o Fiscow | Confira o hash no `SHA256SUMS.txt` e adicione uma exceção, se a política da sua empresa permitir. |

Encontrou um erro? Abra uma *issue* na página do projeto no GitHub descrevendo o passo a passo,
**sem anexar notas fiscais ou SPED reais**. Use dados fictícios. Para falhas de segurança, siga a
política em `SECURITY.md` e não abra uma issue pública.

---

## 19. Glossário

Dentro do app, termos sublinhados mostram a explicação ao passar o mouse, e a busca da Vaquinha Guia
procura no glossário completo. Os principais:

| Termo | O que significa |
|---|---|
| **NF-e** | Nota Fiscal Eletrônica de mercadorias. É um arquivo XML assinado digitalmente e autorizado pela SEFAZ. |
| **XML** | O formato de arquivo em que a NF-e é gerada e guardada. |
| **Chave de acesso** | Código de 44 dígitos que identifica uma NF-e de forma única no país. |
| **SEFAZ** | Secretaria da Fazenda do estado, que autoriza ou rejeita as notas. |
| **ICMS** | Imposto estadual sobre circulação de mercadorias e alguns serviços. |
| **Alíquota** | O percentual do imposto (por exemplo, 18%). |
| **Base de cálculo** | O valor sobre o qual a alíquota é aplicada. |
| **ICMS esperado** | O ICMS que a nota deveria ter, pela regra legal: base × alíquota esperada. |
| **CFOP** | Código Fiscal de Operações e Prestações: diz **que tipo de operação** é (venda, devolução, remessa...). Começa com 5 para operações dentro do estado e com 6 para operações entre estados; nas entradas, 1 e 2. |
| **CST** | Código de Situação Tributária: diz **como** o imposto incide (tributado, isento, com substituição...). |
| **Tabela consolidada** | Uma tabela só com os registros SPED escolhidos de todos os arquivos (C170, C190, D190, G110...). A coluna Base diz de onde veio cada linha; os valores são somados por documento, CFOP, CST e alíquota, sem contar nada duas vezes. |
| **NCM** | Nomenclatura Comum do Mercosul: o código de 8 dígitos que classifica o produto. |
| **UF** | Unidade Federativa, ou seja, o estado (SP, RJ, MG...). |
| **ICMS-ST** | Substituição Tributária: quando uma empresa da cadeia recolhe o ICMS das etapas seguintes. |
| **Operação interestadual** | Venda ou remessa entre estados diferentes, com alíquotas próprias (4%, 7% ou 12%). |
| **SPED / EFD** | Sistema Público de Escrituração Digital. A EFD ICMS/IPI é o arquivo mensal em que a empresa informa ao Fisco suas notas, apuração e estoque. |
| **EFD-Contribuições** | O SPED Contribuições: arquivo mensal em que a empresa informa à Receita Federal as bases e os valores de PIS e COFINS. |
| **PIS / COFINS** | Contribuições federais sobre a receita. No Lucro Real (não cumulativo) as alíquotas básicas são 1,65% e 7,6%; no Lucro Presumido (cumulativo), 0,65% e 3%. |
| **Guia Prático** | O manual oficial de cada SPED, publicado no Portal SPED, com os registros, campos e regras de preenchimento. |
| **ECD** | Escrituração Contábil Digital: a contabilidade da empresa (plano de contas, Livro Diário e demonstrações), entregue uma vez por ano. |
| **ECF** | Escrituração Contábil Fiscal: a apuração anual do IRPJ e da CSLL, com o e-Lalur e o e-Lacs. |
| **EFD-Reinf** | Escrituração das retenções na fonte (INSS, IR, CSLL, PIS, COFINS) e de outras informações fiscais, enviada evento a evento. |
| **e-Financeira** | Declaração das instituições financeiras sobre saldos e movimentações dos clientes e planos de previdência privada. |
| **Banco de dados (SQLite)** | Um arquivo que guarda tabelas organizadas, como as de um sistema de gestão. O Fiscow lê uma tabela dele sem alterar nada. |
| **Evento** | Nas escriturações enviadas em XML (EFD-Reinf, e-Financeira), cada envio de informação: um cadastro, uma retenção, um fechamento. |
| **Registro** | Uma linha do arquivo SPED, identificada por um código como C100 (nota), C170 (item) ou C190 (resumo). |
| **Bloco** | Um capítulo do arquivo SPED que agrupa registros do mesmo assunto (C = notas, E = apuração...). |
| **Nível hierárquico** | A "profundidade" do registro na árvore: o pai de uma linha é a linha anterior mais próxima com nível menor. |
| **Trilha de Exclusões** | A lista de tudo o que foi separado, com o motivo. |
| **Check-up de integridade** | Verificação automática da qualidade dos dados antes da análise. |
| **Dossiê** | O relatório final da análise. |
| **Input** | A ferramenta de entrada de dados: traz para o fluxo notas XML, SPED, Parquet, CSV ou uma tabela de banco de dados, conforme a origem escolhida no painel. |
| **CSV** | Planilha em texto puro: cada linha é um registro e as colunas são separadas por um caractere, como ponto e vírgula (;) ou vírgula (,). Entra no Fiscow pelo **Input**, com a origem CSV. |
| **Data Lake** | Uma pasta organizada para guardar tabelas de resultado e consultas. |
| **Tabela tratada** | Uma tabela já limpa e conferida pelo fluxo, guardada no Data Lake para ser reutilizada. |
| **Rota de tratamento** | O registro de onde vieram os dados de uma tabela tratada e do que cada ferramenta fez com eles, passo a passo. |
| **Ferramenta** | Cada etapa do fluxo: lê os dados da etapa anterior, faz uma única coisa e entrega o resultado para a próxima. Nas versões anteriores se chamava "caixa". |
| **Fórmula** | Regra no estilo das planilhas que cria uma coluna a partir de outras, como `SE([v_prod] > 1000; "Alto"; "Normal")`. |
| **Valor ausente (nulo)** | Célula sem valor nenhum: diferente de zero e de texto vazio. |
| **Situação fiscal** | O resultado da conferência de cada item: Conforme, Imposto a mais, Imposto a menos ou Dados insuficientes (faltou base, alíquota ou valor). |
| **Vigência da regra** | O período em que a regra vale. A conferência usa a data de emissão da nota; fora desse período, o item vai para os Excluídos com o motivo. |
| **Ranking** | A posição de cada linha (1º, 2º...) pelo valor de uma coluna, geral ou por grupo. |
| **Limpeza de dados** | Tratamentos escolhidos por você para padronizar os dados; linhas removidas vão para Excluídos com o motivo. |
| **Unir tabelas** | Juntar as linhas de várias tabelas numa só, combinando as colunas pelo nome. |
| **Manifesto da execução** | Registro de cada análise: arquivos lidos (com o código SHA-256), regras e versões usadas e o fluxo. |
| **Agregação** | Resumir muitas linhas em uma por grupo, com soma, contagem, média, mínimo ou máximo. |
| **Parquet** | Formato de arquivo de tabela, compacto e rápido, usado pelo Data Lake. O Fiscow também lê arquivos e pastas Parquet como entrada de dados (**Input** com a origem Parquet). |
| **SQL** | Linguagem para consultar tabelas de dados. |
| **LGPD** | Lei Geral de Proteção de Dados (Lei 13.709/2018). |

---

## 20. Atualizar e desinstalar

- **Atualizar:** baixe o novo instalador na página de Releases e execute-o por cima. Seus dados em
  `%LOCALAPPDATA%\Fiscow` são mantidos. Na versão portátil, substitua a pasta.
- **Desinstalar (Instalador):** *Configurações → Aplicativos → Fiscow → Desinstalar*, ou
  *Menu Iniciar → Fiscow → Desinstalar Fiscow*.
- **Remover tudo:** depois de desinstalar, apague a pasta `%LOCALAPPDATA%\Fiscow` para remover
  também os resultados e os envios.

---

*Fiscow é software livre sob a licença MIT, fornecido "no estado em que se encontra", sem garantias.
Os resultados devem ser validados por profissional habilitado antes de qualquer decisão fiscal.*
