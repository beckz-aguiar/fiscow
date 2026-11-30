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

### Principais recursos (v0.2.3)

- **Estúdio visual com Ferramentas:** monte o fluxo ligando ferramentas no canvas. A barra **Ferramentas** organiza tudo por categoria (recolhíveis), com busca ("Buscar ferramenta...") e dicas ao passar o mouse.
  - **Entrada de dados:** *Notas fiscais (XML)* com **check-up de integridade** automático (duplicidades, canceladas/denegadas, divergência entre cabeçalho e itens, lacunas de numeração); *Arquivo SPED* (EFD ICMS/IPI e EFD-Contribuições, reconhecidos sozinhos), que entrega a tabela de um registro; *Banco de dados* (**SQLite**, somente leitura).
  - **Preparação:** *Selecionar colunas* (manter, remover, reordenar, renomear e trocar tipo sem perder valores) e *Limpeza de dados* (espaços, maiúsculas, substituições, vazios, linhas vazias e duplicadas; o que sai vai para os Excluídos com o motivo).
  - **Organização:** *Filtro* auditável, com condições **E/OU** e operadores conforme o tipo da coluna; *Ordenar* por vários critérios.
  - **Fórmulas:** *Fórmula* no estilo de planilha em português (`SE([v_prod] > 1000; "Alto"; "Normal")`), com analisador próprio, sem `eval`; *Consulta SQL* DuckDB somente leitura (modo Especialista, em sandbox).
  - **Análise:** *Agregação* com agrupamento livre e cálculos configuráveis (soma, contagem, média, mínimo, máximo) ou os totais padrão das notas; *Ranking* geral ou por grupo, com o tratamento de empates à escolha.
  - **Conferência fiscal:** *Conferir impostos* com pacotes declarativos e editáveis ([`rules_packs/`](rules_packs/)) de ICMS, PIS e COFINS, cada regra com dispositivo legal, vigência e fonte.
  - **Saída e relatórios:** *Tabela tratada* no Data Lake (com a rota de tratamento), *Planilha CSV* pronta para o Excel em português e *Dossiê*.
  - **Configuração padronizada:** cada ferramenta mostra as colunas reais que chegam a ela, edita num rascunho com **Aplicar/Cancelar**, valida antes de gravar sem perder a configuração válida e exibe o selo **Configurar** quando falta algo.
- **Vários fluxos em guias:** abra quantos fluxos quiser no Estúdio; cada guia guarda o próprio grafo, resultados, Dossiê e desfazer. Atalhos de teclado (Ctrl+Z/Y, Ctrl+C/X/V, Ctrl+D, Ctrl+S, Delete).
- **Trilha de auditoria:** nada é apagado em silêncio. Cada etapa grava **Resultantes** e **Excluídos** (com `motivo_exclusao`), o funil mostra quanto seguiu e por quê, e o painel **Entender esta linha** mostra de onde o registro veio e como o imposto foi calculado.
- **Explorador SPED:** abre arquivos da EFD ICMS/IPI, EFD-Contribuições, ECD e ECF com mapa do arquivo, árvore pai → filho, ficha do registro, busca e validações estruturais.
- **Guias SPED (consulta didática):**
  - As seis escriturações (EFD ICMS/IPI, EFD-Contribuições, ECD, ECF, EFD-Reinf e e-Financeira) explicadas a partir dos guias e manuais oficiais: registros e campos, regras de validação editáveis, alíquotas usadas em "Conferir impostos" e versões com atualização pelo Portal SPED (só por ação do usuário, só gov.br).
  - **Reforma Tributária:** o IVA dual (CBS e IBS), o Imposto Seletivo, as novas siglas (RTC, CGIBS, CST IBS/CBS, cClassTrib, split payment...), a linha do tempo de 2026 a 2033, o que muda a partir de 2027 nas notas fiscais e no SPED e o que ainda está em definição. Cada item traz a base legal (EC 132/2023, LC 214/2025, LC 227/2026), a situação ("Em vigor", "Previsto em lei" ou "Pendente") e a data de revisão. É só consulta: nada entra no caminho de cálculo. O conteúdo fica em [`frontend/src/content/reforma.ts`](frontend/src/content/reforma.ts).
- **Dossiê Executivo:** relatório em **HTML**, **Markdown** e **PDF** (gerado localmente) com indicadores visuais, memória de cálculo, rota de tratamento, tabelas tratadas, glossário e oportunidades; você escolhe quais das 11 seções entram.
- **Data Lake local ou compartilhado (Parquet + consultas SQL):** publique qualquer resultado em `tables/*.parquet` com a rota de tratamento ao lado, salve consultas em `queries/*.query.json` e aponte a **Pasta do Lake** para uma pasta da equipe (rede, OneDrive ou SharePoint).
- **Perfil fiscal da empresa:** pré-preenchido a partir dos XMLs (razão social, CNPJ, UF, operações interestaduais, exportação, ICMS-ST, sugestão de ramo) e complementado pelo auditor; cruzado com o catálogo [`rules_packs/oportunidades_fiscais_setoriais.yaml`](rules_packs/oportunidades_fiscais_setoriais.yaml) para sugerir oportunidades no Dossiê.
- **Interface em duas camadas:** modo **Essencial** (linguagem simples, frase explicando o resultado de cada etapa) e modo **Especialista** (códigos, nomes oficiais dos campos e Consulta SQL), glossário integrado com fontes, trilhas prontas e a **Vaquinha Guia** com ajuda navegável e busca (sem IA).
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
├── README.md
├── LICENSE
├── brand.config.json                           # Identidade visual e Design Tokens (desenvolvedor)
├── logo_grande.png / logo_pequeno.png          # Ativos oficiais da marca
├── rules_packs/
│   ├── exemplo_revisao_icms.yaml               # Regras declarativas de conferência de ICMS
│   └── oportunidades_fiscais_setoriais.yaml    # Guia público de oportunidades por perfil empresarial
├── packaging/                                  # Empacotamento Windows (Portable + Inno Setup 6)
│   ├── build.py                                # Gera Fiscow.exe, .zip portable e setup.exe
│   ├── installer.iss                           # Instalador Windows em PT-BR (por usuário)
│   ├── launcher.py                             # Entrypoint desktop sem console
│   └── make_icon.py                            # Gera logos transparentes, .ico e telas do wizard
├── backend/
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py                             # API FastAPI + serviço do frontend compilado
│   │   ├── desktop.py                          # Janela nativa pywebview + diálogos do Windows
│   │   ├── domain/                             # Contratos Pydantic v2
│   │   ├── engine/                             # Validador DAG, DuckDB Store, Executor e Data Lake Parquet
│   │   ├── parsers/                            # Parser XML NF-e + Data Quality + base SPED TXT
│   │   ├── rules/                              # Carregador YAML + motor de oportunidades e detecção de perfil
│   │   ├── reporting/                          # Gerador do Dossiê Executivo (HTML/MD)
│   │   └── api/                                # Rotas REST
│   └── tests/
│       ├── fixtures/nfe/                       # 5 XMLs sintéticos didáticos
│       ├── test_engine.py
│       └── test_api.py
└── frontend/
    ├── package.json
    └── src/
        ├── theme/                              # ThemeProvider (CSS Variables + Modo Escuro Grafite / Claro)
        ├── components/
        │   ├── Canvas/                         # React Flow, nós compactos, MiniMap e barra Ferramentas
        │   ├── Inspector/                      # Configurador redimensionável + Tabela Interativa (filtros por coluna)
        │   ├── DataLake/                       # Estúdio Data Lake Parquet + Queries compartilháveis
        │   ├── CompanyProfile/                 # Perfil fiscal da empresa (ícones por ramo + auto-detecção)
        │   ├── CowGuide/                       # Vaquinha Guia navegável (habilitável/desabilitável)
        │   └── DossierModal/                   # Prévia larga e salvamento nativo do Dossiê HTML/MD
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
