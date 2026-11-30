# Spec 0006: Nova vaquinha e ajustes de usabilidade (v0.2.0)

- **Status:** Implementada (v0.2.0) · **Data:** 2026-11-30
- **Origem:** itens 1, 2, 3, 5, 6, 7 e 10 do pedido do usuário.

## Histórias
- **H1 (itens 1 e 2):** a vaquinha é redesenhada no estilo da referência (ilustração plana, tons pastel,
  bochechas rosadas, chifrinhos listrados, sininho na coleira). No canto inferior direito ela fica
  **sentada, de corpo inteiro**, na mesma postura da referência; ao clicar, **levanta** e abre a caixa de
  ajuda. Logo, ícone do app/instalador e imagens do guia usam a mesma personagem.
- **H2 (item 3):** o botão Menu não tem contorno; o destaque aparece só ao passar o mouse ou focar.
- **H3 (item 5):** as conexões sempre encostam nas bolinhas, mesmo quando a caixa cresce com a frase de
  resultado.
- **H4 (item 6):** a explicação de uma coluna fica num ícone ⓘ que nunca é cortado; o nome da coluna
  volta a ser só "ordenar".
- **H5 (item 7):** clicar numa linha abre o painel "Entender esta linha" com as abas "De onde veio?" e
  "Como foi calculado"; uma dica acima da tabela avisa que as linhas são clicáveis.
- **H6 (item 10):** a barra superior não mostra identificadores técnicos da execução.

## Critérios de aceite
- Nenhum `run_...` visível na interface no modo Essencial.
- Tooltip do glossário visível por inteiro em qualquer cabeçalho de tabela (teste automatizado).
- Animação da vaquinha respeita `prefers-reduced-motion`.
