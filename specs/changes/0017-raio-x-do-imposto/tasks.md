# Tarefas 0017 — Raio-X do imposto

Testes primeiro. `[P]` = pode rodar em paralelo com a anterior. Cada entrega fecha com CI verde,
contrato OpenAPI regenerado, glossário e Guia do Usuário atualizados.

## Entrega 1 — Fundação (concluída em 2026-11-30)
- [x] **T-001** Conferir no MOC vigente o texto da regra W16-10 e as exceções; registrar a citação
      (versão do MOC, regra, rejeição 610) no plano e no glossário.
- [x] **T-002** Testes do leitor de NF-e com XMLs fictícios cobrindo: ICMS00/20/40/60, ST, IPI, PIS e
      COFINS (CST 01, 04, 06, 49), desconto, frete, seguro, outras, II, DIFAL, CRT 1/3/4, IBS/CBS.
- [x] **T-003** Leitor de NF-e: extrair os campos da H10 (vazio ≠ zero).
- [x] **T-004** Check-up: conferência W16-10 por nota ("total não fecha"), com tolerância de centavos.
- [x] **T-005** [P] Mapear o C170 (EFD ICMS/IPI e Contribuições) para os mesmos nomes de fatia.
- [x] **T-006** [P] Pacotes `pis_nfe_*` e `cofins_nfe_*` com dispositivo, vigência e fonte; testes.
- [x] **T-007** Separar as abas: Guias SPED × Regras tributárias (Reforma vai para Regras); endereços
      `regras/{pack_id}/{rule_id}` e `guias/{sped}/{registro}/{campo}`; testes de navegação.
- [x] **T-008** Atualizar glossário (imposto por dentro/por fora, CRT, Sankey, nota complementar, CC-e).

## Entrega 2 — Raio-X
- [ ] **T-009** Testes golden da montagem de fatias (nota simples, com ST e IPI, Simples Nacional,
      nota que não fecha, item sem regra, item sem dados).
- [ ] **T-010** Montagem de fatias a partir da execução (entrada + conferências), por item.
- [ ] **T-011** Testes golden do layout (fechamento das colunas, ordenação, "Outros", determinismo).
- [ ] **T-012** Layout determinístico do Sankey (4 colunas, curvas, identidades estáveis).
- [ ] **T-013** Cópia dos pacotes aplicados no banco da execução + rota da regra na versão usada.
- [ ] **T-014** Rota `dinheiro` (escopo, agrupamento, cenário) + contrato OpenAPI + tipos gerados.
- [ ] **T-015** Dedução a partir do lote (UFs, CRT, CNPJ frequente, alíquotas) e respostas por CNPJ.
- [ ] **T-016** Rota `raiox`: lote + respostas → fluxo automático → execução.
- [ ] **T-017** Tela inicial "Arraste suas notas" + cartão de perguntas (sugestão marcada, "Não sei").
- [ ] **T-018** Visão Dinheiro: SVG, trilha, seletores, dica, filtro da tabela, teclado, tabela
      equivalente; alternância [Processo] [Dinheiro] com seleção sincronizada.
- [ ] **T-019** Painel da regra por cima da análise (versão do cálculo, aviso de mudança, abrir em
      Regras tributárias).
- [ ] **T-019a** Link "o que é este campo" em faixas e valores vindos do SPED: endereço
      `guias/{sped}/{registro}/{campo}` e o mesmo painel por cima, abrindo o campo no Guia SPED.

## Entrega 3 — Correção e acabamento
- [ ] **T-020** Benchmark com XMLs sintéticos: medir 1 e 1.000 notas até o "Como está".
- [ ] **T-021** Cenários "Como deveria ser" e "Comparar" (faixa extra / fantasma tracejada) + resumo.
- [ ] **T-022** Animação entre cenários (interpolação por identidade de faixa; respeitar
      "movimento reduzido" do sistema).
- [ ] **T-023** Orientação de solução por tipo de diferença, com fonte.
- [ ] **T-024** Sankey do item em "Entender esta linha".
- [ ] **T-025** Dossiê: Sankey estático + exemplos antes/depois.
- [ ] **T-026** Guia do Usuário (capturas novas), README, CHANGELOG, capabilities; teste com
      usuários (CS-001) agendado.
