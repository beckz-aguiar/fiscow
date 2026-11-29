# Guia do Usuário: Fiscow

**Versão do guia:** 0.1.0 · **Aplica-se a:** Fiscow 0.1.0 para Windows

> O Fiscow ajuda a **revisar notas fiscais eletrônicas (NF-e)** de forma visual, explicando cada
> passo. Ele roda **só no seu computador**: nenhum arquivo é enviado para a internet.
>
> O Fiscow **apoia** a revisão tributária e **não substitui** a análise de um contador ou advogado
> tributarista habilitado.

---

## Sumário

1. [Para quem é este guia](#1-para-quem-é-este-guia)
2. [Instalação](#2-instalação)
3. [Conhecendo a tela](#3-conhecendo-a-tela)
4. [Sua primeira análise em 1 minuto](#4-sua-primeira-análise-em-1-minuto)
5. [Conceitos essenciais](#5-conceitos-essenciais)
6. [As 8 caixas](#6-as-8-caixas)
7. [Trazendo suas próprias notas fiscais](#7-trazendo-suas-próprias-notas-fiscais)
8. [Explorando os resultados na tabela](#8-explorando-os-resultados-na-tabela)
9. [Perfil da empresa e oportunidades fiscais](#9-perfil-da-empresa-e-oportunidades-fiscais)
10. [Dossiê Executivo: o relatório final](#10-dossiê-executivo-o-relatório-final)
11. [Data Lake: guardar e compartilhar resultados](#11-data-lake-guardar-e-compartilhar-resultados)
12. [Salvar e reabrir fluxos](#12-salvar-e-reabrir-fluxos)
13. [Privacidade e onde ficam seus dados](#13-privacidade-e-onde-ficam-seus-dados)
14. [Problemas comuns](#14-problemas-comuns)
15. [Glossário](#15-glossário)
16. [Atualizar e desinstalar](#16-atualizar-e-desinstalar)

---

## 1. Para quem é este guia

| Se você é... | Comece por |
|---|---|
| **Empresário ou gestor** que quer entender os impostos da empresa | Seções [4](#4-sua-primeira-análise-em-1-minuto), [5](#5-conceitos-essenciais) e [10](#10-dossiê-executivo-o-relatório-final) |
| **Estudante** de contabilidade ou direito tributário | Seções [4](#4-sua-primeira-análise-em-1-minuto) a [6](#6-as-8-caixas) e o [Glossário](#15-glossário) |
| **Auditor, contador ou analista fiscal** | Seções [6](#6-as-8-caixas), [7](#7-trazendo-suas-próprias-notas-fiscais), [8](#8-explorando-os-resultados-na-tabela) e [11](#11-data-lake-guardar-e-compartilhar-resultados) |

Palavras técnicas aparecem em **negrito** na primeira vez e estão explicadas no [Glossário](#15-glossário).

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
| `Fiscow-0.1.0-setup.exe` (**Instalador**, recomendado) | Uso no dia a dia. Cria atalho no Menu Iniciar (e, se quiser, na área de trabalho) e pode ser desinstalado pelo Windows. |
| `Fiscow-0.1.0-portable.zip` (**Portátil**) | Para testar sem instalar ou usar a partir de um pendrive ou pasta de rede. |

### Instalando (Instalador)

1. Dê duplo clique em `Fiscow-0.1.0-setup.exe`.
2. Se o Windows mostrar **"O Windows protegeu o computador"** (SmartScreen), clique em
   **Mais informações → Executar assim mesmo**. O aviso aparece porque esta primeira versão ainda não
   tem assinatura digital de código, e não indica vírus. Se quiser, confira a integridade do arquivo
   (veja abaixo).
3. Siga o assistente (em português). A instalação é feita só para o seu usuário, em
   `%LOCALAPPDATA%\Programs\Fiscow`.
4. Marque **"Abrir o Fiscow agora"** e conclua.

### Usando a versão Portátil

1. Clique com o botão direito em `Fiscow-0.1.0-portable.zip` → **Extrair tudo...**
2. Abra a pasta extraída `Fiscow` e dê duplo clique em **`Fiscow.exe`**.

> ⚠️ Não execute o `Fiscow.exe` de dentro do `.zip` sem extrair, porque o programa não vai funcionar.

### Conferindo a integridade do download (opcional)

Cada release traz o arquivo `SHA256SUMS.txt`. Para conferir, abra o PowerShell na pasta do download e rode:

```powershell
Get-FileHash .\Fiscow-0.1.0-setup.exe -Algorithm SHA256
```

O código exibido deve ser **idêntico** ao que está no `SHA256SUMS.txt`.

---

## 3. Conhecendo a tela

```text
┌──────────────────────────────────────────────────────────────────────────┐
│ [Menu ▾]  Nome do fluxo            [☀/☾]  [▶ Executar fluxo]  [Dossiê]  │ ← Barra superior
├────┬─────────────────────────────────────────────────┬───────────────────┤
│ XML│                                                 │                   │
│Filt│        CANVAS                                   │  PAINEL DE        │
│Regr│   [Importar XML] ──► [Filtro] ──► [Regra] ...   │  CONFIGURAÇÃO     │
│Agru│                                                 │  da caixa         │
│SQL │                                     [mini-mapa] │  selecionada      │
│CSV ├─────────────────────────────────────────────────┤                   │
│Doss│  TABELA DE DADOS (Resultantes | Excluídos)      │  (arraste a borda │
│Nota│  busca · filtros por coluna · Publicar no Lake  │   para alargar)   │
└────┴─────────────────────────────────────────────────┴──────────── 🐄 ──┘
  ↑ Paleta de caixas                                         Vaquinha Guia ↑
```

- **Barra superior:** o **Menu** (fluxos, perfil da empresa, Data Lake, Guia), o nome do fluxo, a
  troca de **modo claro/escuro**, **Executar fluxo** e **Dossiê**.
- **Paleta (esquerda):** clique em uma caixa para adicioná-la ao canvas. O botão **Dados** abre ou
  fecha a tabela.
- **Canvas (centro):** onde você monta o passo a passo da análise. Use a roda do mouse para zoom e
  arraste o fundo para mover a visão.
- **Painel de configuração (direita):** aparece ao clicar em uma caixa e mostra o que ela faz e as
  opções dela.
- **Tabela de dados (embaixo):** mostra o resultado da caixa selecionada.
- **Vaquinha Guia 🐄:** ajuda rápida por tópicos, com busca de dúvidas. Pode ser ocultada ou
  reativada pelo Menu.

---

## 4. Sua primeira análise em 1 minuto

O Fiscow já abre com um **fluxo de exemplo** montado sobre 5 notas fiscais fictícias e didáticas
(uma venda interna, uma interestadual, uma remessa, uma nota cancelada e uma duplicada).

1. Clique em **▶ Executar fluxo**, no canto superior direito.
2. Observe as caixas: cada uma mostra quantos registros **entraram**, quantos **seguiram (✓)** e
   quantos foram **separados (✕)**.
3. Dê **duplo clique** em uma caixa para ver os dados dela na tabela de baixo.
4. Na tabela, alterne entre as abas **Resultantes** (o que seguiu adiante) e **Excluídos**. Na aba Excluídos, a coluna
   `motivo_exclusao` explica **por que** cada registro foi separado.
5. Clique em **Dossiê** para ver o relatório final, pronto para salvar ou enviar.

Se o fluxo de exemplo sumir, use **Menu → Carregar exemplo (5 XMLs)** para trazê-lo de volta.

---

## 5. Conceitos essenciais

### Fluxo
Um **fluxo** é a sua receita de análise: uma sequência de caixas ligadas por setas. Os dados entram
pela primeira caixa e passam de uma para a outra, como numa linha de produção.

### Caixa
Cada **caixa** faz **uma** tarefa: ler notas, filtrar, conferir uma regra, somar, gerar relatório.
Para ligar duas caixas, arraste a bolinha da **direita** de uma até a bolinha da **esquerda** da
outra.

### Resultantes e Excluídos (a Trilha de Exclusões)
O Fiscow **nunca apaga dados em silêncio**. Quando uma caixa separa um registro, ele vai para a lista
de **Excluídos** com o **motivo** anotado. Assim você e qualquer revisor conseguem ver exatamente o
que ficou de fora e por quê. Isso é a **trilha de auditoria**.

### Determinístico
Os mesmos arquivos com o mesmo fluxo **sempre** produzem o mesmo resultado. Não há inteligência
artificial nem sorteio nos cálculos, então qualquer pessoa pode refazer a análise e chegar aos mesmos
números.

### Base legal
As regras fiscais do Fiscow citam o **dispositivo legal** (lei, decreto ou artigo) e o período de
**vigência**. Você sempre sabe em que norma cada conferência se baseia.

---

## 6. As 8 caixas

| Caixa | O que faz, em palavras simples | Exemplo de uso |
|---|---|---|
| **XML**: Importar XML NF-e | Lê os arquivos de notas fiscais e faz um **check-up de qualidade** automático. | Descobrir notas duplicadas, canceladas ou com numeração faltando. |
| **Filtro**: Filtro Auditável | Deixa passar só o que atende às condições. O resto vai para os Excluídos com o motivo. | Seguir apenas com notas **autorizadas** pela SEFAZ. |
| **Regra**: Regra Fiscal | Confere se o imposto destacado na nota bate com a alíquota esperada pela lei. | Verificar se as vendas internas em SP usaram ICMS de 18%. |
| **Agrupar**: Agrupar/Totalizar | Soma valores por categoria, sem fórmulas. | Total de ICMS por **CFOP** ou por estado. |
| **SQL**: Consulta SQL | Para quem conhece SQL: transforma os dados da caixa anterior com uma consulta somente de leitura (a tabela se chama `input`). | `SELECT ncm, SUM(v_prod) FROM input GROUP BY ncm` |
| **CSV**: Exportar CSV | Gera uma planilha que abre no Excel em português. | Enviar a lista de divergências para o cliente. |
| **Dossiê**: Dossiê Executivo | Monta o relatório final com resumo, memória de cálculo e oportunidades. | Entregar o resultado da revisão. |
| **Nota**: Anotação | Um bloco de texto livre no canvas. | Registrar premissas: "Período analisado: jan a mar". |

### Configurando uma caixa
Clique na caixa e use o **painel da direita**. Por exemplo, no **Filtro**:

1. Escolha o **campo** (como `status_nfe`).
2. Escolha o **operador** (igual a, diferente de, está na lista, maior que...).
3. Informe o **valor** (como `AUTORIZADA`).
4. Escreva o **motivo de exclusão**, que vai aparecer na Trilha (como "Nota não autorizada na SEFAZ").

---

## 7. Trazendo suas próprias notas fiscais

1. Clique na caixa **Importar XML NF-e** no canvas.
2. No painel da direita, faça **uma** destas opções:
   - **Arraste** os arquivos `.xml` para a área pontilhada;
   - clique em **Escolher XMLs** e selecione os arquivos;
   - clique em **Abrir Pasta** para usar uma pasta inteira (inclusive de rede).
3. O Fiscow mostra na hora **quantos XMLs encontrou**.
4. Clique em **▶ Executar fluxo**.

### O que o check-up de qualidade verifica

| Verificação | Por que importa |
|---|---|
| **Chave de acesso duplicada** | A mesma nota contada duas vezes infla os totais. |
| **Nota cancelada ou denegada** | Uma nota cancelada não deveria entrar em apurações. |
| **Cabeçalho × itens** | A soma dos itens deveria bater com o total da nota. |
| **Lacunas na numeração** | Números pulados podem indicar notas que faltam no lote. |

Os achados aparecem no selo da caixa XML, na aba **Integridade** da tabela e no Dossiê.

> 💡 **Dica:** os XMLs podem ser baixados do portal da SEFAZ do seu estado, do sistema de gestão (ERP)
> da empresa ou fornecidos pelo contador.

---

## 8. Explorando os resultados na tabela

| Ação | Como fazer |
|---|---|
| Ver os dados de uma caixa | Duplo clique na caixa, ou selecione-a e clique em **Dados** |
| Alternar resultantes/excluídos | Abas **Resultantes** e **Excluídos** no topo da tabela; na caixa XML há também **Integridade** (check-up de qualidade) |
| Buscar em tudo | Campo de busca da tabela |
| Filtrar uma coluna (como no Excel) | Passe o mouse no título da coluna e clique no **funil** |
| Ordenar | Clique no nome da coluna (crescente → decrescente → original) |
| Alargar uma coluna | Arraste a borda direita do título |
| Aumentar a altura da tabela | Arraste a borda de cima da tabela |
| Copiar um valor | Duplo clique na célula |

---

## 9. Perfil da empresa e oportunidades fiscais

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

## 10. Dossiê Executivo: o relatório final

1. Execute o fluxo.
2. Clique em **Dossiê** na barra superior.
3. Confira a prévia, que segue o tema claro ou escuro escolhido.
4. Salve em **HTML** (abre em qualquer navegador, ideal para enviar) ou em **Markdown** (texto, ideal
   para versionar ou editar).

O Dossiê traz: o resumo em linguagem simples, os números de cada etapa, o check-up de qualidade, a
memória de cálculo das regras com base legal, a trilha de exclusões e as oportunidades do perfil.

> 🔒 O Dossiê contém **dados fiscais confidenciais**. Compartilhe apenas com quem tem autorização.

---

## 11. Data Lake: guardar e compartilhar resultados

O **Data Lake** é uma pasta onde o Fiscow guarda tabelas de resultado em formato **Parquet** e
consultas SQL reutilizáveis, para você ou sua equipe.

- **Publicar um resultado:** depois de executar, selecione a caixa e clique em **Publicar no Lake** na
  barra da tabela.
- **Consultar:** abra **Menu → Data Lake & Queries SQL**, escreva uma consulta e execute.
- **Compartilhar com a equipe:** em **Pasta do Lake**, aponte para uma pasta compartilhada (rede
  interna, OneDrive ou SharePoint). Todos com acesso à pasta veem as mesmas tabelas e consultas.

> ⚠️ **Segurança:** só importe consultas (`.query.json`) e use pastas compartilhadas de **fontes de
> confiança**. Trate uma consulta recebida como trataria uma planilha com macros.

---

## 12. Salvar e reabrir fluxos

- **Menu → Salvar fluxo (.fiscow.json):** guarda a receita da análise (caixas, ligações e
  configurações). **As notas fiscais não vão dentro do arquivo**, só a indicação de onde estão.
- **Menu → Abrir fluxo (.fiscow.json):** reabre uma receita salva.
- **Menu → Novo fluxo em branco:** começa do zero.

O arquivo `.fiscow.json` é pequeno e pode ser enviado a colegas para que eles repitam a mesma análise
sobre os próprios arquivos.

---

## 13. Privacidade e onde ficam seus dados

- O Fiscow **não envia nada para a internet**: não tem login, propaganda nem coleta de uso.
- Notas fiscais podem conter **dados pessoais** (como o CPF de clientes pessoa física). Trate os
  resultados conforme a **LGPD** e as políticas da sua empresa.
- Arquivos de trabalho ficam em:

| Pasta | O que contém |
|---|---|
| `%LOCALAPPDATA%\Fiscow\runs` | Resultados de cada execução |
| `%LOCALAPPDATA%\Fiscow\uploads` | Cópias dos XMLs enviados por arrastar e soltar |
| `%LOCALAPPDATA%\Fiscow\datalake` | Data Lake padrão (se você não escolher outra pasta) |

Para abrir, cole `%LOCALAPPDATA%\Fiscow` na barra de endereço do Explorador de Arquivos. Você pode
**apagar** o conteúdo de `runs` e `uploads` com o Fiscow fechado sempre que quiser liberar espaço ou
encerrar uma análise. Uma limpeza automática está prevista para as próximas versões.

---

## 14. Problemas comuns

| Sintoma | Solução |
|---|---|
| "O Windows protegeu o computador" ao instalar | **Mais informações → Executar assim mesmo** (veja a [seção 2](#2-instalação)). |
| A janela abre em branco | Instale ou atualize o **Microsoft Edge WebView2 Runtime** e reabra. |
| O portátil não abre | Extraia o `.zip` inteiro antes. Não rode de dentro do arquivo compactado. |
| "0 XMLs encontrados" | Confira se a pasta tem arquivos terminados em `.xml` diretamente nela (não em subpastas). |
| Uma caixa fica com erro | Verifique se ela está **ligada** a uma caixa anterior e se a configuração está completa (o painel da direita indica o problema). |
| A consulta SQL é recusada | Use apenas `SELECT` ou `WITH` sobre a tabela `input`. Comandos que alteram dados são bloqueados por segurança. |
| O antivírus bloqueou o Fiscow | Confira o hash no `SHA256SUMS.txt` e adicione uma exceção, se a política da sua empresa permitir. |

Encontrou um erro? Abra uma *issue* na página do projeto no GitHub descrevendo o passo a passo,
**sem anexar notas fiscais reais**. Use dados fictícios.

---

## 15. Glossário

| Termo | O que significa |
|---|---|
| **NF-e** | Nota Fiscal Eletrônica de mercadorias. É um arquivo XML assinado digitalmente e autorizado pela SEFAZ. |
| **XML** | O formato de arquivo em que a NF-e é gerada e guardada. |
| **Chave de acesso** | Código de 44 dígitos que identifica uma NF-e de forma única no país. |
| **SEFAZ** | Secretaria da Fazenda do estado, que autoriza ou rejeita as notas. |
| **ICMS** | Imposto estadual sobre circulação de mercadorias e alguns serviços. |
| **Alíquota** | O percentual do imposto (por exemplo, 18%). |
| **Base de cálculo** | O valor sobre o qual a alíquota é aplicada. |
| **CFOP** | Código Fiscal de Operações e Prestações: diz **que tipo de operação** é (venda, devolução, remessa...). Começa com 5 para operações dentro do estado e com 6 para operações entre estados. |
| **CST** | Código de Situação Tributária: diz **como** o imposto incide (tributado, isento, com substituição...). |
| **NCM** | Nomenclatura Comum do Mercosul: o código de 8 dígitos que classifica o produto. |
| **UF** | Unidade Federativa, ou seja, o estado (SP, RJ, MG...). |
| **ICMS-ST** | Substituição Tributária: quando uma empresa da cadeia recolhe o ICMS das etapas seguintes. |
| **Operação interestadual** | Venda ou remessa entre estados diferentes, com alíquotas próprias (4%, 7% ou 12%). |
| **Data Quality** | Verificação da qualidade e da integridade dos dados antes da análise. |
| **Trilha de Exclusões** | A lista de tudo o que foi separado, com o motivo. |
| **Dossiê** | O relatório final da análise. |
| **Data Lake** | Uma pasta organizada para guardar tabelas de resultado e consultas. |
| **Parquet** | Formato de arquivo de tabela, compacto e rápido, usado pelo Data Lake. |
| **SQL** | Linguagem para consultar tabelas de dados. |
| **SPED / EFD** | Sistema Público de Escrituração Digital. A EFD é o arquivo mensal que a empresa entrega ao Fisco. O suporte a SPED está em desenvolvimento. |
| **LGPD** | Lei Geral de Proteção de Dados (Lei 13.709/2018). |

---

## 16. Atualizar e desinstalar

- **Atualizar:** baixe o novo instalador na página de Releases e execute-o por cima. Seus dados em
  `%LOCALAPPDATA%\Fiscow` são mantidos. Na versão portátil, substitua a pasta.
- **Desinstalar (Instalador):** *Configurações → Aplicativos → Fiscow → Desinstalar*, ou
  *Menu Iniciar → Fiscow → Desinstalar Fiscow*.
- **Remover tudo:** depois de desinstalar, apague a pasta `%LOCALAPPDATA%\Fiscow` para remover
  também os resultados e os uploads.

---

*Fiscow é software livre sob a licença MIT, fornecido "no estado em que se encontra", sem garantias.
Os resultados devem ser validados por profissional habilitado antes de qualquer decisão fiscal.*
