# Spec 0025: uma experiência só (sem os modos Essencial e Especialista)

- **Status:** Implementada (v0.4.0) · **Data:** 2026-12-05
- **Origem:** revisão pedida pelo usuário: "não tem muita diferença entre as duas versões". O
  levantamento confirmou: os modos da Spec 0003 (H1) só trocavam **nomes** (ferramentas, colunas,
  situação), a frase da caixinha × contadores, os códigos no Explorador SPED, a visão inicial e a
  Consulta SQL. Telas, painéis, opções, regras e guias eram os mesmos. Decisão do usuário: **remover
  os modos, mantendo toda a parte didática** (explicações do SPED, frases, glossário).
- **Substitui:** Spec 0003, H1 (o restante da 0003 continua valendo).

## Requisitos
- **R1** Não há mais escolha de modo: some a janela do primeiro uso, o seletor
  Essencial / Especialista da barra superior, o passo "Essencial ou Especialista" do guia passo a
  passo e o tópico da Vaquinha. A preferência antiga (`fiscow.ui_mode.v1`) é ignorada.
- **R2** Uma apresentação só, que junta o didático e o técnico, sem esconder nada:
  | Onde | Como fica |
  |---|---|
  | Ferramentas (barra, caixinha, painel) | nome simples ("Separar o que importa") e dica simples; o painel mostra também o **detalhe técnico** (o texto que era do Especialista) |
  | Cabeçalho das colunas | nome simples ("Valor do ICMS") com o **código oficial** embaixo (`V_ICMS`) quando forem diferentes |
  | Situação na tabela | texto simples ("Imposto a mais"); o código (`DIVERGENTE_A_MAIOR`) na dica do mouse |
  | Caixinha depois de executar | a frase explicando o resultado (sem frase, os contadores ✓ / ✕) |
  | Explorador SPED | explicação de cada campo **e** a posição e o código do campo, o código por trás do valor e a linha original do arquivo (recolhida) |
  | Consulta SQL | sempre disponível na barra Ferramentas (Fórmulas), com o nome "Consulta avançada" |
  | Visão inicial do Estúdio | Dinheiro, como era para quem começava |
- **R3** Os números não mudam (Constituição, Art. VII §1): só a apresentação foi unificada.
- **R4** Guia do usuário, glossário e capturas de tela atualizados: sai a seção "Modo Essencial ou
  Especialista?"; a tela anotada perde o marcador do seletor de modo.

## Cenários
- **Dado** o primeiro uso, **então** o Fiscow abre direto (com o guia passo a passo), sem perguntar o modo.
- **Dado** a tabela de dados, **então** a coluna `v_icms` mostra "Valor do ICMS" e, embaixo, `V_ICMS`.
- **Dado** um registro C170 no Explorador SPED, **então** vejo a explicação de cada campo, o código
  do campo e, ao abrir "Linha original", a linha do arquivo.
- **Dado** a barra Ferramentas, **então** a Consulta avançada (SQL) aparece em Fórmulas.

## Testes
- Frontend: barra sem o seletor de modo, títulos de coluna com código, situação com dica,
  ficha do registro SPED com explicação e código, Consulta SQL na barra, caixinha com a frase.
