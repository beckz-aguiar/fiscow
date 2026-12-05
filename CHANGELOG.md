# Changelog

Todas as mudanças relevantes do Fiscow são registradas aqui.
O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/), e o projeto usa
[Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Não lançado]

## [0.4.0] - 2026-12-05

Veja as [notas da release](docs/releases/v0.4.0.md).

### Alterado
- **Uma experiência só: saem os modos Essencial e Especialista** (Spec 0025). Eles só trocavam
  nomes; agora a tela junta o didático e o técnico: nomes simples com o **código oficial** embaixo de
  cada coluna, **Detalhe técnico** no painel de cada ferramenta, situação com o código na dica do
  mouse e, no Explorador SPED, a explicação de cada campo junto com o código e a **linha original do
  arquivo**. A Consulta avançada (SQL) fica disponível para todos. Some a pergunta do primeiro uso,
  o seletor da barra superior (sobra espaço em telas menores) e o passo do modo no guia passo a passo.
- **Guia do Usuário**: seção 4 reescrita ("Nomes simples e códigos oficiais") e capturas refeitas
  com o Input, a origem CSV e a janela "Trazer vários de uma vez".

## [0.3.9] - 2026-12-05

Veja as [notas da release](docs/releases/v0.3.9.md).

### Adicionado
- **Arquivos Parquet como entrada de dados**: o Input com a origem **Parquet** lê um `.parquet` ou
  uma pasta de Parquets (subpastas e partições `chave=valor` incluídas; colunas diferentes entre
  arquivos são combinadas pelo nome). **Conferir** mostra arquivos, linhas e colunas; o manifesto
  guarda o SHA-256 de cada arquivo e a rota de tratamento mostra a origem. Rotas
  `POST /api/parquet/inspect` e `POST /api/parquet/listar` (Spec 0024).
- **Input: uma entrada só na barra Ferramentas**. Em Entrada de dados fica só o **Input**; no painel,
  **De onde vêm os dados?** escolhe XML (NF-e), SPED (.txt), Parquet, CSV ou banco de dados. Trocar a
  origem mantém a caixa no lugar e as ligações (Spec 0024, R4).
- **Entrada CSV**: um `.csv` ou uma pasta de CSVs, com separador (`;`, `,`, tabulação, `|`) e
  codificação (UTF-8 ou Windows-1252) detectados por regra fixa ou escolhidos. Todas as colunas entram
  como texto, para não perder zeros à esquerda. Manifesto com SHA-256 por arquivo, origem na rota de
  tratamento e rota `POST /api/csv/inspect`. Verbete **CSV** no glossário.
- **Trazer vários de uma vez**: escolha uma pasta (ou vários arquivos) e o Fiscow lista cada Parquet
  e cada subpasta com Parquets; marque os que quer e ele cria uma caixinha por entrada, já com o nome
  do bloco (C100, C170...), num único passo de Desfazer.
- Verbete **Parquet** no glossário.

### Alterado
- **Telas menores**: a barra superior se reorganiza por faixas de largura e não sobrepõe mais nada.
  Abaixo de 1440 px os controles do Estúdio (nome do fluxo, Processo / Dinheiro, Desfazer / Refazer,
  aviso) vão para uma segunda faixa; abaixo de 1100 px as abas ganham rótulos curtos e Dados locais e
  Dossiê ficam só com ícone; abaixo de 860 px o logotipo perde o nome e Executar fica só com ícone.
  Os nomes continuam acessíveis (leitor de tela e dica do mouse).
- **Vaquinha proporcional à janela** (48 a 96 px) e painel de ajuda que nunca passa do tamanho da
  tela; o minimapa encolhe ou some em janelas estreitas e a tabela de dados não engole o canvas.
- **Guia do Usuário (PDF e HTML) com visual novo na paleta Grafite e lima**: capa em grafite com a
  vaquinha e o nome em lima, sumário em duas colunas, cada seção numa página nova com o número em
  destaque, tabelas com cabeçalho grafite, quadros de aviso em lima e rodapé com número da página.
- **Capturas de tela do guia refeitas no tema Grafite e lima** (claro; a do modo escuro no Grafite e
  lima escuro), com a tela atual. A tela anotada ganhou o marcador 14 (**Processo / Dinheiro**).
  O script `packaging/capture_guide_screenshots.py` agora gera todas as capturas, inclusive Dinheiro,
  Conciliação, Regras tributárias e Cadastros SPED.

## [0.3.8] - 2026-12-04

Veja as [notas da release](docs/releases/v0.3.8.md).

### Adicionado
- **Guia passo a passo**: na primeira vez que o Fiscow abre (depois da escolha do modo), um
  passeio de dez passos que destaca cada parte da tela. Fecha a qualquer momento (botão ou Esc) e
  reabre em Menu → Guia passo a passo (Spec 0023).
- **Por que é imposto a mais ou a menos** na visão Dinheiro: ao clicar num nó, a conta de cada regra
  em frases (valor na nota × pela regra, a alíquota usada × a da regra sobre a base, ou "a conta da
  nota não fecha"), com a base legal. Rota `GET /api/runs/{id}/dinheiro/porque`; as fatias do
  Raio-X guardam base e alíquotas (cache antigo é recalculado).
- **Registros consolidados nos Cadastros SPED**: depois de trazer os arquivos, a aba Registros
  consolidados lista os registros que eles têm (linhas, arquivos e escriturações), agrupados por
  bloco. Os escolhidos (ex.: C170, C190, D190, G110) viram **uma tabela única**, no formato da
  consulta de referência: coluna `Base`, colunas comuns (CNPJ, Ano, Mes, Periodo, Entrada_Saida,
  CFOP, CST_ICMS, alíquotas, VL_*, participante, item, conta) e campos com o prefixo do registro
  (`C170F_VL_ITEM`, `C100F_DT_DOC`, `0150F_NOME`, `0200F_COD_NCM`, `0500F_NOME_CTA`).
  Valores somados por documento + CFOP + CST + alíquota (C170, C190, C590, D190, D590 com as chaves
  da consulta; G110 por estabelecimento e mês); cabeçalho do documento só na 1ª linha de cada
  documento; documento nas duas escriturações fica só com a EFD ICMS/IPI; `Linhas_Origem` conta as
  linhas somadas. Busca, filtro por Base, CSV (vírgula decimal) e Data Lake
  (`cadastros_registros_consolidados`). A tabela é refeita quando arquivos entram ou saem. Rotas
  `POST /api/cadastros/consolidar`, `GET /api/cadastros/consolidado` e `.../csv`. Verbete
  "Tabela consolidada".

### Corrigido
- O cartão do guia passo a passo sem destaque (como o de boas-vindas) fica centralizado também ao
  maximizar ou redimensionar a janela; os demais cartões se reposicionam com a janela.

### Alterado
- Os Cadastros SPED guardam, na base local, as linhas de cada arquivo (com o registro pai e o
  estabelecimento), para consolidar registros depois sem precisar do arquivo original. Um arquivo
  que entrou numa versão anterior tem as linhas lidas quando for trazido de novo.
- Os SPEDs de exemplo dos Cadastros têm notas fictícias (C100/C170/C190).

## [0.3.7] - 2026-12-01

Veja as [notas da release](docs/releases/v0.3.7.md).

### Adicionado
- **Trocar o arquivo de uma caixinha de entrada** sem apagá-la: no painel do SPED, o quadro "Arquivo
  atual" aceita arrastar outro `.txt` e o botão vira "Trocar arquivo"; no de XML, "Trocar XMLs";
  arquivos soltos sobre a caixinha no canvas também trocam. Ligações, registro e nome continuam; o
  painel avisa o que foi trocado. Arquivo do tipo errado é recusado com explicação.
- **Confirmação ao fechar** o aplicativo com fluxos não salvos ("Fechar o Fiscow sem salvar?", com
  Voltar, Salvar fluxo e Fechar sem salvar). A regra fica em `app/desktop_fechamento.py`; se a
  interface não responder, vale a caixa nativa do Windows. No navegador, o aviso padrão de saída.

### Alterado
- Tela de abertura no tema Grafite e lima (fundo grafite, ícone da vaquinha, nome com o "o" em
  lima, barra em lima); janela principal com fundo grafite.

### Corrigido
- Na tela "Por onde começar?", arrastar uma ferramenta da barra não fazia nada; agora ela entra no
  canvas.
- O processo do Fiscow podia ficar até 30 s vivo depois de fechar a janela logo após abrir (os
  temporizadores da abertura não eram de segundo plano).

## [0.3.6] - 2026-12-01

Veja as [notas da release](docs/releases/v0.3.6.md).

### Adicionado
- **Explorar livremente**, na tela "Por onde começar?" do canvas vazio: uma opção sem roteiro, ao
  lado das trilhas prontas, que começa pela base que a pessoa tem (Notas fiscais (XML), Arquivo SPED
  ou Banco de dados). A entrada entra no canvas já selecionada, com o painel aberto para escolher os
  arquivos, e a caixinha sugere tratamentos exploratórios para encadear depois.

## [0.3.5] - 2026-12-01

Veja as [notas da release](docs/releases/v0.3.5.md) e a
[Spec 0022](specs/changes/0022-tema-grafite-lima/spec.md).

### Adicionado
- **Tema Grafite e lima** (rebranding, etapa 1): grafite neutro com a marca em lima, no escuro
  (padrão de uma instalação nova) e no claro; o verde fica reservado para "conforme". A paleta
  Clássica continua disponível em **Menu → Aparência**; quem já tinha um tema salvo continua com ele.
- Tokens opcionais `primaryText` (cor da marca em textos, para contraste) e `onPrimary` (texto
  sobre botões na cor da marca) nos temas.

### Corrigido
- **Caixas suspensas fecham ao clicar fora**, inclusive no canvas, e com Esc: Menu, selo "Dados
  locais", filtro de coluna da tabela de dados e seções do Dossiê. O canvas interceptava o clique
  e o Menu não fechava; o fechamento passou a ser detectado na fase de captura
  (`useFecharAoClicarFora`).

## [0.3.4] - 2026-12-01

Veja as [notas da release](docs/releases/v0.3.4.md) e a
[Spec 0021](specs/changes/0021-cadastros-no-data-lake/spec.md).

### Adicionado
- **Cadastros SPED → Data Lake:** o botão "Enviar para o Data Lake" grava a base consolidada em seis
  tabelas Parquet (`cadastros_produtos`, `cadastros_participantes`, `cadastros_estabelecimentos`,
  `cadastros_produtos_por_competencia`, `cadastros_participantes_por_competencia` e
  `cadastros_mudancas`), cada uma com a rota de tratamento (arquivos SPED de origem com SHA-256), e
  cinco consultas SQL prontas (NCM alterado, mudanças fiscais por mês, divergências entre
  escriturações, produtos sem NCM válido, produtos por tipo do item). `POST /api/cadastros/lake`.

### Alterado
- O Data Lake passa a mascarar também a coluna `cpf` (antes só `cpf_emit`, `cpf_dest`,
  `cpf_participante` e `CPF`).


## [0.3.3] - 2026-12-01

Veja as [notas da release](docs/releases/v0.3.3.md) e a
[Spec 0020](specs/changes/0020-caixinha-sped/spec.md).

### Corrigido
- **Caixinha "Trazer arquivo SPED":** o cartão mostrava "EFD ICMS/IPI" fixo e a lista de registros
  era sempre a da EFD ICMS/IPI. Agora, ao enviar o arquivo, a caixinha reconhece a escrituração
  (EFD ICMS/IPI ou EFD-Contribuições), a competência e o estabelecimento, mostra isso no cartão,
  ajusta a descrição e oferece os registros do leiaute daquela escrituração ("Mais usados" e
  "Todos os registros"). O nome só muda sozinho enquanto for o automático.
- **Nome da etapa:** o nome de qualquer caixinha, no topo do painel, virou um campo visível (com
  borda e lápis); antes era editável, mas não parecia.

### Adicionado
- `GET /api/sped/layouts/{escrituração}/registros`: os registros que a leitura do SPED conhece.


## [0.3.2] - 2026-12-01

Veja as [notas da release](docs/releases/v0.3.2.md) e a [Spec 0019](specs/changes/0019-raiox-sped-e-conciliacao/spec.md).

### Adicionado
- **Raio-X aceita o TXT do SPED:** a área "arraste as notas" recebe XML e TXT (EFD ICMS/IPI e
  EFD-Contribuições, reconhecidas sozinhas); outros TXT aparecem como ignorados, com o motivo. A
  tela mostra o que chegou (notas, escriturações, mês e estabelecimento).
- **Só SPED:** a empresa vem do 0000 e o regime de PIS/COFINS do 0110 (como sugestão); o gráfico sai
  dos itens do C170, com uma etapa por arquivo e "Unir tabelas" quando há vários meses ou
  estabelecimentos.
- **Conciliação XML × SPED:** com notas e SPED da empresa no mesmo lote, cada nota é procurada pela
  chave no C100 (e item a item no C170): confere, valores diferentes, situação diferente (cancelada
  num lado só), só no XML (não escriturada) e só no SPED; notas fora do período não viram erro.
  Comparação campo a campo, orientação por situação e exportação CSV, na visão Dinheiro
  ("Caminho do dinheiro | Conciliação XML × SPED"). Guardada na própria análise, com o SHA-256 de
  cada SPED.
- Exemplo com notas e SPED fictícios (`scripts/gerar_exemplo_conciliacao.py`); verbetes
  "Conciliação XML × SPED" e "Escrituração".

### Corrigido
- As conferências sobre o SPED passam a ser ligadas aos itens por arquivo e linha (com vários
  arquivos, a mesma linha se repetia).

## [0.3.1] - 2026-12-01

Veja as [notas da release](docs/releases/v0.3.1.md) e a
[Spec 0018](specs/changes/0018-ajustes-031/spec.md).

### Adicionado
- **Cadastros SPED:** nova aba que junta o bloco 0 de vários arquivos SPED (EFD ICMS/IPI e
  EFD-Contribuições) numa base local única: estabelecimentos (0000/0140), participantes (0150),
  unidades (0190) e produtos (0200/0205) ao longo das competências. Mostra as competências que
  faltam por estabelecimento, a versão mais recente de cada cadastro, o histórico com o campo que
  mudou, as **mudanças fiscais** (NCM, tipo do item, CEST...) e as **divergências** entre EFD
  ICMS/IPI e EFD-Contribuições; busca, filtros e exportação CSV. Retificadora vale sobre a original;
  arquivo repetido não entra; CPF mascarado. Exemplo fictício em
  `backend/tests/fixtures/sped/cadastros` (`scripts/gerar_exemplo_cadastros.py`).
- **Regras tributárias → O que o Fiscow confere:** matriz tributo × fonte com o nível de cada
  conferência (alíquota da lei, cálculo da nota, ainda não confere) e o que falta.
- **Pacotes novos:** `icms_interno_uf` (alíquota geral de ICMS dos 27 estados, com vigência e base
  legal por estado), `ipi_consistencia_nfe`, `fcp_consistencia_nfe`, `icms_st_consistencia_nfe`
  (base ST × alíquota − ICMS próprio) e `iss_nfe` (limites de 2% e 5% da LC 116/2003 e cálculo).
  `icms_interestadual` 1.1.0 ganhou os **4% dos importados** (Res. SF 13/2012).
- Motor de conferência: `deduzir_campo` (valor a descontar do esperado).
- Leitura da NF-e: origem da mercadoria, base e percentual do FCP/FCP-ST e o grupo ISSQN do item.
- **Zoom na visão Dinheiro:** abre ajustado à tela; −/+, Ctrl + roda do mouse e arrastar para navegar.
- Verbetes: ISS, alíquota geral (modal), conferência de consistência, origem da mercadoria,
  competência, participante, estabelecimento, tipo do item, retificadora e divergência entre
  escriturações.

### Alterado
- O Raio-X confere o ICMS interno de todos os estados (antes só SP) e o cálculo de IPI, ICMS-ST e FCP.
- **PDF do Dossiê:** A4, fundo branco e cores neutras em qualquer tema; seções sem páginas meio
  vazias, cartões, linhas e gráficos inteiros, cabeçalho de tabela repetido, nada cortado na
  lateral e rótulos do Sankey legíveis no papel.

### Corrigido
- A tela de inicialização (e a janela principal) abria no canto superior esquerdo em telas com
  escala; agora abre centralizada.

## [0.3.0] - 2026-12-01

Veja as [notas da release](docs/releases/v0.3.0.md) e a
[Spec 0017](specs/changes/0017-raio-x-do-imposto/spec.md).

### Raio-X do imposto, Entrega 3: correção e acabamento
- **Comparar:** em cada tributo conferido, a faixa mostra a parte comum, o que falta (tracejado) e
  o que sobra (destacado); a situação mostra "na nota → pela regra" e o total das notas não muda.
- **Orientação por tipo de diferença**, com fontes (Convênio SINIEF, CTN, IN RFB 2.055/2021), igual
  na tela e no Dossiê; ao escolher uma faixa, a tela rola até os detalhes.
- **Visão Dinheiro a partir do SPED** (registro C170), com o link **O que é este campo no Guia
  SPED**, que abre o campo exato por cima da análise.
- **Sankey do item** em "Entender esta linha" (volta às barras quando o fluxo não lê notas).
- **Foco a partir do Processo:** com uma etapa "Conferir impostos" selecionada, a visão Dinheiro
  abre com o tributo dela selecionado.
- **Dossiê:** nova seção "Caminho do dinheiro (Raio-X)", com o Sankey em SVG e um exemplo de antes
  e depois para cada tipo de diferença.
- **Desempenho:** cada XML é lido uma vez só (o hash do manifesto sai da mesma leitura): 1.000
  notas até o primeiro gráfico em 4,5 s (antes 8,9 s). `scripts/benchmark_raiox.py` mede isso.
- Capacidade documentada em `specs/capabilities/raio-x-do-imposto.md`; protocolo do teste com
  usuários em `specs/changes/0017-raio-x-do-imposto/teste-usuarios.md`.

### Raio-X do imposto, Entrega 2: a visão Dinheiro
- **Duas visões da mesma análise no Estúdio:** **Processo** (o canvas) e **Dinheiro** (o Raio-X). No
  modo Essencial, o Estúdio abre em Dinheiro.
- **Subiu, viu:** arraste as notas (ou use as de exemplo); na primeira vez para uma empresa, no máximo
  duas perguntas didáticas (qual é a sua empresa e o regime de PIS/COFINS), com sugestão marcada e o
  motivo, mas aplicada só depois da sua escolha; respostas guardadas por CNPJ. O Fiscow monta e
  executa o fluxo sozinho, numa guia nova, e ele fica visível na visão Processo.
- **Diagrama de Sankey** do caminho do dinheiro: grupo → composição do valor → tributo → situação
  (conforme, a mais, a menos, sem dados, sem regra, fora da vigência, aguardando o regime,
  recolhido no DAS). Trilha de navegação, "Ver por" (operação, produto, NCM, nota, cliente, UF,
  item), "Como está" e "Como deveria ser" (com o preço fixo), resumo em números, tabela equivalente,
  itens de cada faixa e foco pelo teclado.
- **A regra na versão do cálculo:** cada execução guarda uma cópia dos pacotes usados; a regra abre
  por cima da análise e avisa se mudou depois. O desenho do gráfico é calculado no backend, de forma
  determinística (o mesmo lote gera o mesmo desenho).
- Verbetes: Raio-X do imposto, valor sem tributos, não explicado, Simples Nacional e DAS.

Raio-X do imposto, Entrega 1 (fundação). Veja a [Spec 0017](specs/changes/0017-raio-x-do-imposto/spec.md).

### Adicionado
- **Leitura completa do valor da NF-e:** além do ICMS, o Fiscow passa a ler desconto, frete, seguro,
  outras despesas, ICMS-ST, FCP e FCP-ST, ICMS desonerado e monofásico, IPI (e IPI devolvido), PIS e
  COFINS (com CST), PIS-ST e COFINS-ST, DIFAL, Imposto de Importação, IBS e CBS (ano de teste de
  2026), o regime do emitente (CRT), o tipo e a finalidade da nota. Campo ausente continua vazio.
- **Check-up "Total da nota não fecha":** refaz o total pela regra W16-10 do Manual da NF-e (MOC 7.00,
  Anexo I, na redação da NT 2023.004 v1.11), com as exceções oficiais (desoneração não deduzida,
  importação, veículo novo), e avisa quando o total informado é diferente.
- **Conferência de PIS e COFINS nas notas fiscais** (antes só no SPED): pacotes `pis_nfe_*` e
  `cofins_nfe_*`, com a mesma base legal, vigência e fonte dos pacotes do SPED.
- Mapa dos componentes do valor (NF-e e SPED C170/C100), base do Raio-X.
- Verbetes no glossário: imposto por dentro e por fora, composição do total da nota, IPI, CRT, tipo e
  finalidade da nota, FCP, ICMS desonerado, ICMS monofásico, Imposto de Importação, nota fiscal
  complementar, Carta de Correção e diagrama de Sankey; as colunas novas ganharam nomes simples e
  oficiais.

### Alterado
- **A aba Guias SPED foi dividida em duas:** **Guias SPED** (como preencher o arquivo: registros,
  campos, validações e versões) e **Regras tributárias** (quanto o imposto deveria ser: alíquotas,
  conferências e a Reforma Tributária).
- No painel de **Conferir impostos**, a base legal de cada regra abre a regra destacada em Regras
  tributárias. Cada regra e cada campo do Guia ganharam um endereço próprio, que os links do Raio-X
  vão usar.

## [0.2.5] - 2026-11-30

Veja as [notas da release](docs/releases/v0.2.5.md) e a
[Spec 0016](specs/changes/0016-habilitadores/spec.md).

### Adicionado
- **Unir tabelas:** junta as linhas de duas ou mais tabelas pelo nome das colunas (coluna que falta
  numa delas fica vazia), com a opção de anotar a etapa de origem em `origem_etapa`.
- **Manifesto da execução:** cada execução registra o nome e o SHA-256 de cada arquivo lido, a versão,
  a origem e o hash de cada pacote de regras, o fluxo usado (com hash), as contagens por etapa e a
  versão do Fiscow. Menu → **Baixar manifesto da execução**; também em `GET /api/runs/{id}/manifest`.
- `scripts/benchmark_sintetico.py`: benchmark com base fictícia e determinística (tempo por etapa e
  pico de memória).

### Alterado
- **O fluxo salvo (`.fiscow.json`) tem versão do formato** (`schema_version: 2`). Fluxos antigos são
  atualizados ao abrir, com aviso: se uma etapa recebia várias tabelas (antes empilhadas sem aviso),
  uma **Unir tabelas** é incluída antes dela, com o mesmo resultado.
- **Ligações conferidas:** ferramentas que trabalham com uma tabela só aceitam uma ligação (o canvas
  explica e sugere Unir tabelas); entradas de dados não recebem ligações. O Dossiê continua aceitando
  várias.
- Motor reorganizado em **etapas como plugins** (`engine/nodes/`), sem o `if/elif` central, com
  suporte a entradas nomeadas nas ligações (base para o Join). Decisões em `specs/adr/`.
- Verbetes no glossário: "Unir tabelas" e "Manifesto da execução".
- **Tipos do frontend gerados do OpenAPI do backend** (`openapi-typescript`, dependência de
  desenvolvimento): `frontend/openapi.json` + `src/types/api.gen.ts`, conferidos pelo CI. Rotas que
  devolviam dados sem tipo ganharam modelos.

## [0.2.4] - 2026-11-30

Veja as [notas da release](docs/releases/v0.2.4.md), a [Spec 0015](specs/changes/0015-conferencia-honesta/spec.md) e o
[backlog](specs/backlog.md).

### Corrigido
- **Dado ausente não vira mais zero na conferência de impostos.** Item sem base de cálculo, alíquota
  ou valor recebe a situação nova **Dados insuficientes**, fica sem valor esperado e sem diferença e
  não entra nos totais. Antes, podia aparecer como "Conforme" ou "Divergente". A leitura da NF-e
  também deixa vazios `vBC`, `pICMS` e `vICMS` ausentes (ex.: itens isentos), e o Dossiê mostra "—"
  em vez de R$ 0,00.
- **A vigência das regras passa a ser aplicada** pela data do documento (NF-e: data de emissão;
  SPED: `DT_DOC` do registro pai). Item emitido fora da vigência vai para os Excluídos com o motivo
  (`FORA_DA_VIGENCIA`), ou é conferido pela próxima regra vigente do pacote.
- **Vigências revisadas:** PIS não cumulativo desde 01/12/2002, COFINS cumulativa desde 01/02/1999,
  PIS cumulativo desde 01/03/1996 (a confirmar), 12% interestadual desde 01/06/1989 e 7% desde
  01/01/1990. PIS e COFINS valem até 31/12/2026 (substituídos pela CBS em 2027, EC 132/2023).
- **CSV exportado protegido contra injeção de fórmulas:** texto que começa com `=`, `+`, `-` ou `@`
  recebe um apóstrofo e o Excel não o executa.
- **CNPJ alfanumérico** (IN RFB nº 2.229/2024) mantém as letras na formatação do perfil da empresa.

### Alterado
- Todas as regras distribuídas citam a **fonte** (Planalto, Senado, Fazenda-SP ou Portal SPED), e o
  Fiscow recusa um pacote distribuído sem fonte. O editor de alíquotas ganhou os campos **até**
  (fim da vigência) e **Fonte**. Datas de vigência precisam estar no formato AAAA-MM-DD.
- O funil, os cartões do Dossiê e "Entender esta linha" separam os itens conferidos dos que ficaram
  sem dados ou fora da vigência.
- A tabela avisa quando mostra só parte das linhas (busca, filtros e ordenação valem para as linhas
  carregadas) e ganhou o botão **Carregar mais**.
- A conferência saiu do executor para um módulo próprio (`engine/conferencia.py`).
- `SECURITY.md`: versão suportada 0.2.x e lista dos controles.
- Verbetes no glossário: "Situação fiscal" (atualizado) e "Vigência da regra" (novo).
- `PRODUCT_SPECIFICATION.md` (visão de produto) e `specs/backlog.md` (backlog, roadmap e estado
  atual) entram no repositório.

## [0.2.3] - 2026-11-30

Veja as [notas da release](docs/releases/v0.2.3.md).

### Atualização dos arquivos da 0.2.3 (30/11/2026)
Os downloads da 0.2.3 foram substituídos para incluir:
- **Guias SPED → Reforma Tributária** (Spec 0014): o IVA dual (CBS e IBS), o Imposto Seletivo, as
  novas siglas, a linha do tempo de 2026 a 2033, o que muda a partir de 2027 e o que ainda está em
  definição, com a base legal e a data de revisão de cada item. Só consulta: não entra nos cálculos.
- Verbetes no glossário: Reforma Tributária do Consumo, CBS, IBS, Imposto Seletivo, CGIBS, cClassTrib
  e split payment.
- Logo e ícone novos com o rosto da vaquinha preenchido: ela não fica mais "vazada" no modo escuro
  (app, favicon, executável, instalador, Dossiê e Guia).

### Adicionado
- **Ferramentas genéricas** (Spec 0009): **Fórmula** (estilo planilha em pt-BR, com SE, CONCATENAR
  e outras 17 funções), **Selecionar colunas** (manter, remover, reordenar, renomear, trocar tipo),
  **Ordenar** (vários critérios), **Ranking** (geral ou por grupo; empate em competição, densa ou
  sequencial) e **Limpeza de dados** (espaços, maiúsculas, substituir, vazios, linhas vazias e
  duplicadas, com os removidos nos Excluídos).
- **Padrão de configuração** para essas ferramentas: colunas reais da entrada ("Carregar colunas"),
  rascunho com **Aplicar/Cancelar**, validação com mensagens claras sem perder a configuração válida,
  e selo **Configurar** no canvas quando falta algo.
- **Barra Ferramentas** por categorias recolhíveis, com busca ("Buscar ferramenta...") e destaque
  da ferramenta selecionada.
- Verbetes no glossário: ferramenta, fórmula, tipo da coluna, valor ausente, ranking, empate no
  ranking, limpeza de dados, linha duplicada, agregação e condições E/OU.

### Alterado
- "Caixas" passam a se chamar **Ferramentas** em todo o programa e no Guia.
- **Filtro:** combina condições com **E** ou **OU**; lista as colunas que chegam e só os operadores
  que valem para o tipo de cada uma; números com vírgula decimal e datas dd/mm/aaaa são convertidos
  para o tipo da coluna (valor inválido gera erro claro). Fluxos antigos continuam com E.
- **Agregação:** agrupa por qualquer coluna da entrada e permite escolher os cálculos (soma,
  contagem, contagem de distintos, média, mínimo, máximo) e o nome de cada resultado. Os totais
  padrão das notas continuam disponíveis e são o comportamento dos fluxos antigos.

## [0.2.2] - 2026-11-30

Veja as [notas da release](docs/releases/v0.2.2.md).

### Adicionado
- **Várias guias de fluxo** no Estúdio (Spec 0008): botão `+`, troca entre guias sem perder o estado
  (grafo, execução, resultados, Dossiê, seleção e desfazer de cada fluxo) e fechamento com confirmação.
- **Conexão com banco de dados** na área de importação: seletor "Arquivos XML | Banco de dados" e
  caixa "Banco". Conector **SQLite** somente leitura, com a biblioteca padrão do Python.
- **Configurações do Dossiê**: escolher quais das 11 seções existentes entram na saída (HTML,
  Markdown e PDF), salvas no fluxo e também pelo botão "Conteúdo" da janela do Dossiê.
- **Tela de inicialização** com o logo e a versão enquanto o programa carrega.
- Verbete "Banco de dados (SQLite)" no glossário.

### Alterado
- Vaquinha Guia com as artes oficiais: `vaquinha_sentada.png` aguardando e `vaquinha_ajudando.png`
  ajudando; balão "Precisa de ajuda?" redesenhado.
- Novas `logo_pequeno.png` e `logo_grande.png` em todo o app, no Dossiê, no Guia, no ícone do
  executável e no instalador (derivados gerados por `packaging/make_icon.py`, sem alterar as artes).
- Ordem dos botões do topo: Menu → Guias SPED → Estúdio.
- Caixa "Fonte oficial" dos Guias SPED reorganizada.

### Removido
- Desenho anterior da Vaquinha em SVG e o script que regravava `logo_*.png` a partir dele.

### Corrigido
- Fechar a ajuda pelo "X" deixava a vaquinha na pose de ajuda.

## [0.2.1] - 2026-11-30

Veja as [notas da release](docs/releases/v0.2.1.md).

### Adicionado
- Guias SPED das **seis escriturações** (Spec 0007): EFD ICMS/IPI, EFD-Contribuições, ECD, ECF,
  EFD-Reinf e e-Financeira, extraídos dos documentos oficiais mais recentes do Portal SPED.
- Versão de cada guia visível na aba (documento, versão, fonte e origem) e **atualização pelo Portal
  SPED** com um clique e barra de progresso (só por ação do usuário, só gov.br, validada e
  restaurável). Emenda 1.1.0 da Constituição (Art. II §7).
- Arquivos da ECD e da ECF reconhecidos e abertos no Explorador SPED.
- Dossiê com **indicadores visuais** (conferências, diferença por regra, caminho dos dados) e
  **download em PDF**, gerado localmente pelo Edge, sem rede.
- Atalhos de teclado: Ctrl+Z/Ctrl+Y, Ctrl+C/X/V, Ctrl+D, Ctrl+S, Esc e Delete; botões
  Desfazer/Refazer; Ctrl+C copia a linha da tabela; "x" para excluir uma caixa ao passar o mouse.
- Verbetes novos no glossário: ECD, ECF, EFD-Reinf, e-Financeira e evento.

### Alterado
- Guia Prático da EFD ICMS/IPI atualizado de 3.2.2 para **3.2.4** (campos novos como IND_BENEFICIO).
- Modo Especialista mostra o **nome oficial** das colunas (tag do XML da NF-e, campo do Guia do SPED).
- Nova **Vaquinha** e novo logo/ícone, só com a paleta da marca e contorno contínuo; "Precisa de
  ajuda?" em balão de fala.
- Extrator dos guias passou para o backend (`app.guias_extract`); `pypdf` virou dependência.

### Corrigido
- Botão **Escolher XMLs** não abria o seletor no aplicativo instalado (filtro de arquivo recusado
  pelo pywebview); falhas do diálogo agora aparecem na tela.

## [0.2.0] - 2026-11-30

Veja as [notas da release](docs/releases/v0.2.0.md).

### Adicionado
- Aba **Guias SPED** (Spec 0004): visão geral, registros e campos, regras de validação e alíquotas do
  SPED Fiscal e do SPED Contribuições, extraídos dos Guias Práticos oficiais (EFD ICMS/IPI 3.2.2 e
  EFD-Contribuições 1.35) por `packaging/extract_guia_sped.py`.
- Regras de validação **editáveis** (ligar/desligar, severidade e tolerância) e pacotes de alíquotas
  editáveis; as edições ficam à parte e podem ser restauradas. São as mesmas regras que rodam no
  Explorador e nas caixas.
- Suporte à **EFD-Contribuições**: detecção automática do tipo de SPED, leiaute próprio, arquivo de
  exemplo fictício e pacotes de PIS e COFINS (cumulativo e não cumulativo); pacote de ICMS
  interestadual e de consistência do C170.
- Caixa **Salvar tabela tratada** e **rota de tratamento** gravada ao lado da tabela no Data Lake
  (Spec 0005); botão "Ver rota de tratamento" no catálogo.
- Dossiê com rota de tratamento, tabelas tratadas e glossário.
- Painel **Entender esta linha**, aberto com um clique na linha, com as abas "De onde veio?" e
  "Como foi calculado".
- Trilha pronta "Conferir PIS e COFINS no SPED Contribuições".
- Nova **Vaquinha Guia** desenhada em SVG, sentada à espera e em pé ao abrir a ajuda; logo e ícone
  gerados do mesmo desenho (Spec 0006).

### Alterado
- Conferência de impostos genérica: colunas `tributo`, `base_calculo`, `aliquota_aplicada`,
  `aliquota_esperada`, `valor_destacado`, `valor_esperado`, `diferenca` e `situacao_fiscal`.
- Dicas do glossário nas colunas viram um ícone ⓘ e abrem fora da tabela, sem serem cortadas.
- Ligações do canvas presas aos pontos de conexão das caixas.
- Menu sem borda, com destaque ao passar o mouse; a barra superior não mostra mais o código da execução.
- O Dossiê é gerado por último na execução, para incluir as tabelas tratadas do mesmo fluxo.
- CI enxuto (um workflow de verificação e um de release) e Dependabot mensal e agrupado.

### Removido
- Botões "De onde veio?" e "Entender o cálculo" da faixa de linha selecionada (substituídos pelo
  painel "Entender esta linha").

## [0.1.1] - 2026-11-29

Veja as [notas da release](docs/releases/v0.1.1.md).

### Adicionado
- Explorador SPED (EFD ICMS/IPI): Mapa do arquivo, árvore pai → filho e Ficha do registro, com
  validações estruturais, busca e navegação por teclado (Spec 0002).
- Leiaute declarativo `layouts/efd_icms_ipi.yaml` e caixa de fluxo "Trazer arquivo SPED".
- Interface em dupla camada (Spec 0003): modos Essencial/Especialista, glossário integrado, frase de
  resultado por caixa, "De onde veio?", "Entender o cálculo", funil de aprovação e trilhas prontas.
- Endpoints de linhagem e de motivos de exclusão.
- Selo de privacidade, "Apagar dados desta análise" e retenção automática de 30 dias.
- CI com ruff, mypy strict, pytest com cobertura, tsc, eslint, vitest, pip-audit e npm audit;
  Dependabot; `SECURITY.md`; lock de dependências do backend.
- Guia do Usuário com capturas de tela e ferramentas para regerá-las.
- Base de Spec-Driven Development (`specs/`) e workflow de release automatizado.

### Alterado
- CPF separado do CNPJ (`cpf_emit`/`cpf_dest`) e mascarado nas saídas (LGPD).
- Valores monetários em `Decimal(18,2)` e ICMS esperado calculado em aritmética decimal.
- "Resumir e somar" soma colunas `VL_*` do SPED e ignora totais de cabeçalho repetidos.

### Segurança
- SQL de usuário em sandbox do DuckDB (sem acesso a arquivos, rede ou extensões, com configuração
  travada) e com tempo limite.
- API local protegida por validação de Host e Origin e por token de sessão; CORS só em desenvolvimento.
- XML lido com `defusedxml`; limites de tamanho e de quantidade nos envios.

## [0.1.0] - 2026-11-29

Primeira versão pública (beta). Veja as [notas da release](docs/releases/v0.1.0.md).

[Não lançado]: https://github.com/beckz-aguiar/fiscow/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/beckz-aguiar/fiscow/releases/tag/v0.1.1
[0.1.0]: https://github.com/beckz-aguiar/fiscow/releases/tag/v0.1.0
