# Spec 0017 — Raio-X do imposto: o caminho do dinheiro em Sankey

- **Status:** Implementada (0.3, não lançada); CS-001 (teste com usuários) pendente · **Data:** 2026-11-30
- **Origem:** conversa com o usuário em 2026-11-30: "simplificar a visualização do processo de forma
  didática, algo disruptivo", com o Sankey como visão principal ao lado do canvas.
- **Proposta:** [proposal.md](proposal.md)

> Descreve **o quê** e **por quê**. Bibliotecas, componentes e formatos de dados ficam no `plan.md`.

## Visão

O Estúdio passa a ter **duas visões da mesma análise, com o mesmo destaque**:

| Visão | Pergunta que responde | Para quem |
|---|---|---|
| **Processo** (canvas atual) | "Como os dados foram tratados?" | Quem pensa em etapas: analista, auditor |
| **Dinheiro** (Sankey, novo) | "Para onde foi cada real, com que regra e está certo?" | Todos, inclusive quem não conhece o processo |

O processo não muda: a visão Dinheiro é uma forma didática de **ver** a mesma execução, com o mesmo
determinismo, a mesma rastreabilidade e as mesmas regras.

## Princípios de experiência

1. **Subiu, viu.** Depois do upload, o gráfico aparece sem montar fluxo nem clicar em "Executar".
   Na primeira vez por empresa, antes dele, no máximo duas perguntas didáticas.
2. **Uma linguagem visual, vários níveis de zoom.** Um único Sankey, controlado por *escopo* e
   *agrupamento*, com uma trilha de navegação (lote › produto › nota › item).
3. **Contexto nunca se perde.** A regra abre por cima da análise; a faixa clicada filtra a tabela
   abaixo; as visões Processo e Dinheiro trocam de lugar sem perder a seleção.
4. **Números sempre visíveis.** O gráfico dá a intuição; os valores exatos ficam ao lado e na tabela.
5. **Nada escondido.** O que não foi conferido (sem regra, sem dados, aguardando informação)
   aparece como faixa própria.
6. **Fato e hipótese nunca se confundem.** Correção pela regra é sólida; simulação (fase futura) é
   tracejada e rotulada.
7. **Duas camadas de texto.** Essencial: "Imposto embutido no preço: R$ 180". Especialista:
   "ICMS · CST 00 · 18% sobre R$ 1.000 · RICMS/SP art. 52, I".

## Histórias de usuário

### H1 — Subiu, viu (Prioridade P1)
**Como** empresário leigo, **quero** arrastar minhas notas e ver na hora para onde vai o dinheiro,
**para** entender os impostos sem aprender a montar um fluxo.

**Teste independente:** arrastar um lote fictício numa instalação nova e chegar ao gráfico sem abrir
o canvas.

**Cenários de aceite**
1. **Dado** a tela inicial, **Quando** o usuário arrasta um XML, vários ou uma pasta, **Então** o
   Fiscow lê as notas e, se faltar informação sobre a empresa (H2), faz as perguntas; em seguida
   mostra a visão Dinheiro já preenchida.
2. **Dado** uma empresa cujas respostas já estão guardadas, **Quando** um novo lote dela é enviado,
   **Então** o gráfico aparece sem nenhuma pergunta, com a linha discreta "Lucro Real · alterar".
3. **Dado** um lote grande, **Quando** a leitura termina, **Então** a decomposição do valor
   ("Como está") aparece primeiro e a conferência (situações e regras) é completada em seguida, com
   o andamento visível.
4. **Dado** que o gráfico apareceu, **Quando** o usuário abre a visão Processo, **Então** vê o fluxo
   que o gerou (leitura, check-up e conferência), já montado e editável.

### H2 — Perguntas didáticas antes de gerar (P1)
**Como** usuário que não sabe o que o Fiscow precisa, **quero** que ele pergunte só o necessário,
explicando por quê, **para** não errar a conferência nem travar.

**Cenários de aceite**
1. **Dado** notas de uma empresa do regime normal (campo CRT = 3), **Quando** o regime de PIS/COFINS
   não é conhecido, **Então** o Fiscow pergunta "Lucro Real ou Lucro Presumido?", explica a
   consequência de cada opção (alíquotas e direito a crédito) e marca uma **sugestão com o motivo**
   (ex.: "as notas usam PIS de 1,65%"), sem selecioná-la por conta própria.
2. **Dado** notas com CRT de Simples Nacional ou MEI, **Então** a pergunta de regime não aparece, e o
   gráfico explica que PIS/COFINS são recolhidos no DAS (e não mostra isso como "sem imposto").
3. **Dado** que o usuário responde "Não sei", **Então** o Fiscow confere o que não depende do regime
   (ICMS, IPI, ST), mostra PIS/COFINS como faixa "aguardando o regime" e explica como descobrir.
4. **Dado** um lote com notas emitidas e recebidas por CNPJs diferentes, **Quando** não está claro
   qual é a empresa analisada, **Então** o Fiscow pergunta "Qual destas empresas é a sua?", sugerindo
   a que mais aparece, e explica que isso define o que é imposto devido (vendas) e o que é crédito
   (compras).
5. **Dado** respostas dadas uma vez, **Então** elas ficam no perfil da empresa (pelo CNPJ) e podem ser
   alteradas depois; alterar refaz o gráfico.
6. Nunca mais de duas perguntas no primeiro uso; nenhuma pergunta sobre o que o XML já informa
   (UF de origem e destino, CRT, CFOP, CST).

### H3 — Duas visões com o mesmo destaque (P1)
**Como** auditor, **quero** alternar entre o processo e o dinheiro da mesma análise, **para**
explicar o resultado e provar como ele foi obtido.

**Cenários de aceite**
1. **Dado** uma análise aberta, **Então** o topo do Estúdio mostra a alternância
   **[Processo] [Dinheiro]**, no mesmo nível.
2. **Dado** a etapa "Conferir impostos" selecionada no canvas, **Quando** o usuário vai para Dinheiro,
   **Então** o gráfico abre focado no que aquela etapa conferiu.
3. **Dado** uma faixa selecionada no Sankey, **Quando** o usuário pede "ver no processo", **Então** o
   canvas destaca a etapa e a regra que produziram aquela faixa.
4. O modo Essencial abre em Dinheiro por padrão; o Especialista, em Processo. A última escolha do
   usuário prevalece.

### H4 — O Sankey (P1)
**Como** qualquer usuário, **quero** ver o valor total se dividindo até cada imposto e a situação de
cada um, **para** entender a composição e onde há diferença.

**Estrutura das colunas** (sempre a mesma leitura; muda só o recorte da primeira):
1. **Origem / agrupamento:** total do escopo, dividido pelo agrupamento escolhido.
2. **Composição do valor da nota:** mercadoria (com os impostos "por dentro"), impostos "por fora"
   (IPI, ICMS-ST, FCP-ST, II), frete, seguro, outras despesas e desconto. A soma reproduz a fórmula
   oficial do valor da nota (ver Regras de negócio).
3. **Tributo e regra:** ICMS, PIS, COFINS etc., cada faixa com a regra aplicada e a alíquota; e a
   fatia "sem tributos" (o que sobra do preço).
4. **Situação:** conforme · imposto a mais · imposto a menos · dados insuficientes · sem regra ·
   aguardando informação.

**Escopo** (o que entra): um item · uma nota · um produto (todas as notas) · o lote ou um filtro dele.
**Agrupamento** (a primeira divisão): por operação (venda interna, interestadual, remessa...) · por
produto (código) · por NCM · por nota · por cliente ou fornecedor · por UF de destino.

**Cenários de aceite**
1. **Dado** um lote, **Então** o padrão é escopo = lote e agrupamento = operação.
2. **Dado** uma faixa de produto, **Quando** o usuário clica nela, **Então** o escopo passa a ser
   aquele produto e a trilha mostra "Lote › Produto P003 (Parafuso M6)"; o mesmo vale para nota e
   item. Clicar num nível da trilha volta a ele.
3. **Dado** qualquer faixa, **Quando** o usuário passa o mouse ou foca com o teclado, **Então** vê o
   valor exato, a quantidade de itens e o percentual do escopo.
4. **Dado** uma faixa, **Quando** clicada, **Então** a tabela abaixo é filtrada para os itens dela.
5. **Dado** muitas categorias, **Então** as menores se juntam em "Outros" (expansível) e o gráfico
   mantém no máximo 4 colunas legíveis.
6. **Dado** itens sem regra ou sem dados, **Então** eles aparecem como faixas próprias, cinzas, com o
   motivo; nunca somem do total.
7. **Dado** uma nota cujos valores não fecham com o valor total informado, **Então** a diferença
   aparece como faixa "não explicado" e vira um achado no check-up.

### H5 — Da faixa à regra exata (P1)
**Como** auditor, **quero** clicar numa faixa e ver a regra que a produziu, na versão usada naquele
cálculo, **para** confiar no número e mostrar a base legal.

**Cenários de aceite**
1. **Dado** uma faixa com regra, **Então** ela mostra um selo curto (ex.: "ICMS 18% · RICMS/SP
   art. 52, I").
2. **Quando** o selo é clicado, **Então** abre um painel **por cima da análise** com: título,
   alíquota, condições, dispositivo legal, vigência, fonte e a versão do pacote; e o botão "Abrir em
   Regras tributárias".
3. **Dado** que a regra foi editada depois do cálculo, **Então** o painel mostra a versão usada no
   cálculo (identificada pelo manifesto da execução) e avisa: "Esta regra mudou depois desta análise".
4. **Dado** "Abrir em Regras tributárias", **Então** a aba nova abre **exatamente** naquela regra.

### H6 — Como está, como deveria ser e comparar (P1)
**Como** empresário, **quero** ver o gráfico corrigido pela regra, **para** entender o efeito da
correção.

**Cenários de aceite**
1. **Dado** o Sankey, **Então** há a alternância **[Como está] [Como deveria ser] [Comparar]**.
2. **Como está** usa os valores declarados na nota; **Como deveria ser**, os valores esperados pela
   regra; a troca entre os dois é animada (as faixas engrossam ou afinam).
3. **Comparar** mostra um único gráfico com as diferenças destacadas por cor, ícone e valor
   ("▲ R$ 4 a mais", "▼ R$ 20 a menos") e o resumo "Se corrigido: R$ X a regularizar · R$ Y a
   recuperar".
4. **Dado** itens sem dados ou sem regra, **Então** eles continuam cinzas em "Como deveria ser"
   (o Fiscow não inventa valores).
5. **Dado** uma diferença, **Então** o painel dela traz a orientação didática de como se resolve, com
   fonte (ex.: imposto a menos → em geral, nota fiscal complementar; a Carta de Correção não pode
   alterar base de cálculo, alíquota nem valor do imposto).
6. Simulações de oportunidades (créditos, regimes) **não** fazem parte desta spec; quando vierem,
   usarão desenho tracejado e o selo "Simulação".

### H7 — Guias SPED e Regras tributárias em abas separadas (P1)
**Como** usuário, **quero** separar "como preencher o arquivo" de "quanto o imposto deveria ser",
**para** não confundir validação de arquivo com regra de cálculo.

**Cenários de aceite**
1. **Dado** o menu principal, **Então** existem duas abas: **Guias SPED** (registros, campos,
   validações estruturais, versões dos guias oficiais) e **Regras tributárias** (pacotes de regras,
   alíquotas, condições, vigência, dispositivo legal, fonte e edição).
2. A aba **Reforma Tributária** passa a ficar em Regras tributárias.
3. Cada regra tem um endereço próprio (pacote + regra + versão) usado pelos links do Sankey, do
   Dossiê e de "Entender esta linha".
4. As funções atuais (editar, restaurar padrão, atualizar guias) continuam disponíveis, cada uma na
   aba certa.
5. **Dado** uma faixa ou um valor que veio de um arquivo SPED, **Quando** o usuário pede a origem do
   dado, **Então** um link "o que é este campo" abre, **por cima da análise**, o registro e o campo
   exatos no Guia SPED (ex.: C170 › VL_BC_ICMS), com a explicação, o formato e as validações; o
   botão "Abrir em Guias SPED" leva à aba completa. O Guia SPED é material de consulta acessado no
   contexto, não um passo obrigatório do caminho principal.

### H8 — Entender esta linha com o Sankey do item (P2)
1. **Dado** um item clicado na tabela, **Então** o painel lateral mostra o Sankey do item (escopo =
   item), substituindo as barras atuais de "Como foi calculado"; os passos da conta continuam abaixo.

### H9 — Dossiê com antes e depois (P2)
1. **Dado** um Dossiê gerado, **Então** ele inclui o Sankey do lote (estático, imprimível) e, para
   cada tipo de divergência, um exemplo de nota em "Como está" e "Como deveria ser", com as regras.

### H10 — Leitura completa dos valores (P1, pré-requisito)
1. **Dado** um XML de NF-e (modelo 55, leiaute 4.00), **Então** o Fiscow extrai, por item: valor do
   produto, desconto, frete, seguro, outras despesas; ICMS (base, alíquota, redução de base, valor,
   desoneração, FCP); ICMS-ST e FCP-ST; IPI (base, alíquota, valor); PIS e COFINS (CST, base,
   alíquota, valor); DIFAL (partilha entre UFs); II; e, da nota, o CRT do emitente e os totais.
2. Campos ausentes ficam vazios (nunca zero), como definido na Spec 0015.
3. O SPED (registro C170 e documento pai) alimenta a mesma visão com os campos equivalentes.
4. O grupo de IBS/CBS (vigente em fase de teste desde 2026) é lido e exibido quando presente, sem
   conferência até haver regras.

## Requisitos funcionais
- **RF-001**: O sistema DEVE mostrar a visão Dinheiro após o upload sem exigir montagem de fluxo nem
  o comando "Executar".
- **RF-002**: O sistema DEVE perguntar apenas o que não pode ser deduzido das notas (regime de
  PIS/COFINS no regime normal; qual é a empresa analisada quando houver ambiguidade), no máximo duas
  perguntas, uma única vez por empresa.
- **RF-003**: O sistema NÃO DEVE aplicar uma suposição sem confirmação; sugestões aparecem marcadas,
  com o motivo.
- **RF-004**: O Sankey DEVE fechar: a soma das faixas de cada coluna é igual ao total do escopo; o que
  não for explicado aparece como faixa "não explicado".
- **RF-005**: Toda faixa de tributo DEVE identificar a regra aplicada (ou "sem regra") e levar à regra
  na versão usada no cálculo.
- **RF-006**: O sistema DEVE oferecer "Como está", "Como deveria ser" e "Comparar" a partir da mesma
  execução, sem recalcular com regras diferentes das registradas no manifesto.
- **RF-007**: Clicar numa faixa DEVE filtrar a tabela para os itens daquela faixa.
- **RF-008**: A aba Guias SPED DEVE ser dividida em Guias SPED e Regras tributárias, com endereço
  próprio para cada regra.
- **RF-009**: Toda faixa DEVE ter equivalente em tabela (valores exatos), acessível sem o gráfico.

## Regras de negócio (didáticas, com fonte a confirmar no plano)
- **Valor da nota:** `vNF = vProd − vDesc − vICMSDeson + vST + vFCPST + vFrete + vSeg + vOutro + vII +
  vIPI + vIPIDevol + vServ`, conforme a regra de validação **W16-10** do Manual de Orientação do
  Contribuinte da NF-e (rejeição 610). Exceções e citação exata: ver o [plano](plan.md).
- **Por dentro e por fora:** ICMS, PIS e COFINS estão contidos no valor da mercadoria; IPI, ICMS-ST,
  FCP-ST e II são somados a ele.
- **Cenário corrigido mantém o preço:** corrigir imposto "por dentro" altera a fatia "sem tributos"
  (o que sobra para a empresa), não o valor da mercadoria; corrigir imposto "por fora" altera o valor
  total da nota.
- **Simples Nacional:** PIS/COFINS e, em regra, ICMS próprio são recolhidos no DAS; a nota usa CSOSN.
  O gráfico explica isso em vez de mostrar "sem imposto".
- **Base de PIS/COFINS:** pode excluir o ICMS (STF, Tema 69; Lei 14.592/2023). A conferência usa a
  base declarada e a regra vigente; a exclusão é explicada no painel da regra.

## Requisitos não funcionais
- **RNF-001 (Desempenho):** "Como está" para uma nota em até 1 s; para um lote de 1.000 notas, em até
  5 s, numa máquina de referência (i5-10400F, 16 GB). Medição definida no [plano](plan.md) (T-020).
- **RNF-002 (Determinismo):** o mesmo lote, as mesmas respostas e as mesmas regras produzem o mesmo
  gráfico (mesmas faixas, valores e ordem).
- **RNF-003 (Acessibilidade):** cor nunca é o único sinal (ícone e textura para a mais/a menos);
  faixas navegáveis pelo teclado; leitura por tabela equivalente; temas claro e escuro.
- **RNF-004 (Legibilidade):** no máximo 4 colunas e cerca de 12 faixas por coluna antes de agrupar
  em "Outros".
- **RNF-005 (Segurança):** nada sai da máquina; nenhum conteúdo de nota em logs.

## Privacidade (LGPD)
- **Dados pessoais envolvidos:** CPF e nome de destinatário pessoa física, quando o agrupamento é
  por cliente.
- **Finalidade e minimização:** só para agrupar e identificar; os campos novos extraídos (H10) são
  valores fiscais, não dados pessoais.
- **Mascaramento e retenção:** CPF mascarado nos rótulos, dicas e Dossiê (regra atual); respostas das
  perguntas guardadas no perfil local da empresa; análises seguem a retenção de 30 dias.

## Entidades-chave
- **Fatia de valor:** parte do valor de um item (mercadoria, tributo por dentro, tributo por fora,
  frete, desconto...), com valor declarado e, quando houver regra, valor esperado.
- **Escopo e agrupamento:** o recorte do gráfico e o critério da primeira divisão.
- **Referência de regra:** pacote, regra e versão (com o hash registrado no manifesto da execução).
- **Respostas da empresa:** regime de PIS/COFINS e CNPJ da empresa analisada, por CNPJ.

## Casos de borda
- Nota cancelada ou denegada: fora do gráfico, contada no check-up (como hoje).
- Devolução e remessa: aparecem no agrupamento por operação, com rótulo próprio; não somam como venda.
- Desconto maior que o valor do item, valores negativos ou nota que não fecha: faixa "não explicado" e
  achado no check-up.
- Nota com ICMS desonerado: a desoneração aparece como dedução explicada.
- Lote misto de emitentes (compras e vendas): pergunta H2.4.
- Lote com mais de uma empresa analisada: um gráfico por empresa, com seletor.
- Item sem nenhum grupo de imposto: faixa "sem tributos informados".
- Notas com IBS/CBS (teste de 2026): faixa informativa, sem conferência.

## Critérios de sucesso mensuráveis
- **CS-001:** um usuário leigo, sem instrução, chega ao gráfico do seu lote em até 2 minutos na
  primeira vez e em até 15 segundos nas seguintes. Medição: teste guiado com 5 pessoas (ver o
  [plano](plan.md)).
- **CS-002:** 100% das faixas de tributo com regra levam à regra na versão do cálculo (teste
  automatizado).
- **CS-003:** em 100% das notas válidas do conjunto de teste, a soma das faixas fecha com o valor da
  nota (ou a diferença aparece como "não explicado").

## Entregas sugeridas (para o plano)
1. **Fundação:** leitura completa dos valores (H10), separação das abas com endereço por regra (H7).
2. **Raio-X:** subiu-viu com perguntas (H1, H2), visão Dinheiro com escopo, agrupamento e trilha
   (H3, H4), link para a regra (H5).
3. **Correção:** como está / como deveria ser / comparar (H6), Sankey do item (H8), Dossiê (H9).
4. **Depois desta spec:** simulações de oportunidades (créditos e regimes, desenho tracejado) e
   conciliação entre fontes.

## Dependências
- Manifesto de execução com versão e hash dos pacotes (Spec 0016): base do link "regra na versão do
  cálculo".
- Regras de PIS/COFINS aplicáveis a notas (hoje só ao SPED), com fonte e vigência (Spec 0015).
- Perfil da empresa por CNPJ (hoje há um perfil único): guarda as respostas das perguntas.

## Constitution Check (preliminar)
- Art. I (determinismo): ✅ o gráfico é uma projeção da execução registrada no manifesto.
- Art. II (privacidade): ✅ tudo local; CPF mascarado.
- Art. V (regra com fonte e vigência): ✅ o link mostra dispositivo, vigência e fonte.
- Art. VII (didática): ✅ é o objetivo desta mudança; termos novos no glossário.

## Glossário novo
| Termo | Explicação simples | Fonte oficial |
|---|---|---|
| Imposto por dentro | Imposto que já está incluído no preço da mercadoria (ICMS, PIS, COFINS). | LC 87/1996, art. 13, §1º, I (ICMS) |
| Imposto por fora | Imposto somado ao preço (IPI, ICMS-ST). | Manual de Orientação do Contribuinte da NF-e |
| CRT | Código do regime tributário do emitente na nota: Simples Nacional, MEI ou regime normal. | Manual de Orientação do Contribuinte da NF-e |
| Diagrama de Sankey | Gráfico em que a largura de cada faixa é proporcional ao valor que passa por ela. | — |
| Nota fiscal complementar | Nota emitida para acrescentar imposto ou valor que faltou na nota original. | Convênio SINIEF s/nº de 1970, art. 7º |
| Carta de Correção (CC-e) | Corrige dados da nota que não mudam o cálculo do imposto. | Convênio SINIEF s/nº de 1970, art. 7º, §1º-A |
