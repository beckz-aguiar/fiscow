# Guia do Usuário: Fiscow

**Versão do guia:** 0.1.1 · **Aplica-se a:** Fiscow 0.1.1 para Windows

> O Fiscow ajuda a **revisar notas fiscais eletrônicas (NF-e)** e **arquivos do SPED Fiscal** de
> forma visual, explicando cada passo. Ele roda **só no seu computador**: nenhum arquivo é enviado
> para a internet.
>
> O Fiscow **apoia** a revisão tributária e **não substitui** a análise de um contador ou advogado
> tributarista habilitado.

---

## Sumário

1. [Para quem é este guia](#1-para-quem-é-este-guia)
2. [Instalação](#2-instalação)
3. [Conhecendo a tela](#3-conhecendo-a-tela)
4. [Modo Essencial ou Especialista?](#4-modo-essencial-ou-especialista)
5. [Sua primeira análise em 1 minuto](#5-sua-primeira-análise-em-1-minuto)
6. [Conceitos essenciais](#6-conceitos-essenciais)
7. [As caixas](#7-as-caixas)
8. [Trazendo suas próprias notas fiscais](#8-trazendo-suas-próprias-notas-fiscais)
9. [Entendendo os resultados](#9-entendendo-os-resultados)
10. [Explorador SPED: o arquivo do Fisco em árvore](#10-explorador-sped-o-arquivo-do-fisco-em-árvore)
11. [Trilhas prontas](#11-trilhas-prontas)
12. [Perfil da empresa e oportunidades fiscais](#12-perfil-da-empresa-e-oportunidades-fiscais)
13. [Dossiê Executivo: o relatório final](#13-dossiê-executivo-o-relatório-final)
14. [Data Lake: guardar e compartilhar resultados](#14-data-lake-guardar-e-compartilhar-resultados)
15. [Salvar e reabrir fluxos](#15-salvar-e-reabrir-fluxos)
16. [Privacidade e onde ficam seus dados](#16-privacidade-e-onde-ficam-seus-dados)
17. [Problemas comuns](#17-problemas-comuns)
18. [Glossário](#18-glossário)
19. [Atualizar e desinstalar](#19-atualizar-e-desinstalar)

---

## 1. Para quem é este guia

| Se você é... | Comece por |
|---|---|
| **Empresário ou gestor** que quer entender os impostos da empresa | Seções [4](#4-modo-essencial-ou-especialista), [5](#5-sua-primeira-análise-em-1-minuto), [9](#9-entendendo-os-resultados) e [11](#11-trilhas-prontas) |
| **Estudante** de contabilidade ou direito tributário | Seções [5](#5-sua-primeira-análise-em-1-minuto) a [7](#7-as-caixas), [10](#10-explorador-sped-o-arquivo-do-fisco-em-árvore) e o [Glossário](#18-glossário) |
| **Auditor, contador ou analista fiscal** | Seções [7](#7-as-caixas) a [10](#10-explorador-sped-o-arquivo-do-fisco-em-árvore) e [14](#14-data-lake-guardar-e-compartilhar-resultados) |

Palavras técnicas aparecem em **negrito** na primeira vez e estão explicadas no
[Glossário](#18-glossário). Dentro do app, termos com **sublinhado pontilhado** mostram a explicação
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
| `Fiscow-0.1.1-setup.exe` (**Instalador**, recomendado) | Uso no dia a dia. Cria atalhos no Menu Iniciar (inclusive para este guia) e pode ser desinstalado pelo Windows. |
| `Fiscow-0.1.1-portable.zip` (**Portátil**) | Para testar sem instalar ou usar a partir de um pendrive ou pasta de rede. |

### Instalando (Instalador)

1. Dê duplo clique em `Fiscow-0.1.1-setup.exe`.
2. Se o Windows mostrar **"O Windows protegeu o computador"** (SmartScreen), clique em
   **Mais informações → Executar assim mesmo**. O aviso aparece porque o instalador ainda não tem
   assinatura digital de código, e não indica vírus. Se quiser, confira a integridade do arquivo
   (veja abaixo).
3. Siga o assistente (em português). A instalação é feita só para o seu usuário, em
   `%LOCALAPPDATA%\Programs\Fiscow`.
4. Marque **"Abrir o Fiscow agora"** e conclua.

### Usando a versão Portátil

1. Clique com o botão direito em `Fiscow-0.1.1-portable.zip` → **Extrair tudo...**
2. Abra a pasta extraída `Fiscow` e dê duplo clique em **`Fiscow.exe`**.

> ⚠️ Não execute o `Fiscow.exe` de dentro do `.zip` sem extrair, porque o programa não vai funcionar.

### Conferindo a integridade do download (opcional)

Cada release traz o arquivo `SHA256SUMS.txt`. Para conferir, abra o PowerShell na pasta do download
e rode:

```powershell
Get-FileHash .\Fiscow-0.1.1-setup.exe -Algorithm SHA256
```

O código exibido deve ser **idêntico** ao que está no `SHA256SUMS.txt`.

---

## 3. Conhecendo a tela

![Tela principal do Fiscow com os elementos numerados](img/01-tela-anotada.png)

*Tela principal depois de executar o fluxo de exemplo (modo Essencial, tema claro).*

| Nº | Elemento | Para que serve |
|---|---|---|
| 1 | **Menu** | Criar, abrir e salvar fluxos, carregar o exemplo, abrir as **Trilhas prontas**, o **Perfil da empresa**, o **Data Lake**, o **Explorador SPED** e ligar ou desligar a Vaquinha Guia. |
| 2 | **Essencial / Especialista** | Escolhe como as informações aparecem (veja a [seção 4](#4-modo-essencial-ou-especialista)). Os números são sempre os mesmos. |
| 3 | **Dados locais** | Selo de privacidade: explica onde ficam seus dados, mostra ou mascara CPF e apaga os dados de uma análise. |
| 4 | **Tema** | Alterna entre o tema claro e o escuro. |
| 5 | **Executar fluxo** | Roda a análise inteira, caixa por caixa. |
| 6 | **Dossiê** | Abre o relatório final (habilitado depois de executar um fluxo que tenha a caixa de relatório). |
| 7 | **Paleta de caixas** | Clique ou arraste uma caixa para o canvas. **Dados** abre ou fecha a tabela; **Excluir** remove a caixa selecionada. |
| 8 | **Canvas** | Onde fica o passo a passo da análise. Depois de executar, cada caixa mostra uma **frase explicando o resultado**. Use a roda do mouse para zoom e arraste o fundo para mover a visão. |
| 9 | **Painel de configuração** | Aparece ao clicar numa caixa: mostra o que ela faz, as opções e a base legal. Arraste a borda esquerda para alargar. |
| 10 | **Tabela de dados** | Mostra o resultado da caixa selecionada, com abas, busca, filtros e as ferramentas de explicação (veja a [seção 9](#9-entendendo-os-resultados)). |

No canto inferior direito fica a **Vaquinha Guia 🐄**, uma ajuda rápida por tópicos. A busca dela
também procura no glossário (experimente digitar "CFOP").

![Mesma tela no tema escuro](img/11-modo-escuro.png)

*O tema escuro, mais confortável para longas sessões.*

---

## 4. Modo Essencial ou Especialista?

Na primeira vez que você abre o Fiscow, ele pergunta como você prefere trabalhar:

![Escolha do modo no primeiro uso](img/02-escolha-do-modo.png)

*A escolha pode ser trocada a qualquer momento no seletor do topo.*

| | **Essencial** (estou aprendendo) | **Especialista** (já trabalho com isso) |
|---|---|---|
| Nome das caixas | "Trazer notas fiscais", "Separar o que importa", "Conferir impostos" | "XML NF-e", "Filtro Auditável", "Regra YAML" |
| Resultado na caixa | Uma frase: *"4 de 6 seguiram. 2 foram separados..."* | Contadores compactos: `✓ 4 · ✕ 2` |
| Colunas da tabela | "Base de cálculo", "Alíquota esperada" | `v_bc_icms`, `aliquota_esperada` |
| Caixa SQL | Oculta (fluxos salvos com SQL continuam funcionando) | Disponível na paleta |
| SPED | Campos explicados | Também a linha original, o número da linha e os códigos |

![Modo Especialista](img/03-modo-especialista.png)

*No modo Especialista, as caixas mostram os códigos e a paleta inclui a caixa SQL.*

---

## 5. Sua primeira análise em 1 minuto

O Fiscow já abre com um **fluxo de exemplo** montado sobre 5 notas fiscais fictícias e didáticas
(uma venda interna, uma interestadual, uma remessa, uma nota cancelada e uma duplicada).

1. Clique em **▶ Executar fluxo**, no canto superior direito.
2. Leia a frase que aparece em cada caixa. Ela resume o que aconteceu ali.
3. Dê **duplo clique** em uma caixa para ver os dados dela na tabela de baixo.
4. Na tabela, alterne entre as abas **Resultantes** (o que seguiu adiante) e **Excluídos**. Na aba
   Excluídos, a coluna "Por que foi separado" explica o motivo de cada registro.
5. Clique numa linha e depois em **De onde veio?** para ver o caminho que ela percorreu.
6. Clique em **Dossiê** para ver o relatório final, pronto para salvar ou enviar.

Se o fluxo de exemplo sumir, use **Menu → Carregar exemplo (5 XMLs)** ou **Menu → Trilhas prontas**.

---

## 6. Conceitos essenciais

### Fluxo
Um **fluxo** é a sua receita de análise: uma sequência de caixas ligadas por setas. Os dados entram
pela primeira caixa e passam de uma para a outra, como numa linha de produção.

### Caixa
Cada **caixa** faz **uma** tarefa: ler notas, ler o SPED, separar, conferir uma regra, somar, gerar
relatório. Para ligar duas caixas, arraste a bolinha da **direita** de uma até a bolinha da
**esquerda** da outra.

### Resultantes e Excluídos (a Trilha de Exclusões)
O Fiscow **nunca apaga dados em silêncio**. Quando uma caixa separa um registro, ele vai para a lista
de **Excluídos** com o **motivo** anotado. Assim você e qualquer revisor conseguem ver exatamente o
que ficou de fora e por quê. Isso é a **trilha de auditoria**.

### Determinístico
Os mesmos arquivos com o mesmo fluxo **sempre** produzem o mesmo resultado. Não há inteligência
artificial nem sorteio nos cálculos, e as frases explicativas são montadas por modelos fixos, então
qualquer pessoa pode refazer a análise e chegar aos mesmos números. Valores em reais são calculados
com precisão exata de centavos.

### Base legal
As regras fiscais do Fiscow citam o **dispositivo legal** (lei, decreto ou artigo) e o período de
**vigência**. Você sempre sabe em que norma cada conferência se baseia.

---

## 7. As caixas

O nome entre parênteses é o usado no modo Especialista.

| Caixa | O que faz, em palavras simples | Exemplo de uso |
|---|---|---|
| **Trazer notas fiscais** (XML NF-e) | Lê os arquivos XML das notas e faz um **check-up de integridade** automático. | Descobrir notas duplicadas, canceladas ou com numeração faltando. |
| **Trazer arquivo SPED** (EFD ICMS/IPI) | Lê o arquivo mensal do SPED Fiscal e entrega a tabela de **um tipo de registro**, como os itens das notas (C170) ou os resumos (C190). | Somar o valor das operações por CFOP declarado ao Fisco. |
| **Separar o que importa** (Filtro Auditável) | Deixa passar só o que atende às condições. O resto vai para os Excluídos com o motivo. | Seguir apenas com notas **autorizadas** pela SEFAZ. |
| **Conferir impostos** (Regra YAML) | Confere se o imposto destacado na nota bate com a alíquota prevista em lei. | Verificar se as vendas internas em SP usaram ICMS de 18%. |
| **Resumir e somar** (Agrupar) | Soma valores por categoria, sem fórmulas. | Total de ICMS por **CFOP** ou por estado. |
| **Consulta avançada** (SQL) | Só no modo Especialista: transforma os dados da caixa anterior com uma consulta somente de leitura (a tabela se chama `input`). | `SELECT ncm, SUM(v_prod) FROM input GROUP BY ncm` |
| **Gerar planilha** (CSV) | Gera uma planilha que abre no Excel em português. | Enviar a lista de divergências para o cliente. |
| **Gerar relatório** (Dossiê) | Monta o relatório final com resumo, memória de cálculo e oportunidades. | Entregar o resultado da revisão. |
| **Anotação** | Um bloco de texto livre no canvas. | Registrar premissas: "Período analisado: jan a mar". |

### Configurando uma caixa
Clique na caixa e use o **painel da direita**. Por exemplo, em **Separar o que importa**:

1. Escolha o **campo** (como `status_nfe`). A lista separa campos de notas (XML) e do SPED.
2. Escolha o **operador** (igual a, diferente de, está na lista, maior que...).
3. Informe o **valor** (como `AUTORIZADA`).
4. Escreva o **motivo de exclusão**, que vai aparecer na Trilha (como "Nota não autorizada na SEFAZ").

---

## 8. Trazendo suas próprias notas fiscais

1. Clique na caixa **Trazer notas fiscais** no canvas.
2. No painel da direita, faça **uma** destas opções:
   - **Arraste** os arquivos `.xml` para a área pontilhada;
   - clique em **Escolher XMLs** e selecione os arquivos;
   - clique em **Abrir Pasta** para usar uma pasta inteira (inclusive de rede).
3. O Fiscow mostra na hora **quantos XMLs encontrou**.
4. Clique em **▶ Executar fluxo**.

> ℹ️ Ao arrastar ou escolher arquivos, cada XML pode ter até 25 MB e cada envio até 20 mil arquivos
> (2 GB no total). Para lotes maiores, use **Abrir Pasta**, que lê os arquivos direto da pasta.

### O que o check-up de integridade verifica

| Verificação | Por que importa |
|---|---|
| **Chave de acesso duplicada** | A mesma nota contada duas vezes infla os totais. |
| **Nota cancelada ou denegada** | Uma nota cancelada não deveria entrar em apurações. |
| **Cabeçalho × itens** | A soma dos itens deveria bater com o total da nota. |
| **Lacunas na numeração** | Números pulados podem indicar notas que faltam no lote. |
| **XML inválido ou inseguro** | Arquivos com construções que NF-e legítimas não usam são ignorados por segurança. |

Os achados aparecem no selo ⚠ da caixa, na aba **Integridade** da tabela e no Dossiê.

> 💡 **Dica:** os XMLs podem ser baixados do portal da SEFAZ do seu estado, do sistema de gestão (ERP)
> da empresa ou fornecidos pelo contador.

---

## 9. Entendendo os resultados

### O funil: quanto seguiu e por quê

Quando uma caixa separa registros, aparece acima da tabela uma **barra** mostrando quantos
**entraram**, quantos **seguiram** (verde) e quantos foram **separados** (vermelho), com uma etiqueta
para cada motivo. **Clique numa etiqueta** para ver só os registros separados por aquele motivo.

![Funil de aprovação acima da tabela](img/04-funil-e-tabela.png)

*Na caixa de separação do exemplo: 6 itens entraram, 4 seguiram e 2 foram separados por motivos diferentes.*

### "De onde veio?": o caminho de uma linha

Clique numa linha da tabela. Aparece a faixa **Linha selecionada** com os botões de explicação.
**De onde veio?** mostra o caminho que aquela linha percorreu: o arquivo de origem e, para cada
caixa, se ela **seguiu adiante**, foi **separada** (com o motivo e a regra) ou **não chegou** àquela
etapa.

![Painel De onde veio?](img/05-de-onde-veio.png)

*A remessa (CFOP 5949) entrou pelo arquivo XML, foi separada no filtro por estar fora do escopo de vendas e não chegou à conferência.*

O caminho funciona para linhas de notas (chave + item) e do SPED (arquivo + linha). Em tabelas de
**resumo** (caixa "Resumir e somar") cada linha já é um total, então o Fiscow avisa que não há um
caminho individual.

### "Entender o cálculo": de onde vem a diferença de ICMS

Na tabela da caixa **Conferir impostos**, selecione um item e clique em **Entender o cálculo**. O
gráfico compara o **ICMS esperado** pela regra, o **ICMS destacado na nota** e a **diferença**, e
logo abaixo vem cada passo da conta escrito por extenso:

![Gráfico Entender o cálculo](img/06-entender-o-calculo.png)

*Base de R$ 2.000,00 × 18% = R$ 360,00 esperados; a nota destacou R$ 400,00 (20%): R$ 40,00 a mais.*

O texto final diz o que a diferença pode significar (crédito a recuperar, imposto a regularizar ou
benefício fiscal não previsto na regra). Ele é um **ponto de atenção para investigar com seu
contador**, e não uma conclusão.

### Recursos da tabela

| Ação | Como fazer |
|---|---|
| Ver os dados de uma caixa | Duplo clique na caixa, ou selecione-a e clique em **Dados** |
| Alternar resultantes/excluídos | Abas **Resultantes** e **Excluídos** no topo da tabela; na caixa de notas há também **Integridade** (check-up) |
| Entender uma coluna | Passe o mouse no nome sublinhado da coluna |
| Buscar em tudo | Campo de busca da tabela |
| Filtrar uma coluna (como no Excel) | Passe o mouse no título da coluna e clique no **funil** |
| Ordenar | Clique no nome da coluna (crescente → decrescente → original) |
| Alargar uma coluna | Arraste a borda direita do título |
| Aumentar a altura da tabela | Arraste a borda de cima da tabela |
| Copiar um valor | Duplo clique na célula |

---

## 10. Explorador SPED: o arquivo do Fisco em árvore

O **SPED Fiscal (EFD ICMS/IPI)** é um arquivo de texto mensal, com milhares de linhas no formato
`|C100|1|0|...|`. Cada linha é um **registro**, e os registros se organizam como um livro: **blocos**
(capítulos), **registros pai** (seções) e **registros filho** (parágrafos). Uma nota fiscal (C100), por
exemplo, tem logo abaixo dela os seus itens (C170) e os seus resumos por imposto (C190).

Abra pelo **Menu → Explorador SPED (árvore)** ou pelo botão **Abrir no Explorador** da caixa SPED. Ele
começa com um **arquivo de exemplo fictício** que tem 3 problemas plantados de propósito, para você
aprender a encontrá-los. Use **Abrir meu arquivo .txt** para explorar o seu.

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

> ℹ️ O Explorador faz **validações estruturais**. A validação oficial completa continua sendo a do
> PVA da Receita Federal.

### Levando o SPED para um fluxo

A caixa **Trazer arquivo SPED** entrega uma tabela de **um registro** (escolha no painel da direita).
Itens e resumos trazem também a chave, o número e o tipo (entrada/saída) da nota pai, em colunas
`c100_*`. Linhas com problema de estrutura vão direto para a aba **Excluídos**, com o motivo.

---

## 11. Trilhas prontas

Para começar sem medo, use **Menu → Trilhas prontas**. Cada trilha monta um fluxo completo, com
arquivos de exemplo e uma **anotação explicando cada passo**.

![Trilhas prontas](img/09-trilhas-prontas.png)

*As três trilhas disponíveis. Depois de carregar, é só clicar em Executar fluxo.*

| Trilha | O que faz |
|---|---|
| **Conferir alíquotas de ICMS** | Confere o ICMS de cada item contra a lei e mostra as diferenças em reais. |
| **Achar notas canceladas ou fora do escopo** | Separa notas que não deveriam entrar nas apurações. |
| **Explorar meu SPED** | Abre o Explorador SPED e resume as notas declaradas por CFOP. |

Um fluxo novo e vazio (**Menu → Novo fluxo em branco**) também mostra as trilhas no canvas.

---

## 12. Perfil da empresa e oportunidades fiscais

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

## 13. Dossiê Executivo: o relatório final

1. Execute um fluxo que tenha a caixa **Gerar relatório**.
2. Clique em **Dossiê** na barra superior.
3. Confira a prévia, que segue o tema claro ou escuro escolhido.
4. Salve em **HTML** (abre em qualquer navegador, ideal para enviar) ou em **Markdown** (texto, ideal
   para versionar ou editar).

O Dossiê traz: o resumo em linguagem simples, os números de cada etapa, o check-up de integridade, a
memória de cálculo das regras com base legal, a trilha de exclusões e as oportunidades do perfil.

> 🔒 O Dossiê contém **dados fiscais confidenciais**. Compartilhe apenas com quem tem autorização.

---

## 14. Data Lake: guardar e compartilhar resultados

O **Data Lake** é uma pasta onde o Fiscow guarda tabelas de resultado em formato **Parquet** e
consultas SQL reutilizáveis, para você ou sua equipe.

- **Publicar um resultado:** depois de executar, selecione a caixa e clique em **Publicar no Lake** na
  barra da tabela. CPFs são publicados **mascarados**.
- **Consultar:** abra **Menu → Data Lake & Queries SQL**, escreva uma consulta e execute.
- **Compartilhar com a equipe:** em **Pasta do Lake**, aponte para uma pasta compartilhada (rede
  interna, OneDrive ou SharePoint). Todos com acesso à pasta veem as mesmas tabelas e consultas.

> 🔒 As consultas rodam num **ambiente isolado**: só enxergam as tabelas do Lake e da análise, e não
> conseguem ler nem gravar outros arquivos do computador. Mesmo assim, prefira consultas
> (`.query.json`) de **fontes de confiança**.

---

## 15. Salvar e reabrir fluxos

- **Menu → Salvar fluxo (.fiscow.json):** guarda a receita da análise (caixas, ligações e
  configurações). **As notas fiscais não vão dentro do arquivo**, só a indicação de onde estão.
- **Menu → Abrir fluxo (.fiscow.json):** reabre uma receita salva.
- **Menu → Novo fluxo em branco:** começa do zero.

O arquivo `.fiscow.json` é pequeno e pode ser enviado a colegas para que eles repitam a mesma análise
sobre os próprios arquivos.

---

## 16. Privacidade e onde ficam seus dados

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
| `%LOCALAPPDATA%\Fiscow\datalake` | Data Lake padrão (se você não escolher outra pasta) |
| `%LOCALAPPDATA%\Fiscow\logs` | Registro técnico do app (sem conteúdo de notas nem documentos pessoais) |

Para abrir, cole `%LOCALAPPDATA%\Fiscow` na barra de endereço do Explorador de Arquivos.

> Para a equipe de TI: o prazo da limpeza automática pode ser alterado pela variável de ambiente
> `FISCOW_RETENTION_DAYS` (0 desliga a limpeza).

---

## 17. Problemas comuns

| Sintoma | Solução |
|---|---|
| "O Windows protegeu o computador" ao instalar | **Mais informações → Executar assim mesmo** (veja a [seção 2](#2-instalação)). |
| A janela abre em branco | Instale ou atualize o **Microsoft Edge WebView2 Runtime** e reabra. |
| O portátil não abre | Extraia o `.zip` inteiro antes. Não rode de dentro do arquivo compactado. |
| "Sessão inválida. Feche e abra o Fiscow novamente." | O motor interno foi reiniciado. Feche e abra o app. |
| "0 XMLs encontrados" | Confira se a pasta tem arquivos terminados em `.xml` diretamente nela (não em subpastas). |
| "O arquivo passa de 25 MB" ou "O lote passa de 2 GB" | Use **Abrir Pasta** em vez de arrastar os arquivos. |
| Uma caixa fica com erro | Verifique se ela está **ligada** a uma caixa anterior e se a configuração está completa (o painel da direita indica o problema). |
| "Esta consulta tenta acessar arquivos..." | Consultas SQL só podem ler as tabelas da análise (`input`) e do Data Lake. Use apenas `SELECT` ou `WITH`. |
| "A consulta excedeu o tempo limite" | A consulta passou de 30 segundos. Filtre ou resuma os dados antes. |
| O Explorador SPED diz "Selecione um arquivo .txt" | O SPED Fiscal é um arquivo `.txt`. Arquivos `.zip` precisam ser extraídos antes. |
| O antivírus bloqueou o Fiscow | Confira o hash no `SHA256SUMS.txt` e adicione uma exceção, se a política da sua empresa permitir. |

Encontrou um erro? Abra uma *issue* na página do projeto no GitHub descrevendo o passo a passo,
**sem anexar notas fiscais ou SPED reais**. Use dados fictícios. Para falhas de segurança, siga a
política em `SECURITY.md` e não abra uma issue pública.

---

## 18. Glossário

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
| **NCM** | Nomenclatura Comum do Mercosul: o código de 8 dígitos que classifica o produto. |
| **UF** | Unidade Federativa, ou seja, o estado (SP, RJ, MG...). |
| **ICMS-ST** | Substituição Tributária: quando uma empresa da cadeia recolhe o ICMS das etapas seguintes. |
| **Operação interestadual** | Venda ou remessa entre estados diferentes, com alíquotas próprias (4%, 7% ou 12%). |
| **SPED / EFD** | Sistema Público de Escrituração Digital. A EFD ICMS/IPI é o arquivo mensal em que a empresa informa ao Fisco suas notas, apuração e estoque. |
| **Registro** | Uma linha do arquivo SPED, identificada por um código como C100 (nota), C170 (item) ou C190 (resumo). |
| **Bloco** | Um capítulo do arquivo SPED que agrupa registros do mesmo assunto (C = notas, E = apuração...). |
| **Nível hierárquico** | A "profundidade" do registro na árvore: o pai de uma linha é a linha anterior mais próxima com nível menor. |
| **Trilha de Exclusões** | A lista de tudo o que foi separado, com o motivo. |
| **Check-up de integridade** | Verificação automática da qualidade dos dados antes da análise. |
| **Dossiê** | O relatório final da análise. |
| **Data Lake** | Uma pasta organizada para guardar tabelas de resultado e consultas. |
| **Parquet** | Formato de arquivo de tabela, compacto e rápido, usado pelo Data Lake. |
| **SQL** | Linguagem para consultar tabelas de dados. |
| **LGPD** | Lei Geral de Proteção de Dados (Lei 13.709/2018). |

---

## 19. Atualizar e desinstalar

- **Atualizar:** baixe o novo instalador na página de Releases e execute-o por cima. Seus dados em
  `%LOCALAPPDATA%\Fiscow` são mantidos. Na versão portátil, substitua a pasta.
- **Desinstalar (Instalador):** *Configurações → Aplicativos → Fiscow → Desinstalar*, ou
  *Menu Iniciar → Fiscow → Desinstalar Fiscow*.
- **Remover tudo:** depois de desinstalar, apague a pasta `%LOCALAPPDATA%\Fiscow` para remover
  também os resultados e os envios.

---

*Fiscow é software livre sob a licença MIT, fornecido "no estado em que se encontra", sem garantias.
Os resultados devem ser validados por profissional habilitado antes de qualquer decisão fiscal.*
