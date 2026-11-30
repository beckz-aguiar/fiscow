# Constituição do Fiscow

> **Versão 1.1.0** · Ratificada em 2026-11-29 · Emenda 1.0.1 (PATCH): local do glossário ·
> Emenda 1.1.0 (MINOR, 2026-11-30): download de documentos públicos oficiais (Art. II §7)
>
> Este documento reúne os princípios **inegociáveis** do Fiscow. Toda spec, plano, tarefa, PR e
> revisão de código é avaliada contra ele (o *Constitution Check*). Quando houver conflito entre
> este documento e qualquer outro artefato, **vale a Constituição**. Ela só muda pelo processo de
> emenda descrito no Artigo IX.

O Fiscow trata dados fiscais de empresas, e esses dados podem conter **dados pessoais**: CPF de
emitente ou destinatário, nomes e endereços. Um erro de cálculo pode virar autuação ou crédito
indevido, e um vazamento pode virar incidente LGPD. Por isso os artigos abaixo priorizam, nesta
ordem: **correção → segurança/privacidade → rastreabilidade → clareza → conveniência**.

---

## Artigo I — Determinismo e reprodutibilidade

1. A engine de cálculo é **100% determinística**: a mesma entrada (arquivos + grafo + versão dos
   pacotes de regras + versão do Fiscow) produz **sempre a mesma saída**, byte a byte nos dados
   tabulares.
2. **Não há IA, heurística probabilística nem chamada de rede no caminho de cálculo.** Recursos de
   ajuda (Vaquinha Guia, glossário) são conteúdo estático e versionado.
3. Toda execução gera um **manifesto de execução** com: hash SHA-256 de cada arquivo de entrada,
   versão do Fiscow, `pack_id@versao` de cada pacote aplicado, grafo serializado e timestamp.
4. Ordenações são sempre explícitas (`ORDER BY` / `sort`) antes de exportar ou comparar, nunca
   dependentes da ordem do sistema de arquivos ou de hash.
5. Valores monetários usam tipo decimal de precisão fixa (`DECIMAL(18,2)` no DuckDB, `pl.Decimal`
   no Polars) e arredondamento documentado. `float` só pode ser usado para percentuais de exibição.

## Artigo II — Local-first e privacidade (LGPD)

1. **Os dados fiscais nunca saem da máquina sem uma ação explícita do usuário** (exportar, publicar
   no Data Lake ou salvar o Dossiê). Não existe telemetria, analytics nem envio automático de falhas.
2. **Minimização:** o parser só extrai os campos necessários às trilhas. Novos campos que contenham
   dados pessoais exigem justificativa na spec (seção *Privacidade*).
3. **CPF é tratado como dado pessoal:** nunca fica misturado em colunas de CNPJ. Usamos a coluna
   `documento_*` com o tipo `tipo_documento_* ∈ {CNPJ, CPF}`. Por padrão ele aparece mascarado na UI,
   no Dossiê e nos exports (`***.456.789-**`), e só aparece por inteiro se o usuário ativar a opção.
4. **Retenção:** execuções (`runs/`) e lotes enviados (`uploads/`) têm política de limpeza
   configurável (padrão de 30 dias) e um botão "Apagar dados desta análise".
5. Logs **nunca** registram conteúdo de documentos fiscais, chaves de acesso completas ou documentos
   pessoais, apenas identificadores técnicos (`run_id`, `node_id`, contagens).
6. O Dossiê e os exports trazem um rodapé com a base legal do tratamento e com o aviso de que o
   documento contém dados fiscais confidenciais.
7. **Download de documentos públicos oficiais** (ex.: Guias Práticos e Manuais do Portal SPED) só
   acontece por **ação explícita do usuário** (botão "Verificar atualizações"/"Atualizar"), de uma
   lista fixa de domínios oficiais, somente por HTTPS, **sem enviar nenhum dado do usuário** além do
   pedido do documento. O conteúdo baixado é validado antes do uso, gravado à parte do que vem com o
   Fiscow (sempre restaurável) e nunca é lido no caminho de cálculo durante a execução de um fluxo:
   as regras extraídas entram na execução seguinte como qualquer pacote de regras versionado.

## Artigo III — Segurança por padrão

Referência normativa: **OWASP ASVS 5.0, nível 2** (nos capítulos aplicáveis a uma aplicação
desktop com API local) e os guias de requisitos mínimos do PPSI/gov.br.

1. **Todo arquivo é entrada não confiável:** XML, SPED TXT, YAML, `.query.json`, Parquet e uploads.
   - XML só é lido via `defusedxml`, nunca `xml.etree` direto.
   - YAML só é lido com `yaml.safe_load`, e o resultado é validado por modelo Pydantic.
   - Há limites de tamanho por arquivo e por lote, e o processamento é feito em streaming quando possível.
2. **SQL de usuário roda em sandbox imposta pelo próprio DuckDB**, e não apenas por regex:
   `enable_external_access=false`, `allowed_directories` restrito à sessão/Lake,
   `autoload_known_extensions=false`, `autoinstall_known_extensions=false` e
   `lock_configuration=true`. A regex existente fica como camada extra de UX, nunca como única
   barreira. Também há limite de linhas, de memória e de tempo.
3. **A API local não é pública:** escuta apenas em `127.0.0.1`, valida o cabeçalho `Host`
   (proteção contra DNS rebinding), exige um **token de sessão** aleatório gerado a cada
   inicialização e injetado pelo shell desktop, e tem CORS restrito ao ambiente de desenvolvimento.
4. **Contenção de caminhos:** todo caminho vindo do cliente é resolvido e validado com
   `relative_to()` contra uma raiz permitida. Caminhos absolutos arbitrários só são aceitos quando
   vêm de um diálogo nativo do sistema operacional.
5. **Sem execução dinâmica:** é proibido usar `eval`, `exec`, `pickle` de dados externos, `subprocess`
   com `shell=True` ou interpolação de entrada do usuário em SQL. Identificadores passam por
   whitelist, e valores vão como parâmetros.
6. **Cadeia de suprimentos:** dependências ficam fixadas em lockfile (`uv.lock` / `package-lock.json`),
   rodamos `pip-audit` e `npm audit` no CI, o Dependabot fica ativo e licenças são verificadas
   (compatíveis com MIT). Builds de release são reproduzíveis e assinados quando possível.
7. **Segredos** nunca entram no repositório (`.env`, certificados A1, tokens). Certificados digitais,
   se suportados no futuro, ficam no repositório de certificados do Windows e nunca em arquivo.
8. Mensagens de erro para o usuário são claras e **não vazam** stack traces, caminhos internos ou SQL.

## Artigo IV — Arquitetura modular

1. **Regra de dependência (backend):** as dependências só apontam para dentro.

   ```text
   desktop  →  api  →  services (casos de uso)  →  engine / parsers / rules / reporting  →  domain
   ```

   - `domain/` contém contratos Pydantic e regras puras, **sem I/O** e sem imports de FastAPI, DuckDB ou Polars.
   - `parsers/`, `rules/` e `reporting/` não importam `api/`.
   - `api/` só traduz HTTP ↔ casos de uso e não contém regra de negócio.
2. **Nós do canvas são plugins:** cada tipo de nó é um módulo em `engine/nodes/<tipo>.py` que
   implementa um protocolo comum (`config_schema`, `execute`, `explain`) e se registra em um registry.
   Adicionar um nó **não pode** exigir editar um `if/elif` central.
3. **Parsers são plugins:** NF-e, EFD ICMS/IPI, EFD Contribuições, ECD e ECF implementam
   `BaseFiscalParser`. Os **leiautes oficiais** (registros, campos, níveis hierárquicos e versões)
   ficam em dados declarativos versionados (`layouts/*.yaml`), não em código.
4. **Conhecimento regulatório é dado, não código:** alíquotas, CFOPs, oportunidades e leiautes
   ficam em YAML com `versao`, `vigencia` e `fonte`.
5. **Frontend organizado por feature:** `src/features/<feature>/{components,hooks,api,types}`.
   `services/` é a única fronteira HTTP. Os tipos TypeScript são **gerados do OpenAPI**, e não
   espelhados à mão. Componentes acima de cerca de 300 linhas devem ser divididos.
6. **Limites de tamanho** (alertas de revisão, não leis): módulo Python com até ~400 linhas, função
   com até ~50 linhas e complexidade ciclomática de até 10 (`ruff C901`).

## Artigo V — Rastreabilidade legal e auditabilidade

1. Toda regra fiscal declara `dispositivo_legal`, `vigencia_inicio`, `vigencia_fim` e `fonte`
   (link oficial). Uma regra sem esses dados não é carregada.
2. **Nenhum registro some em silêncio:** todo descarte vai para a Trilha de Exclusões com
   `motivo_exclusao` e `regra_id`.
3. Toda linha derivada é rastreável até a origem: `arquivo`, `linha` (SPED) ou `chave_nfe` +
   `n_item` (NF-e), e até o nó que a produziu.
4. O Dossiê sempre mostra **o que foi feito, com que base legal, sobre quais arquivos (hashes) e com
   quais limitações**.
5. O Fiscow **apoia** a revisão tributária e **não substitui** o parecer de um profissional
   habilitado. A interface e o Dossiê dizem isso de forma explícita.

## Artigo VI — Qualidade e testes

1. **Test-first para regras fiscais e parsers:** a spec define os cenários (Dado/Quando/Então), que
   viram teste antes da implementação.
2. Pirâmide de testes:
   - **Unitários** para domain, regras e parsers (com fixtures sintéticas e anonimizadas, **nunca
     dados reais de clientes**);
   - **Golden files** para Dossiê e exports (a saída esperada fica versionada);
   - **Property-based** (`hypothesis`) para parsers, cobrindo entradas malformadas sem travar;
   - **Contrato da API** contra o OpenAPI;
   - **Frontend** com Vitest + Testing Library, e Playwright para os fluxos críticos.
3. **Gates do CI**, todos obrigatórios para merge: `ruff check`, `ruff format --check`,
   `mypy --strict`, `pytest` com cobertura ≥ 85% em `domain/engine/parsers/rules`, `tsc --noEmit`,
   `eslint`, `vitest`, `pip-audit` e `npm audit --audit-level=high`.
4. Commits seguem o Conventional Commits. Toda mudança relevante referencia sua spec
   (`specs/changes/NNNN-*`).

## Artigo VII — UX didática em dupla camada

1. **Duas audiências, uma verdade:** a interface atende o especialista (auditor/contador) e o leigo
   que quer aprender. A camada simples **explica** a técnica e não a esconde nem a contradiz.
2. **Todo termo técnico** (CFOP, CST, NCM, C170, ST, DIFAL, crédito...) tem uma definição em
   linguagem simples no **glossário central** (`frontend/src/content/glossario.json`), acessível com o mouse
   ou o foco, e com link para a fonte oficial.
3. **Divulgação progressiva:** primeiro o resumo em linguagem natural ("3 notas canceladas foram
   separadas"), depois o número e por fim o detalhe técnico (tabela, SQL, registro bruto).
4. **Visual antes de tabular** quando a estrutura importa: hierarquias (arquivos SPED), fluxos (DAG)
   e composição de valores (de onde vem o ICMS) ganham representação visual com a tabela ao lado.
5. **Acessibilidade WCAG 2.2 AA:** contraste, navegação por teclado, foco visível, `aria-*` e nada
   comunicado apenas por cor (os status usam ícone + texto + cor).
6. Toda a interface é em **pt-BR**, com textos centralizados (prontos para i18n), números no formato
   brasileiro e datas em `dd/mm/aaaa`.
7. **Estados vazios ensinam:** toda tela sem dados explica o que fazer em seguida e oferece um
   exemplo pronto para carregar.

## Artigo VIII — Simplicidade

1. Não adicionamos dependência, abstração ou configuração "para o futuro". Cada uma precisa de uma
   spec que a justifique.
2. Preferimos as bibliotecas que já estão na stack (Polars, DuckDB, Pydantic, React Flow, Tailwind)
   antes de introduzir novas.
3. Decisões arquiteturais relevantes viram um **ADR** em `specs/adr/NNNN-titulo.md`.

## Artigo IX — Governança e emendas

1. Uma emenda a esta Constituição é feita por PR dedicado que altera este arquivo, explica o motivo
   e incrementa a versão semântica (MAJOR quando remove ou relaxa um princípio, MINOR quando adiciona
   um princípio, PATCH quando só esclarece o texto).
2. Exceções pontuais são registradas na seção **Complexity Tracking** do `plan.md` da mudança, com
   justificativa e prazo para remoção.
3. Qualquer contribuidor humano ou agente de IA deve ler este arquivo antes de propor mudanças.
