# Spec 0007: Todos os Guias SPED, Dossiê visual, editor com atalhos e nova identidade (v0.2.1)

- **Status:** Implementada (v0.2.1) · **Data:** 2026-11-30
- **Origem:** pedido do usuário para a 0.2.1 (11 itens), listados abaixo com a história que os cobre.

| Item do pedido | História |
|---|---|
| 1. Guias mais atualizados e **todos** os guias (não só ICMS/IPI e Contribuições) | H1 |
| 2. Mostrar qual versão de cada guia está em uso | H1 |
| 3. Atualizar as versões com um botão, com barra de progresso | H2 |
| 4. Nomes das colunas no modo Especialista iguais ao documento/guia | H4 |
| 5. Dossiê com indicadores visuais (gráficos) | H5 |
| 6. Baixar o Dossiê em PDF | H5 |
| 7. Botão "Escolher XMLs" não funcionava | H3 |
| 8. Ctrl+Z, Ctrl+C, Ctrl+V e demais atalhos | H6 |
| 9. "x" para excluir uma caixa ao passar o mouse | H6 |
| 10. Logo e vaquinha mais bem acabados, na paleta da marca | H8 |
| 11. "Precisa de ajuda?" num balão de fala estilizado | H8 |

Escopo decidido com o usuário: as **seis escriturações do SPED** com leiaute publicado no Portal
SPED (EFD ICMS/IPI, EFD-Contribuições, ECD, ECF, EFD-Reinf e e-Financeira). O eSocial fica fora
(leiaute XML próprio, portal separado).

## Fontes (carga inicial, conferidas em 2026-11-30 no Portal SPED)

| Escrituração | Documento | Versão |
|---|---|---|
| EFD ICMS/IPI | Guia Prático | 3.2.4 (Ato COTEPE/ICMS 86/2026) — antes 3.2.2 |
| EFD-Contribuições | Guia Prático | 1.35 (a mais recente publicada) |
| ECD | Manual de Orientação do Leiaute 9 | atualização de maio/2026 |
| ECF | Manual de Orientação do Leiaute 12 | atualização de 23/07/2026 |
| EFD-Reinf | Manual de Orientação do Usuário | 2.1.2.1 |
| e-Financeira | Manual, Anexos II, III e IV (leiautes) | 2.1.3 (produção em 16/11/2026) |

## Histórias

### H1: Consultar todos os Guias e saber a versão em uso (P1)
- **Dado** a aba Guias SPED, **quando** escolho qualquer uma das seis escriturações, **então** vejo
  a visão geral, os registros (ou eventos, nas escriturações em XML) com seus campos e as regras.
- **Dado** qualquer tela da aba, **então** vejo o documento oficial e a versão em uso, com o link
  para a fonte e se ela veio com o Fiscow ou foi atualizada.
- Arquivos da **ECD e da ECF** são reconhecidos pelo registro 0000 (`LECD`/`LECF`) e abertos no
  Explorador SPED com as regras estruturais e os valores válidos extraídos do manual.

### H2: Atualizar os Guias pelo Portal SPED (P1)
- **Quando** clico em "Verificar atualizações", **então** o Fiscow consulta o Portal SPED (gov.br) e
  mostra, por escrituração, se há versão nova.
- **Quando** clico em "Atualizar", **então** vejo uma barra de progresso (consultando, baixando,
  lendo, conferindo) e, ao final, a versão nova passa a valer nas próximas análises.
- **Segurança (Constituição Art. II §7, emenda 1.1.0):** só por clique; só `https://www.gov.br`,
  inclusive após redirecionamento; limite de 40 MB; assinatura `%PDF-` conferida; extração validada
  pelo modelo `GuiaSped`; recusa se o catálogo novo tiver menos de 60% dos registros do atual;
  gravação atômica à parte (`guias_atualizados/`); "Restaurar" volta ao catálogo embutido.
- O cache do Explorador inclui a impressão digital do Guia: depois de atualizar, os arquivos são
  relidos com o leiaute novo.

### H3: Escolher XMLs no aplicativo instalado (P0, bug)
- Causa: o filtro do diálogo nativo "Arquivos XML NF-e (*.xml)" tem hífen, que o pywebview recusa;
  o erro sumia em silêncio. Os filtros agora ficam centralizados e testados, e falhas do diálogo
  aparecem para o usuário.

### H4: Nomes oficiais no modo Especialista (P2)
- NF-e: a tag do XML conforme o Manual de Orientação do Contribuinte (`chNFe`, `nNF`, `ICMS.vBC`).
- SPED: o nome do campo no Guia (`VL_DOC`); campos do registro pai como `C100.NUM_DOC`.
- Colunas calculadas pelo Fiscow, sem nome oficial: em maiúsculas (`VALOR_ESPERADO`).

### H5: Dossiê visual e em PDF (P1)
- Três indicadores: resultado de cada conferência (barra segmentada conformes × divergência e
  imposto na nota × esperado), diferença por regra (barras divergentes a partir do zero) e caminho
  dos dados (medidor por etapa). HTML/CSS puros, sem JavaScript, com todo valor também escrito.
- Cores validadas pelo validador de paleta contra as superfícies clara e escura.
- "Baixar PDF": o backend regenera o Dossiê da execução e o imprime com o Microsoft Edge local, em
  modo headless, perfil temporário e resolução de nomes bloqueada (sem rede).

### H6: Editar o fluxo como em qualquer programa (P1)
- Ctrl+Z / Ctrl+Y (Ctrl+Shift+Z): desfazer e refazer, com mudanças rápidas agrupadas num passo.
- Ctrl+C / Ctrl+X / Ctrl+V / Ctrl+D: copiar, recortar, colar e duplicar caixas (id novo, posição
  deslocada, ligações internas mantidas). Ctrl+S salva, Esc tira a seleção, Delete exclui.
- Em campos de texto os atalhos são os do próprio campo.
- Com o painel "Entender esta linha" aberto, Ctrl+C copia a linha com os títulos (para o Excel).
- Botão "x" no canto de cada caixa ao passar o mouse (ou ao focar com o teclado).

### H8: Identidade visual (P2)
- Vaquinha redesenhada só com a paleta da marca, contorno único e contínuo, chifres e orelhas
  presos atrás da cabeça, manchas recortadas pela forma (clipPath). Mesmas poses (sentada / em pé).
- Logo, ícone e imagens do instalador gerados do mesmo desenho.
- "Precisa de ajuda?" num balão de fala com ponta apontando para a vaquinha.

## Fora do escopo
- eSocial. Leitura de arquivos da EFD-Reinf e da e-Financeira (XML) no Explorador: nesta versão elas
  são catálogos de consulta.
- Regras executáveis específicas da ECD/ECF além de valores válidos e estrutura.

## Verificação
- Backend: `tests/test_guias_catalogos.py` (catálogos, ECD no Explorador, atualização sem rede,
  recusa de documento ruim, API), `tests/test_dossier_visual.py`, `tests/test_desktop.py`.
- Frontend: `src/features/editor/editor.test.tsx`, nomes oficiais em `content.test.ts`.
- Verificação visual com Playwright e teste ponta a ponta real da atualização (EFD-Reinf).
