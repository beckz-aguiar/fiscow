# Spec 0018: 0.3.1 — zoom no Raio-X, cobertura de regras, Cadastros SPED, PDF e tela inicial

- **Status:** Implementada (v0.3.1) · **Data:** 2026-12-01
- **Origem:** pedido do usuário após a 0.3.0 (cinco itens, abaixo). Proposta, plano e tarefas
  estão neste arquivo, porque cada item é pequeno ou tem uma decisão só.
- **Prioridade:** P1.

## Pedido

1. "Em Dinheiro deveria ter uma ferramenta de zoom, pois o gráfico fica bem grande."
2. "Verificar se em Regras tributárias estão todas as regras e impostos; se não, deveria ter."
   Depois, o usuário reforçou: "incluir coisas como IPI e ISS".
3. "Consolidar diferentes arquivos SPED: transformar informações cadastrais dispersas em diversos
   arquivos SPED em uma única base consolidada, para a área de Tax consultar estabelecimentos,
   participantes, produtos e suas classificações fiscais ao longo de diferentes competências."
4. "O PDF sai desestruturado do Dossiê; sem as cores do tema, apenas fundo branco."
5. "O carregamento do Fiscow fica no canto superior esquerdo ao abrir; quero centralizado."

## Decisões

### H1. Zoom na visão Dinheiro
- O gráfico abre em **Ajustar à tela**: inteiro, sem rolar, com altura limitada a 62% da janela
  (antes ocupava toda a largura e ficava muito alto).
- Barra de zoom (− / porcentagem / + / Ajustar à tela) em níveis fixos de 50% a 300%; **Ctrl + roda
  do mouse** também dá zoom; ampliado, a área rola e **pode ser arrastada** (o clique sem arrasto
  continua selecionando o nó). O centro da área visível é mantido ao mudar o zoom.
- O Sankey do item ("Entender esta linha") fica sem barra, só ajustado.

### H2. Cobertura das regras tributárias
**Auditoria (antes):** ICMS só SP interna e interestadual 7%/12%; PIS/COFINS por regime; ICMS do C170
por consistência. Faltavam: 4% dos importados, alíquotas internas dos outros 26 estados, IPI,
ICMS-ST, FCP, ISS, DIFAL, II.

**Decisão de escopo.** "Todas as regras" não é viável nem honesto de forma literal: a alíquota do IPI
está na TIPI (milhares de NCMs), a do ISS em mais de 5.500 leis municipais, a do II na TEC, e
ICMS-ST depende de MVA e protocolos por produto. Então:

- **Alíquota da lei** onde há uma regra geral estável: ICMS interestadual (agora com **4% dos
  importados**, Res. SF 13/2012, origem 1, 2, 3 e 8; origem 6 e 7 seguem 7%/12%); **ICMS interno pela
  alíquota geral dos 27 estados** (`icms_interno_uf`, com vigência por estado, inclusive a mudança de
  Alagoas em 01/04/2026); **ISS** pelos limites nacionais da LC 116/2003 (mínimo de 2%, exceto itens
  7.02, 7.05 e 16.01; máximo de 5%).
- **Cálculo da nota** (conferência de consistência: base × alíquota informada) onde a alíquota certa
  depende do produto: **IPI**, **FCP** e **ICMS-ST** (base ST × alíquota − ICMS próprio, LC 87/1996,
  art. 8º, § 5º; o motor ganhou `deduzir_campo` para isso) e ISS dentro dos limites.
- **Ainda não confere**, à vista: DIFAL, II, IBS/CBS (informativos no Raio-X).
- Nova seção **"O que o Fiscow confere"** em Regras tributárias (abre primeiro): matriz tributo ×
  fonte (nota/SPED) com o nível (ícone + rótulo, nunca só cor), os pacotes (link para a regra) e
  **o que ainda não confere** em cada linha.
- **Fonte das alíquotas estaduais:** levantamento secundário com a base legal de cada estado
  (tabela por UF, nov/2026), conferido com uma segunda tabela; as duas concordam em 26 UFs. Em
  Pernambuco uma traz 20% e a outra 20,5%: ficou 20,5% (com base legal citada) e a regra avisa para
  confirmar. Toda regra traz `fonte` dizendo que é secundária e deve ser confirmada antes de
  autuação ou restituição (Constituição, Art. V §1).
- O **Raio-X** passa a usar `icms_interno_uf` no lugar do exemplo de SP e ganha as conferências de
  IPI, ICMS-ST e FCP (as faixas desses tributos deixam de ficar "sem regra").
- Leitura da NF-e ganhou `orig`, base e percentual do FCP e do FCP-ST e o grupo **ISSQN** do item
  (`v_bc_issqn`, `p_issqn`, `v_issqn`, `c_list_serv`, `c_mun_fg`).

### H3. Cadastros SPED consolidados
- Nova aba **Cadastros SPED**. Lê **só o bloco 0** (para no 0990) de EFD ICMS/IPI e EFD-Contribuições:
  0000 e 0140 (estabelecimentos), 0150 (participantes), 0190 (unidades), 0200 e 0205 (produtos).
- **Base local única** (`USER_DATA_ROOT/cadastros/cadastros.duckdb`) que cresce a cada arquivo:
  cada arquivo entra uma vez (SHA-256); **retificadora vale sobre a original** (mesmo
  estabelecimento, competência e escrituração; entre iguais, o de maior SHA-256, para não depender
  da ordem de chegada). Arquivo enviado pela interface é apagado depois de lido (minimização).
- Leiaute (decidido com foco em UX):
  1. **Entrada guiada:** arrastar, escolher arquivos ou pasta (com subpastas; no desktop, sem cópia)
     ou **Experimentar com o exemplo** (SPEDs fictícios gerados por
     `scripts/gerar_exemplo_cadastros.py`).
  2. **Competências por estabelecimento:** matriz mês × estabelecimento com as escriturações de cada
     mês e **as que faltam** marcadas.
  3. **Faixa de alerta:** mudanças que pesam no imposto e divergências entre escriturações.
  4. Abas **Produtos, Participantes, Estabelecimentos, Mudanças** com busca, filtro por
     estabelecimento, tipo do item, "só os que mudaram" e **Exportar CSV** (para o Excel).
  5. **Histórico** (painel lateral): o cadastro competência a competência, com a célula que mudou
     destacada e as alterações declaradas no 0205.
- **Mudança** = campo diferente da competência anterior na mesma escrituração; **mudança fiscal** se
  o campo pesa no imposto (NCM, tipo do item, EX TIPI, CEST, alíquota, serviço LC 116, documento,
  IE, UF, SUFRAMA, perfil). **Divergência** = o mesmo cadastro diferente na EFD ICMS/IPI e na
  EFD-Contribuições da mesma competência (só campos que as duas têm).
- **LGPD:** CPF de participante mascarado na tela, nas mudanças e no CSV, salvo "Mostrar CPF".

### H4. PDF do Dossiê
- O PDF é gerado com uma **paleta de impressão** (fundo branco, tinta neutra), independente do tema
  ativo (claro ou escuro); as cores de situação continuam (carregam significado). A exportação HTML
  continua com o tema.
- Folha de impressão (`@media print`, vale também para "Imprimir" do navegador): **A4**, margens,
  seções que continuam na página seguinte (sem páginas meio vazias), cartões, linhas e gráficos
  inteiros, cabeçalho de tabela repetido, nada cortado na lateral (exemplos do Raio-X em uma
  coluna), título do Sankey junto do gráfico e rótulos do Sankey ampliados no papel.

### H5. Tela inicial centralizada
- O `CenterScreen` do WinForms erra a posição de janelas sem moldura com escala de tela; a tela de
  inicialização e a janela principal passam a receber `x`/`y` calculados do monitor principal.

## Cenários (Dado / Quando / Então) e testes

| # | Cenário | Teste |
|---|---|---|
| 1 | Dado o gráfico, quando amplio, reduzo, uso Ctrl + roda e volto a ajustar, então a porcentagem e o tamanho mudam; o Sankey do item não tem barra | `frontend/src/features/dinheiro/dinheiro.test.tsx` |
| 2 | Dado cada UF, então há uma alíquota interna vigente com dispositivo, vigência e fonte; AL muda em 01/04/2026 | `backend/tests/test_regras_cobertura.py` |
| 3 | Dado um importado (origem 1) para outro estado, então 4%; origem 6, então 7%/12% | idem |
| 4 | Dado IPI/FCP, então base × alíquota informada; ICMS-ST desconta o ICMS próprio e, sem ele, fica com dados insuficientes | idem |
| 5 | Dado ISS abaixo de 2% (fora das exceções) ou acima de 5%, então diferença; dentro, cálculo | idem |
| 6 | Dado o XML, então origem, FCP e ISSQN são lidos; ausente fica vazio | idem |
| 7 | Dada a aba Regras tributárias, então abre na matriz, com nível em texto, e o pacote abre a regra | `RegrasTributariasPage.test.tsx` |
| 8 | Dados SPEDs de vários meses, então a base mostra competências, a que falta, as mudanças (NCM, tipo) e a divergência entre escriturações | `backend/tests/test_cadastros_sped.py` |
| 9 | Dada uma retificadora, então ela vale sobre a original; repetido não entra; a ordem não muda o resultado | idem |
| 10 | Dado um participante pessoa física, então o CPF sai mascarado na lista e no CSV | idem |
| 11 | Dadas leituras e gravações em paralelo, então nenhuma falha | idem |
| 12 | Dado o envio pela interface, então a cópia é apagada depois de lida | idem |
| 13 | Dada a tela, então entrada, matriz com "falta", histórico com o campo que mudou e aba Mudanças | `frontend/src/features/cadastros/cadastros.test.tsx` |
| 14 | Dado o tema escuro, então o PDF sai em A4, fundo branco, sem as cores do tema | `backend/tests/test_dossier_visual.py` |
| 15 | Dada uma tela de 1920×1080 (ou um segundo monitor), então a janela abre no centro | `backend/tests/test_desktop.py` |

## Fora do escopo (backlog)
- Alíquotas por produto (TIPI, TEC, MVA/ST, benefícios estaduais), ISS por município, DIFAL.
- Cadastros: registros 0220 (conversão de unidades), 0300/0305 (bens do ativo), 0400/0450
  (natureza e informações complementares); exportação em Parquet para o Data Lake.
