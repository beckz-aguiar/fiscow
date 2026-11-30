# Spec 0008: Nova identidade, splash, várias guias de fluxo, Dossiê configurável e banco de dados (v0.2.2)

- **Status:** Implementada (v0.2.2) · **Data:** 2026-11-30
- **Origem:** pedido do usuário para a 0.2.2 (10 itens). Restrições: preservar o que funciona, não
  alterar os PNGs fornecidos, não presumir tecnologia não definida, não alterar regras fiscais/SPED.

| Item | História |
|---|---|
| 1. Estados da vaquinha com `vaquinha_sentada.png` / `vaquinha_ajudando.png` | H1 |
| 2. Balão da vaquinha mais moderno | H2 |
| 3. Novas `logo_pequeno.png` / `logo_grande.png` e ícone | H3 |
| 4. Tela de inicialização | H4 |
| 5. Caixa inferior esquerda dos Guias SPED | H5 |
| 6. Ordem Menu → Guias SPED → Estúdio | H6 |
| 7. Vários fluxos em guias no Estúdio | H7 |
| 8. Conexão com banco de dados na área de importação | H8 |
| 9. Configurações do Dossiê | H9 |
| 10. Versão 0.2.2 e publicação | — |

## Decisões
- **Banco de dados (H8):** o projeto não tinha conector externo. Decisão do usuário: **SQLite** com o
  `sqlite3` da biblioteca padrão (nenhuma dependência nova). Outros bancos aguardam decisão técnica
  (driver, autenticação) e aparecem como pendentes na interface.
- **Artes da marca (H1, H3):** os PNGs fornecidos ficam na raiz e são só **lidos**;
  `packaging/make_icon.py` gera os derivados (tamanhos de tela, `.ico`, imagens do instalador). O
  pipeline antigo da Vaquinha em SVG foi removido porque sobrescrevia `logo_*.png`.

## Histórias

### H1: Vaquinha em dois estados
- **Dado** a ajuda fechada, **então** a vaquinha aparece aguardando (`vaquinha_sentada.png`).
- **Quando** clico nela, **então** ela passa a ajudando (`vaquinha_ajudando.png`) e a ajuda abre.
- **Quando** fecho a ajuda por qualquer caminho (vaquinha, "X", uma ação do tópico, ocultar),
  **então** ela volta a aguardando. (Antes, fechar pelo "X" deixava a pose de ajuda.)

### H2: Balão moderno
- Superfície limpa, borda fina, sombra suave no marrom da marca, ponto verde da marca como acento;
  mesma hierarquia ("Precisa de ajuda?" / "Clique na vaquinha"); sem emoji.

### H3: Logos e ícone
- Ícone do cabeçalho, favicon, painel de ajuda, Dossiê, Guia do Usuário, splash, `.ico` do
  executável e do instalador e imagens do instalador vêm das novas artes.

### H4: Splash
- Janela pequena e sem moldura com o logo, "Versão 0.2.2" e indicação de carregamento, aberta antes
  da carga pesada (FastAPI/Polars/DuckDB e a política de retenção passaram para o carregamento em
  segundo plano). A janela principal é criada escondida e aparece quando termina de carregar, quando
  a splash fecha. Sem espera artificial. Feita com o pywebview (já usado); HTML autocontido, sem rede.

### H5: Caixa "Fonte oficial" dos Guias SPED
- Mesma função (abre "Versões e atualizações") e posição; organização: rótulo, documento, versão,
  origem (Original/Atualizado) e o atalho, com separador e hierarquia discreta.

### H6: Ordem dos botões
- Menu → Guias SPED → Estúdio, sem mudar o que cada um faz.

### H7: Várias guias de fluxo
- Guias no topo da área de trabalho, botão `+` para um fluxo novo, "x" para fechar (com confirmação
  se o fluxo tem caixas).
- A guia ativa usa o estado já existente do Estúdio; ao trocar, o estado completo é guardado e
  restaurado: grafo, execução, resultados, Dossiê, seleção, gaveta de dados e histórico de desfazer
  (por guia). Trocar de guia fica bloqueado durante uma execução, para o resultado voltar à guia certa.
- Abrir fluxo, trilhas e exemplo continuam carregando na guia atual, como antes.
- As guias valem durante a sessão; cada fluxo continua podendo ser salvo em `.fiscow.json`.

### H8: Banco de dados na área de importação
- A caixa de entrada ganha o seletor **Origem dos dados: Arquivos XML | Banco de dados** (troca o
  tipo da caixa mantendo id, posição e ligações). Também há a caixa "Banco" na paleta.
- SQLite: arquivo escolhido pelo diálogo nativo ou digitado, "Conectar" lista tabelas e views com
  linhas e colunas, e a tabela escolhida entra no fluxo.
- Segurança: somente leitura (`mode=ro`), assinatura `SQLite format 3` conferida, só nomes que existem
  no `sqlite_master` (sem SQL livre), limite de 5 milhões de linhas, leitura determinística, SHA-256
  do arquivo na rota de tratamento.

### H9: Configurações do Dossiê
- Catálogo com as 11 seções que o Dossiê já produz (nenhuma nova): indicadores, gráficos,
  oportunidades, memória de cálculo, etapas, rota de tratamento, tabelas tratadas, glossário,
  registros separados, integridade e fundamentação legal. Cabeçalho e rodapé sempre aparecem.
- A escolha fica salva no fluxo (caixa "Gerar relatório", `config.secoes`) e pode ser feita também
  pela janela do Dossiê ("Conteúdo"), que regenera na hora. Vale para HTML, Markdown e PDF.

## Fora do escopo / pendências
- Conectores de bancos de servidor (SQL Server, PostgreSQL...) — dependem de decisão técnica.
- Guardar as guias abertas entre sessões.

## Verificação
- Backend: `test_desktop.py` (splash, importação adiada), `test_dossier_visual.py` (seções),
  `test_database_source.py` (SQLite).
- Frontend: `CowGuide.test.tsx`, `DossierSectionsPicker.test.tsx`, `DatabaseSource.test.tsx`,
  histórico por guia em `editor.test.tsx`.
- E2E com Playwright: independência das guias, ordem dos botões, conexão SQLite e Dossiê.
