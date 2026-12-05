<p align="center">
  <img src="logo_grande.png" alt="Fiscow — Tax Analytics visual, auditável e 100% determinístico" width="460" />
</p>

<p align="center">
  <strong>Estúdio desktop open source (MIT) de Tax Analytics brasileiro: 100% local, determinístico, sem IA embarcada, com Data Lake em Parquet, trilha de auditoria e Dossiê Executivo.</strong>
</p>

<p align="center">
  <a href="https://github.com/beckz-aguiar/fiscow/releases/latest"><strong>⬇️ Baixar para Windows</strong></a>
  ·
  <a href="docs/guia-do-usuario.md"><strong>📘 Guia do Usuário</strong></a>
  ·
  <a href="CHANGELOG.md">Novidades</a>
</p>

---

## Download

Na página de [**Releases**](https://github.com/beckz-aguiar/fiscow/releases) cada versão traz:

| Arquivo | Descrição |
|---|---|
| `Fiscow-<versão>-setup.exe` | **Instalador** recomendado (PT-BR, por usuário, sem precisar de administrador) |
| `Fiscow-<versão>-portable.zip` | **Portátil**: extraia e execute `Fiscow.exe` |
| `Fiscow-<versão>-guia-do-usuario.pdf` / `.html` | **Guia do Usuário** (também incluso dentro do app) |
| `SHA256SUMS.txt` | Checksums para conferir a integridade |

Requisitos: Windows 10/11 64 bits com Microsoft Edge WebView2 (já incluso no Windows 11).

---

## O que é o Fiscow?

O **Fiscow** é um aplicativo desktop visual para construir, executar, compartilhar e documentar trilhas de revisão tributária no Brasil. Todas as transformações usam álgebra relacional e SQL puro sobre **Polars** e **DuckDB**, garantindo reprodutibilidade absoluta e rastreabilidade linha a linha. Nada de IA, rede ou aleatoriedade no caminho de cálculo.

### Principais recursos (v0.3.7)

- **Estúdio visual com Ferramentas:** monte o fluxo ligando ferramentas no canvas. A barra **Ferramentas** organiza tudo por categoria (recolhíveis), com busca ("Buscar ferramenta...") e dicas ao passar o mouse.
  - **Entrada de dados:** *Notas fiscais (XML)* com **check-up de integridade** automático (duplicidades, canceladas/denegadas, divergência entre cabeçalho e itens, lacunas de numeração); *Arquivo SPED* (EFD ICMS/IPI e EFD-Contribuições, reconhecidos sozinhos), que entrega a tabela de um registro; *Banco de dados* (**SQLite**, somente leitura).
  - **Preparação:** *Unir tabelas* (junta duas ou mais tabelas pelo nome das colunas), *Selecionar colunas* (manter, remover, reordenar, renomear e trocar tipo sem perder valores) e *Limpeza de dados* (espaços, maiúsculas, substituições, vazios, linhas vazias e duplicadas; o que sai vai para os Excluídos com o motivo).
  - **Organização:** *Filtro* auditável, com condições **E/OU** e operadores conforme o tipo da coluna; *Ordenar* por vários critérios.
  - **Fórmulas:** *Fórmula* no estilo de planilha em português (`SE([v_prod] > 1000; "Alto"; "Normal")`), com analisador próprio, sem `eval`; *Consulta SQL* DuckDB somente leitura (em sandbox).
  - **Análise:** *Agregação* com agrupamento livre e cálculos configuráveis (soma, contagem, média, mínimo, máximo) ou os totais padrão das notas; *Ranking* geral ou por grupo, com o tratamento de empates à escolha.
  - **Conferência fiscal:** *Conferir impostos* com pacotes declarativos e editáveis ([`rules_packs/`](rules_packs/)) de ICMS (interestadual e interno dos 27 estados), IPI, ICMS-ST, FCP, PIS, COFINS e ISS, cada regra com dispositivo legal, vigência e fonte; a tela **O que o Fiscow confere** mostra o nível de cada conferência. A vigência é aplicada pela data do documento, e dado ausente não vira zero: o item sai como **Dados insuficientes**, fora dos totais.
  - **Saída e relatórios:** *Tabela tratada* no Data Lake (com a rota de tratamento), *Planilha CSV* pronta para o Excel em português e *Dossiê*.
  - **Configuração padronizada:** cada ferramenta mostra as colunas reais que chegam a ela, edita num rascunho com **Aplicar/Cancelar**, valida antes de gravar sem perder a configuração válida e exibe o selo **Configurar** quando falta algo.
- **Vários fluxos em guias:** abra quantos fluxos quiser no Estúdio; cada guia guarda o próprio grafo, resultados, Dossiê e desfazer. Atalhos de teclado (Ctrl+Z/Y, Ctrl+C/X/V, Ctrl+D, Ctrl+S, Delete).
- **Raio-X do imposto (visão Dinheiro):** arraste as notas e veja, num diagrama de Sankey, para onde vai cada real: mercadoria, impostos por dentro e por fora, a regra aplicada em cada um (na versão usada no cálculo) e se a cobrança está conforme, a mais ou a menos. Até duas perguntas didáticas na primeira vez por empresa; "Como deveria ser" mostra o gráfico corrigido pela regra; zoom com Ctrl + roda do mouse. Aceita notas (XML), arquivos do SPED (TXT) ou os dois; com os dois, a **Conciliação XML × SPED** mostra notas não escrituradas, escrituradas com outros valores ou com outra situação, campo a campo e item a item.
- **Cadastros SPED consolidados:** junte o bloco 0 de vários arquivos SPED (EFD ICMS/IPI e EFD-Contribuições, vários meses e estabelecimentos) numa base local: estabelecimentos, participantes e produtos ao longo das competências, os meses que faltam, o histórico de cada cadastro, as mudanças que pesam no imposto (NCM, tipo do item, CEST...) e as divergências entre as escriturações, com exportação CSV e envio ao **Data Lake** (tabelas Parquet com rota de tratamento e consultas SQL prontas).
- **Manifesto da execução:** cada análise registra o SHA-256 de cada arquivo lido, a versão e o hash de cada pacote de regras, o fluxo e a versão do Fiscow (Menu → Baixar manifesto da execução). Fluxos salvos têm versão do formato e são atualizados ao abrir.
- **Trilha de auditoria:** nada é apagado em silêncio. Cada etapa grava **Resultantes** e **Excluídos** (com `motivo_exclusao`), o funil mostra quanto seguiu e por quê, e o painel **Entender esta linha** mostra de onde o registro veio e como o imposto foi calculado.
- **Explorador SPED:** abre arquivos da EFD ICMS/IPI, EFD-Contribuições, ECD e ECF com mapa do arquivo, árvore pai → filho, ficha do registro, busca e validações estruturais.
- **Guias SPED (consulta didática):**
  - As seis escriturações (EFD ICMS/IPI, EFD-Contribuições, ECD, ECF, EFD-Reinf e e-Financeira) explicadas a partir dos guias e manuais oficiais: registros e campos, regras de validação editáveis, alíquotas usadas em "Conferir impostos" e versões com atualização pelo Portal SPED (só por ação do usuário, só gov.br).
  - **Reforma Tributária:** o IVA dual (CBS e IBS), o Imposto Seletivo, as novas siglas (RTC, CGIBS, CST IBS/CBS, cClassTrib, split payment...), a linha do tempo de 2026 a 2033, o que muda a partir de 2027 nas notas fiscais e no SPED e o que ainda está em definição. Cada item traz a base legal (EC 132/2023, LC 214/2025, LC 227/2026), a situação ("Em vigor", "Previsto em lei" ou "Pendente") e a data de revisão. É só consulta: nada entra no caminho de cálculo. O conteúdo fica em [`frontend/src/content/reforma.ts`](frontend/src/content/reforma.ts).
- **Dossiê Executivo:** relatório em **HTML**, **Markdown** e **PDF** (gerado localmente) com indicadores visuais, memória de cálculo, rota de tratamento, tabelas tratadas, glossário e oportunidades; você escolhe quais das 11 seções entram.
- **Data Lake local ou compartilhado (Parquet + consultas SQL):** publique qualquer resultado em `tables/*.parquet` com a rota de tratamento ao lado, salve consultas em `queries/*.query.json` e aponte a **Pasta do Lake** para uma pasta da equipe (rede, OneDrive ou SharePoint).
- **Perfil fiscal da empresa:** pré-preenchido a partir dos XMLs (razão social, CNPJ, UF, operações interestaduais, exportação, ICMS-ST, sugestão de ramo) e complementado pelo auditor; cruzado com o catálogo [`rules_packs/oportunidades_fiscais_setoriais.yaml`](rules_packs/oportunidades_fiscais_setoriais.yaml) para sugerir oportunidades no Dossiê.
- **Visual Grafite e lima** (claro e escuro), com a paleta Clássica disponível em Menu → Aparência; o verde fica reservado para "conforme".
- **Interface didática e técnica ao mesmo tempo:** nomes simples e uma frase explicando o resultado de cada etapa, sempre com o código oficial ao lado (nome do campo na NF-e e no SPED, linha original do arquivo, detalhe técnico de cada ferramenta), glossário integrado com fontes, trilhas prontas e a **Vaquinha Guia** com ajuda navegável e busca (sem IA).
- **Privacidade e segurança:** roda **só no seu computador**; CPF mascarado nas saídas (LGPD), "Apagar dados desta análise", retenção automática de 30 dias, API local com token de sessão, XML via `defusedxml` e SQL do usuário em sandbox do DuckDB.
- **Aplicativo desktop nativo para Windows (portátil e instalável):** janela via `pywebview` (Edge WebView2, sem navegador nem console), tela de inicialização, temas **Claro** e **Escuro** (também no Dossiê) e diálogos nativos do Windows.

---

## Arquitetura

```text
┌──────────────────────────────────────────────────────────────────────┐
│           Janela Desktop Nativa (pywebview / Edge WebView2)          │
│  ┌────────┐  ┌──────────────────────────┐  ┌──────────────────────┐  │
│  │Ferram. │  │ Canvas React Flow        │  │ Configuração da      │  │
│  │por cat.│  │ (ferramentas +           │  │ ferramenta: colunas, │  │
│  │+ busca │  │  guias de fluxo)         │  │ parâmetros, Aplicar/ │  │
│  │        │  ├──────────────────────────┤  │ Cancelar, validação  │  │
│  │        │  │ Tabela Interativa        │  └──────────────────────┘  │
│  │        │  │ (Resize · Sort · Busca)  │  [Data Lake] [Perfil Emp.] │
│  └────────┘  └──────────────────────────┘                            │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │ HTTP Local (127.0.0.1:47615) + DesktopApi
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│                Engine DAG Determinística (Python 3.11+)              │
│   XMLs NF-e ──► [Polars Parser + Data Quality]                       │
│                        │ (Arrow Zero-Copy)                           │
│                        ▼                                             │
│   [DuckDB Sessão Local (%LOCALAPPDATA%\Fiscow\runs)]                 │
│     ├── node_<id>__approved  (Registros válidos)                     │
│     └── node_<id>__excluded  (Trilha + motivo_exclusao)              │
│                        │                                             │
│   [Data Lake Parquet (tables/*.parquet + queries/*.query.json)]      │
│   [YAML Regras & Oportunidades] ──► [Dossiê Executivo HTML / MD]     │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Estrutura do Projeto

```text
fiscow/
├── README.md · CHANGELOG.md · SECURITY.md · LICENSE
├── AGENTS.md / CLAUDE.md                       # Instruções para contribuidores e agentes de IA
├── brand.config.json                           # Identidade visual e Design Tokens (desenvolvedor)
├── logo_grande.png / logo_pequeno.png          # Artes oficiais da marca (só lidas pelo build)
├── vaquinha_sentada.png / vaquinha_ajudando.png # Estados da Vaquinha Guia
├── .github/workflows/                          # ci.yml (verificações) e release.yml (build e release)
├── specs/                                      # Spec-Driven Development
│   ├── constitution.md                         # Princípios inegociáveis
│   ├── README.md                               # Processo e índice das mudanças
│   ├── templates/                              # proposal, spec, plan e tasks
│   ├── backlog.md                              # Backlog, roadmap por versão e estado atual
│   ├── capabilities/                           # Capacidades consolidadas
│   ├── adr/                                    # Decisões de arquitetura (registro de etapas, manifesto)
│   └── changes/                                # Uma pasta por mudança (0001 … 0016)
├── PRODUCT_SPECIFICATION.md                    # Visão de produto (referência do backlog)
├── scripts/                                    # Benchmark com dados sintéticos
├── docs/
│   ├── guia-do-usuario.md                      # Guia do Usuário (vira HTML e PDF no build)
│   ├── img/                                    # Capturas de tela do Guia
│   └── releases/                               # Notas de cada versão
├── rules_packs/                                # Regras declarativas (YAML) com dispositivo legal e vigência
│   ├── exemplo_revisao_icms.yaml · icms_interestadual.yaml
│   ├── pis_*.yaml · cofins_*.yaml              # PIS e COFINS (cumulativo e não cumulativo)
│   ├── sped_c170_icms_consistencia.yaml · validacoes_fiscow.yaml
│   ├── oportunidades_fiscais_setoriais.yaml    # Oportunidades por perfil empresarial
│   └── guias/                                  # Guias SPED extraídos dos documentos oficiais (6 escriturações)
├── layouts/                                    # Leiautes declarativos do SPED (EFD ICMS/IPI e EFD-Contribuições)
├── packaging/                                  # Empacotamento Windows e ferramentas de documentação
│   ├── build.py                                # Gera Fiscow.exe, .zip portátil, setup.exe, Guia e checksums
│   ├── installer.iss                           # Instalador Windows em PT-BR (por usuário)
│   ├── launcher.py                             # Entrypoint desktop sem console
│   ├── make_icon.py                            # Deriva ícone, .ico e imagens do instalador das artes
│   ├── build_guide.py                          # Guia do Usuário em HTML e PDF
│   ├── capture_guide_screenshots.py · annotate_screenshot.py  # Capturas do Guia
│   ├── extract_guia_sped.py                    # Extração dos Guias Práticos oficiais
│   └── make_sped_example.py                    # Arquivo SPED de exemplo (fictício)
├── backend/
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py                             # API FastAPI + serviço do frontend compilado
│   │   ├── desktop.py · desktop_splash.py      # Janela nativa pywebview, tela de inicialização e diálogos
│   │   ├── config.py · security.py             # Caminhos e proteções da API local (Host/Origin, token)
│   │   ├── domain/                             # Contratos Pydantic v2 e migrações do formato do fluxo
│   │   ├── engine/
│   │   │   ├── dag.py · executor.py · store.py # Validação do grafo, execução e DuckDB da execução
│   │   │   ├── nodes/                          # Etapas como plugins (entradas, transformação, fiscal, saída)
│   │   │   ├── conferencia.py · manifest.py    # Conferência de impostos e manifesto de execução
│   │   │   ├── tools/                          # Ferramentas genéricas: Fórmula, Selecionar colunas, Ordenar,
│   │   │   │                                   #   Ranking, Limpeza, validação do Filtro/Agregação e esquema de entrada
│   │   │   ├── sql_sandbox.py                  # SQL do usuário em sandbox do DuckDB
│   │   │   ├── datalake.py · route.py · lineage.py  # Data Lake Parquet, rota de tratamento e "De onde veio?"
│   │   │   ├── sped_explorer.py                # Explorador SPED
│   │   │   └── privacy.py · retention.py       # LGPD (máscara de CPF) e retenção de 30 dias
│   │   ├── parsers/                            # NF-e XML (defusedxml), SPED (EFD) e SQLite somente leitura
│   │   ├── rules/                              # Pacotes YAML, Guias SPED, atualização e oportunidades
│   │   ├── guias_extract/                      # Extração dos guias e manuais oficiais (PDF)
│   │   ├── reporting/                          # Dossiê HTML/MD/PDF, gráficos, seções e glossário
│   │   └── api/                                # Rotas REST (fluxos, ferramentas, SPED, Guias)
│   └── tests/
│       ├── fixtures/nfe/ · fixtures/sped/      # Dados sintéticos e didáticos (nunca dados reais)
│       ├── security/                           # Sandbox SQL, guarda da API, privacidade
│       └── test_*.py                           # Engine, ferramentas, API, SPED, Guias, Dossiê, banco...
└── frontend/
    ├── package.json
    ├── public/brand/                           # Ícone, wordmark e Vaquinha derivados das artes
    └── src/
        ├── App.tsx                             # Estúdio: canvas, guias de fluxo, execução
        ├── theme/                              # ThemeProvider (CSS Variables, Claro / Escuro)
        ├── components/
        │   ├── Canvas/                         # React Flow, nós compactos, MiniMap e barra Ferramentas
        │   ├── Inspector/                      # Painel de configuração redimensionável + Tabela Interativa
        │   ├── DataLake/                       # Estúdio Data Lake Parquet + consultas compartilháveis
        │   ├── CompanyProfile/                 # Perfil fiscal da empresa (auto-detecção)
        │   ├── CowGuide/                       # Vaquinha Guia navegável
        │   ├── DossierModal/                   # Prévia e salvamento do Dossiê HTML/MD/PDF
        │   └── Glossary/                       # Termos com explicação ao passar o mouse
        ├── features/
        │   ├── tools/                          # Catálogo de ferramentas, painel padrão (Aplicar/Cancelar) e painéis
        │   ├── guias/                          # Guias SPED, incluindo a aba Reforma Tributária
        │   ├── sped/                           # Explorador SPED (mapa, árvore, ficha)
        │   ├── flows/ · editor/                # Guias de fluxo; desfazer/refazer e área de transferência
        │   ├── insight/ · funnel/ · lake/      # "Entender esta linha", funil e rota de tratamento
        │   ├── database/ · dossier/            # Origem banco SQLite; escolha das seções do Dossiê
        │   └── input/ · onboarding/ · privacy/  # caixa Input, trilhas prontas, selo de privacidade
        ├── content/                            # Textos didáticos: rótulos, narrativas, glossário, trilhas e reforma.ts
        ├── services/                           # Cliente tipado da API FastAPI
        └── types/                              # Contratos espelhados do backend
```

---

## Como Rodar em Desenvolvimento

### Pré-requisitos
- **Python 3.11+**
- **Node.js 20+** (com `npm`)

### 1. Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev,desktop]"
uvicorn app.main:app --reload --port 8000
```

Validação de qualidade:
```powershell
pytest -v
ruff check app tests
mypy app
```

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```

Os tipos TypeScript do contrato com o backend são **gerados do OpenAPI** (não edite
`src/types/api.gen.ts`). Depois de mudar um modelo ou rota da API:
```powershell
cd backend; .\.venv\Scripts\python.exe ..\scripts\export_openapi.py   # atualiza frontend/openapi.json
cd ..\frontend; npm run gen:types                                      # regenera src/types/api.gen.ts
```
O CI falha se algum dos dois estiver defasado.

Ou para abrir em **janela desktop nativa** localmente após `npm run build` em `frontend/`:
```powershell
.\backend\.venv\Scripts\python.exe packaging\launcher.py
```

---

## Gerar Distribuições Windows (Portable e Instalável)

```powershell
cd frontend
npm run build
cd ..
.\backend\.venv\Scripts\python.exe packaging\build.py
```

Artefatos gerados em `dist/`:
- `dist/Fiscow/Fiscow.exe` — Pasta executável pronta para uso direto
- `dist/Fiscow-<versão>-portable.zip` — Versão **Portable** compactada
- `dist/Fiscow-<versão>-setup.exe` — **Instalador Windows** (Inno Setup 6 em PT-BR, instalação por usuário em `%LOCALAPPDATA%\Programs\Fiscow`, sem exigir privilégios de administrador)
- `dist/Fiscow-<versão>-guia-do-usuario.pdf` / `.html` — **Guia do Usuário** gerado de [`docs/guia-do-usuario.md`](docs/guia-do-usuario.md) (só o guia: `python packaging/build_guide.py`)
- `dist/SHA256SUMS.txt` — Checksums de todos os artefatos

### Publicar uma nova versão

1. Atualize `APP_VERSION` em `packaging/build.py` (e as versões em `backend/pyproject.toml`, `frontend/package.json` e `installer.iss`).
2. Escreva as notas em `docs/releases/vX.Y.Z.md` e atualize o [`CHANGELOG.md`](CHANGELOG.md).
3. Crie e envie a tag: `git tag vX.Y.Z && git push origin vX.Y.Z`.
4. O workflow [`release.yml`](.github/workflows/release.yml) testa, empacota e publica Instalador, Portátil, Guia e checksums na página de Releases. Tags com `-beta`, `-rc` ou `-alpha` são marcadas como pré-lançamento.

---

## Personalização de Marca (White-Label para Desenvolvedores)

A identidade visual é configurada exclusivamente no código-fonte pelo desenvolvedor (sem painel de edição de marca na interface do usuário):
- Edite [`brand.config.json`](brand.config.json) (nome, subtítulo e tokens semânticos de marca e auditoria para os modos escuro grafite e claro);
- Substitua `logo_grande.png` e `logo_pequeno.png` e execute `packaging/make_icon.py` (ou `packaging/build.py`) para regerar os ativos transparentes, o `.ico` e as imagens do instalador;
- Todos os componentes React e o Dossiê HTML consomem exclusivamente **CSS Variables** (`--brand-*` e `--status-*`), sem cores hexadecimais hardcoded.

---

## Licença

Distribuído sob a licença **MIT**. Consulte [`LICENSE`](LICENSE).
