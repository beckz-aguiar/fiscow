# Plano 0017 — Raio-X do imposto

- **Spec:** [spec.md](spec.md) · **Status:** Aguarda aprovação · **Data:** 2026-11-30

## Pendências da spec, resolvidas

1. **Fórmula do valor da nota (T-001, conferida no texto oficial).** Regra de validação **W16-10**
   do MOC 7.00, Anexo I (nov/2020), na redação da **NT 2023.004 v1.11** (produção desde 01/07/2024),
   rejeição **610** ("Total da NF difere do somatório dos Valores compõe o valor Total da NF"),
   aplicação **facultativa** pela SEFAZ:
   `vNF = vProd − vDesc − vICMSDeson + vST + vFCPST + vICMSMonoReten + vFrete + vSeg + vOutro + vII +
   vIPI + vIPIDevol + vServ (+ PIS-ST se indSomaPISST = 1) (+ COFINS-ST se indSomaCOFINSST = 1)`.
   Exceções: (1) faturamento direto de veículo novo (`tpOp = 2`) não soma vST, vFCPST nem vIPIDevol;
   (2) não se aplica a importação (CFOP iniciado por 3); (4) o ICMS desonerado só é deduzido nos itens
   com `indDeduzDeson = 1` (com 0 ou vazio, não deduz). Fonte: documentos do Portal da NF-e
   (cópias oficiais na SVRS). Como a regra é facultativa, notas autorizadas podem não fechar: o
   Fiscow mostra a diferença como faixa "não explicado" e achado no check-up (RF-004), sem bloquear.
2. **Metas de desempenho.** Mantidas como metas (1 nota ≤ 1 s; 1.000 notas ≤ 5 s até o "Como está").
   Medidas por `scripts/benchmark_raiox.py` (XMLs fictícios e determinísticos, T-020), em
   2026-12-01: **1 nota: 0,55 s; 1.000 notas (5.000 itens): 4,5 s** com arquivos recém-criados e
   cerca de 2,6 s com arquivos já lidos. A primeira medição deu 8,9 s: o perfil mostrou 4,8 s só
   abrindo arquivos (varredura de arquivos novos pelo Windows) e cada XML aberto duas vezes (parse
   e hash do manifesto). Corrigido lendo cada XML uma vez só (o hash sai da mesma leitura).
3. **CS-001 (usuário leigo).** Teste guiado com 5 pessoas sem formação fiscal, tarefa "descubra quanto
   de ICMS há nas suas notas e se está certo", cronometrado, sem instrução. Registro em
   `specs/changes/0017-raio-x-do-imposto/teste-usuarios.md`. Não bloqueia a entrega técnica.

## Arquitetura

```text
Upload ──► leitura completa (B-321) ──► perguntas (só o que falta) ──► fluxo "Raio-X" automático
                                                                        │
             ┌──────────────── execução registrada (manifesto + cópia dos pacotes usados)
             ▼
   Montagem das fatias de valor (backend) ──► layout determinístico do Sankey (backend)
             │                                         │
             └──► API "dinheiro" ──► visão Dinheiro (SVG, interação, animação) e Dossiê (SVG estático)
```

### 1. Leitura completa dos valores (B-321)
- O leitor de NF-e passa a extrair, por item, os campos da H10 (produto, desconto, frete, seguro,
  outras; ICMS, ICMS-ST, FCP, FCP-ST, desoneração; IPI; PIS e COFINS com CST; DIFAL; II; IBS/CBS
  quando houver) e, da nota, `CRT`, `vServ` e os totais. Campos ausentes ficam vazios (Spec 0015).
- Valores monetários em Decimal(18,2); alíquotas em número; nada vira zero.
- O registro C170 do SPED (e o documento pai) é mapeado para os mesmos nomes de fatia.
- O check-up de integridade ganha a conferência W16-10 por nota ("total não fecha").

### 2. Fatias de valor e layout do Sankey (backend, sem dependência nova)
- Um módulo de **montagem de fatias** lê a tabela da entrada e os resultados de cada conferência da
  execução e produz, por item, as fatias: mercadoria, cada tributo (declarado e esperado, situação,
  referência da regra), por fora, frete, desconto, "sem tributos" e "não explicado".
- Um módulo de **layout** recebe (escopo, agrupamento, cenário) e devolve nós e faixas com coordenadas:
  4 colunas fixas, ordenação determinística (valor desc., depois rótulo), agrupamento em "Outros"
  acima de ~12 faixas, faixas como curvas entre intervalos verticais. As mesmas identidades de nó e
  faixa são usadas nos cenários "Como está" e "Como deveria ser", o que permite animar a troca.
- **Por que no backend:** o mesmo layout serve à tela e ao Dossiê; é testável com dados fixos
  ("golden"); não exige biblioteca nova no frontend; e mantém o gráfico determinístico (RNF-002).
- **Comparar:** cada faixa de tributo leva declarado e esperado; a diferença vira faixa extra
  ("a mais") ou faixa fantasma tracejada ("a menos").

### 3. API (contratos no OpenAPI; tipos gerados no frontend)
- `GET /api/runs/{run_id}/dinheiro?escopo=lote|produto|nota|item&ref=...&agrupamento=...&cenario=
  declarado|esperado|comparar` → nós, faixas, totais, resumo e referências de regra.
- `GET /api/runs/{run_id}/regras/{pack_id}/{rule_id}` → a regra **na versão usada** na execução.
- `GET/PUT /api/empresas/{cnpj}/respostas` → regime de PIS/COFINS e confirmação da empresa analisada.
- `POST /api/raiox` → recebe o lote enviado e as respostas, monta e executa o fluxo "Raio-X" e
  devolve a execução (o mesmo motor de sempre; o fluxo fica visível na visão Processo).

### 4. Regra na versão do cálculo (B-325)
- Na execução, cada pacote aplicado é **copiado** (conteúdo canônico) para o banco da própria
  execução, ao lado do manifesto (que já guarda versão e hash). O link da faixa abre essa cópia; se o
  hash atual for diferente, o painel avisa "Esta regra mudou depois desta análise".
- Cada regra ganha endereço estável: `regras/{pack_id}/{rule_id}` (aba Regras tributárias).

### 5. Perguntas e perfil por empresa (B-323)
- Dedução a partir do lote: UFs, CRT (Simples/MEI × normal), CNPJ mais frequente, alíquotas de
  PIS/COFINS usadas (base da sugestão de regime).
- Respostas guardadas localmente por CNPJ, na pasta de dados do Fiscow (formato validado, escrita
  atômica, como os pacotes do usuário). O perfil único atual continua existindo e passa a ser
  preenchido a partir dessas respostas.

### 6. Fluxo "Raio-X" automático
- Gerado de forma determinística a partir das respostas: entrada NF-e → conferências (ICMS: pacotes
  existentes; PIS e COFINS para notas: novos pacotes, B-327) em paralelo a partir da entrada →
  Dossiê. Itens que nenhuma regra cobre aparecem como "sem regra" (ex.: ICMS interno fora de SP,
  enquanto não houver pacotes por UF), sem esconder.
- Regime "Não sei": as conferências de PIS/COFINS não são incluídas e as faixas ficam "aguardando o
  regime".

### 7. Novos pacotes de regras (B-327)
- `pis_nfe_*` e `cofins_nfe_*` (cumulativo e não cumulativo) sobre os campos de PIS/COFINS da NF-e,
  com os mesmos dispositivos, vigências e fontes revisados na Spec 0015.

### 8. Frontend
- **Alternância [Processo] [Dinheiro]** no topo do Estúdio; seleção sincronizada entre as visões.
- **Visão Dinheiro:** renderização em SVG a partir do layout recebido; trilha (lote › produto › nota ›
  item); seletores de escopo, agrupamento e cenário; dica com valor exato; faixa clicada filtra a
  tabela; painel da regra por cima; animação entre cenários interpolando as coordenadas (mesmas
  identidades); navegação por teclado entre faixas; tabela equivalente.
- **Tela inicial:** área "Arraste suas notas" → perguntas (cartão didático) → Dinheiro.
- **Abas:** "Guias SPED" (visão geral, registros, validações, versões) e "Regras tributárias"
  (pacotes e alíquotas, Reforma Tributária, endereço por regra). Reaproveitam as visões existentes.
- **Guia SPED no contexto:** endereço `guias/{sped}/{registro}/{campo}`; faixas e valores vindos do
  SPED levam a referência do campo de origem e abrem o campo no Guia num painel por cima (o mesmo
  componente do painel da regra), sem sair da análise.
- **Entender esta linha:** Sankey do item no lugar das barras de "Como foi calculado".
- Cores e marcas seguem os tokens da marca e o guia de visualização do projeto (status com ícone e
  textura, nunca só cor; claro e escuro validados).

### 9. Dossiê
- Sankey do lote em SVG estático (mesmo layout do backend) e exemplos "como está × como deveria ser"
  por tipo de divergência.

## Constitution Check
- **Art. I (determinismo):** ✅ fatias e layout calculados no backend, com ordenação explícita e
  testes golden; nenhum dado aleatório no desenho.
- **Art. I §3 (manifesto):** ✅ ampliado com a cópia dos pacotes aplicados.
- **Art. II (privacidade):** ✅ tudo local; CPF mascarado em rótulos de agrupamento por cliente;
  respostas por CNPJ na pasta de dados local.
- **Art. III (entradas seguras):** ✅ mesmo leitor `defusedxml`; respostas validadas antes de gravar.
- **Art. IV (modularidade):** ✅ montagem de fatias e layout em módulos próprios; tipos gerados do
  OpenAPI; componentes do Sankey em `features/dinheiro/` (evitar crescer `App.tsx`).
- **Art. V (regras):** ✅ novos pacotes com dispositivo, vigência e fonte; link para a versão usada.
- **Art. VII (didática):** ✅ verbetes novos; textos Essencial/Especialista.
- **Dependências novas:** nenhuma prevista.

## Riscos
- **Cobertura de regras de ICMS** pequena (SP interna e interestadual): muitas faixas "sem regra" em
  outras UFs. Mitigação: mostrar com clareza; pacotes de alíquota interna por UF entram no backlog.
- **Lotes muito grandes:** o gráfico é agregado (máx. ~12 faixas por coluna); a montagem de fatias
  roda em DuckDB/Polars sobre a execução já gravada.
- **Notas que não fecham** por exceções do MOC: faixa "não explicado" com explicação, nunca erro.
- **`App.tsx` grande:** a visão Dinheiro nasce em feature própria e a alternância extrai o cabeçalho
  do Estúdio.

## Entregas
1. **Fundação** — T-001 a T-008: leitura completa, W16-10, pacotes PIS/COFINS NF-e, abas separadas.
2. **Raio-X** — T-009 a T-019: fatias, layout, API, cópia dos pacotes, perguntas, fluxo automático,
   visão Dinheiro, link para a regra.
3. **Correção** — T-020 a T-026: cenários, Sankey do item, Dossiê, benchmark, documentação.
