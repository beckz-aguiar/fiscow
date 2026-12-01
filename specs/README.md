# Spec-Driven Development (SDD) no Fiscow

O Fiscow é desenvolvido **a partir de especificações**: primeiro se descreve *o quê* e *por quê*,
depois *como*, e só então se escreve o código. Isso vale tanto para pessoas quanto para agentes de IA.

## Por que este modelo

Combinamos os dois frameworks de SDD mais maduros, ambos em Markdown puro e independentes de
ferramenta:

| Ideia | Origem | Por que adotamos |
|---|---|---|
| **Constituição** com princípios inegociáveis e o *Constitution Check* em cada plano | GitHub Spec Kit | Temas sensíveis (fiscal + LGPD) exigem regras que não se negociam a cada feature |
| Fluxo **specify → plan → tasks → implement** | GitHub Spec Kit | Separa requisito (negócio) de decisão técnica |
| Separação **`capabilities/` (verdade atual)** × **`changes/` (propostas)** | OpenSpec | O Fiscow já existe (*brownfield*): precisamos registrar o que o sistema faz hoje e revisar as mudanças como deltas |

Não dependemos da CLI de nenhum dos dois. Se quiser usar `specify` (Spec Kit) ou `openspec`, a
estrutura abaixo é compatível em espírito, e os templates estão em [`templates/`](templates/).

## Estrutura

```text
specs/
├── constitution.md          # Princípios inegociáveis (leia primeiro)
├── README.md                # Este processo
├── templates/               # proposal, spec, plan, tasks
├── capabilities/            # VERDADE ATUAL: o que o Fiscow faz hoje, por capacidade
├── changes/                 # MUDANÇAS EM ANDAMENTO: uma pasta por mudança
│   └── NNNN-nome-curto/
│       ├── proposal.md      # Por quê + escopo (curto)
│       ├── spec.md          # O quê: requisitos e cenários Dado/Quando/Então
│       ├── plan.md          # Como: arquitetura, contratos, Constitution Check
│       └── tasks.md         # Passos executáveis e verificáveis
├── archive/                 # Mudanças concluídas (histórico)
└── adr/                     # Decisões de arquitetura (ADRs): 0001 registro de etapas, 0002 manifesto
```

## Ciclo de vida de uma mudança

```text
 1. PROPOR    proposal.md     → alinhamento: problema, valor, fora de escopo
 2. ESPECIFICAR spec.md       → requisitos testáveis; dúvidas marcadas [PRECISA ESCLARECER]
 3. ESCLARECER                → resolver todos os [PRECISA ESCLARECER] antes do plano
 4. PLANEJAR  plan.md         → Constitution Check ✅ antes e depois do design
 5. TAREFAS   tasks.md        → tarefas pequenas, testes primeiro, marcadas [P] se paralelizáveis
 6. IMPLEMENTAR               → um PR por tarefa ou grupo coeso; CI verde
 7. ARQUIVAR                  → atualizar capabilities/ com a nova verdade; mover para archive/
```

**Regras de ouro**

- Uma spec descreve comportamento observável e **não** cita frameworks. Isso é assunto do plano.
- Todo requisito tem pelo menos um cenário **Dado / Quando / Então** que vira teste.
- Se o código divergir da spec durante a implementação, **a spec é atualizada no mesmo PR**.
- Mudanças triviais (correção de digitação, ajuste de estilo ou bump de patch) dispensam spec, mas
  continuam sujeitas à Constituição.

## Definition of Done

- [ ] Todos os cenários da spec têm teste automatizado passando
- [ ] Gates do CI verdes (Constituição, Art. VI §3)
- [ ] Constitution Check revisado no `plan.md`
- [ ] Termos novos adicionados ao glossário (Art. VII §2)
- [ ] Sem dados reais de clientes em fixtures, logs ou screenshots
- [ ] `capabilities/` atualizado e mudança movida para `archive/`
- [ ] README/CHANGELOG atualizados se o comportamento visível mudou

## Mudanças abertas

| ID | Mudança | Prioridade | Status |
|---|---|---|---|
| [0001](changes/0001-hardening-seguranca/proposal.md) | Hardening de segurança e privacidade | **P0** | Implementada (v0.1.1) |
| [0002](changes/0002-explorador-arvore-sped/proposal.md) | Parser SPED + Explorador visual em árvore | P1 | Implementada (v0.1.1); RNF-001 (desempenho por GB) pendente |
| [0003](changes/0003-ux-didatica-dupla-camada/proposal.md) | UX didática em dupla camada (Essencial × Especialista) | P1 | Implementada (v0.1.1); CS-001 (teste com usuários) pendente |
| [0004](changes/0004-guias-sped-editaveis/spec.md) | Guias SPED editáveis (regras e alíquotas extraídas dos Guias Práticos) | P1 | Implementada (v0.2.0) |
| [0005](changes/0005-tabela-tratada-e-rota/spec.md) | Tabela tratada no Lake e rota de tratamento; Dossiê didático | P1 | Implementada (v0.2.0) |
| [0006](changes/0006-mascote-e-usabilidade/spec.md) | Nova Vaquinha e ajustes de usabilidade | P2 | Implementada (v0.2.0) |
| [0007](changes/0007-guias-completos-dossie-visual-editor/spec.md) | Todos os Guias SPED com atualização, Dossiê visual/PDF, atalhos do editor e nova identidade | P1 | Implementada (v0.2.1) |
| [0008](changes/0008-identidade-fluxos-dossie-banco/spec.md) | Nova identidade, splash, várias guias de fluxo, Dossiê configurável e banco SQLite | P1 | Implementada (v0.2.2) |
| [0009](changes/0009-ferramentas-genericas/spec.md) | Ferramentas genéricas (Fórmula, Selecionar colunas, Ordenar, Ranking, Limpeza), Filtro E/OU, Agregação configurável e barra Ferramentas | P1 | Implementada (v0.2.3); streaming pendente |
| 0010 | Modularização: nós como plugins + features no frontend | P2 | Nós como plugins entregues na [0016](changes/0016-habilitadores/spec.md); frontend pendente |
| 0011 | Desempenho do parser SPED (split vetorizado; RNF-001 da 0002) | P2 | A propor |
| 0012 | eSocial e leitura de arquivos da EFD-Reinf/e-Financeira (XML) no Explorador | P2 | A propor |
| 0013 | Conectores de bancos de servidor (SQL Server, PostgreSQL...) — depende de decisão de driver/autenticação | P2 | A propor |
| [0014](changes/0014-guia-reforma-tributaria/spec.md) | Aba "Reforma Tributária" nos Guias SPED (CBS, IBS, IS, linha do tempo e 2027) | P2 | Implementada (arquivos da v0.2.3 atualizados) |
| [0015](changes/0015-conferencia-honesta/spec.md) | Conferência honesta (dados insuficientes, vigência aplicada, fonte obrigatória), CSV seguro, tabela com aviso de amostra e CNPJ alfanumérico | **P0** | Implementada (v0.2.4) |
| [0016](changes/0016-habilitadores/spec.md) | Formato do fluxo versionado com migração, etapas como plugins, portas nomeadas, Unir tabelas, manifesto de execução e benchmark | P1 | Implementada (v0.2.5) |
| [0017](changes/0017-raio-x-do-imposto/proposal.md) | Raio-X do imposto: visão "Dinheiro" em Sankey ao lado do canvas, subiu-viu com perguntas didáticas, link para a regra na versão do cálculo, como está/como deveria ser/comparar e abas Guias SPED × Regras tributárias | P1 | Implementada (0.3, não lançada); teste com usuários pendente |

O backlog priorizado, o roadmap por versão e o estado atual ficam em [`backlog.md`](backlog.md); a
visão de produto, em [`PRODUCT_SPECIFICATION.md`](../PRODUCT_SPECIFICATION.md).

O CI/CD com gates de qualidade e auditoria de dependências foi entregue junto com a 0001 (v0.1.1) e
enxugado na v0.2.0.
