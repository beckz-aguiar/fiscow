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

O **Fiscow** é um aplicativo desktop visual para construir, executar, compartilhar e documentar trilhas de revisão tributária no Brasil. Todas as transformações usam álgebra relacional e SQL puro sobre **Polars** e **DuckDB**, garantindo reprodutibilidade absoluta e rastreabilidade linha a linha.

### Principais Recursos (v0.1)

- **Estúdio Visual em Blocos (8 Caixas):**
  1. **Importar XML NF-e (`ingest_nfe_xml`):** Lê pastas locais ou arquivos `.xml` enviados por drag-and-drop e executa **Data Quality Fiscal** automático na entrada (duplicidades de chave, notas canceladas/denegadas, divergência entre cabeçalho e itens e lacunas de sequência numérica).
  2. **Filtro Auditável (`audit_filter`):** Construtor visual de condições que separa registros aprovados e grava os descartados na **Trilha de Exclusões** com `motivo_exclusao`.
  3. **Regra Fiscal YAML (`legal_rule_apply`):** Aplica pacotes declarativos versionados (`rules_packs/`) com vigência e fundamentação legal, calculando divergências item a item por chave NF-e.
  4. **Agrupar / Totalizar (`group_aggregate`):** Agrupa e soma valores fiscais por CFOP, UF, NCM, CST ou situação fiscal sem precisar escrever SQL.
  5. **Consulta SQL (`sql_transform`):** Transformação determinística em SQL DuckDB somente-leitura (`SELECT ... FROM input`) sobre os dados da caixa anterior.
  6. **Exportar CSV (`export_csv`):** Gera planilhas CSV (UTF-8 com BOM e separador `;` ou `,`) prontas para abrir no Excel em Português.
  7. **Dossiê Executivo (`dossier_export`):** Compila relatório minimalista, adaptável à tela e voltado ao usuário final/cliente em **HTML autocontido** e **Markdown**.
  8. **Anotação (`note`):** Bloco estilo nota no canvas para documentar premissas e observações da revisão.
- **Data Lake Local / Compartilhável (Apache Parquet + Queries SQL):**
  - Publique o resultado de qualquer caixa em `tables/*.parquet` com 1 clique.
  - Salve e compartilhe consultas SQL DuckDB somente-leitura em `queries/*.query.json` (ou exporte/importe arquivos `.query.json`).
  - Aponte a **Pasta do Lake** para uma pasta compartilhada da empresa (rede interna, OneDrive ou SharePoint) para que toda a equipe acesse as mesmas tabelas e queries.
- **Guias SPED (consulta didática):**
  - As seis escriturações (EFD ICMS/IPI, EFD-Contribuições, ECD, ECF, EFD-Reinf e e-Financeira) explicadas a partir dos guias e manuais oficiais: registros e campos, regras de validação editáveis, alíquotas usadas em "Conferir impostos" e versões com atualização pelo Portal SPED.
  - **Reforma Tributária:** o IVA dual (CBS e IBS), o Imposto Seletivo, as novas siglas (RTC, CGIBS, CST IBS/CBS, cClassTrib, split payment...), a linha do tempo de 2026 a 2033, o que muda a partir de 2027 nas notas fiscais e no SPED e o que ainda está em definição. Cada item traz a base legal (EC 132/2023, LC 214/2025, LC 227/2026), a situação ("Em vigor", "Previsto em lei" ou "Pendente") e a data de revisão. É só consulta: nada entra no caminho de cálculo. O conteúdo fica em [`frontend/src/content/reforma.ts`](frontend/src/content/reforma.ts).
- **Perfil Fiscal da Empresa Auditada (Híbrido: Auto-detecção + Revisão):**
  - Pré-preenche automaticamente dados objetivos a partir dos XMLs (Razão Social, CNPJ, UF, operações interestaduais, exportação, ICMS-ST e sugestão de ramo) e permite ao auditor complementar regime tributário e características internas (como consumo de **materiais intermediários**, energia elétrica industrial e frete sobre insumos).
  - Cruza o perfil com o catálogo público declarativo [`rules_packs/oportunidades_fiscais_setoriais.yaml`](rules_packs/oportunidades_fiscais_setoriais.yaml) para incluir oportunidades e guias práticos no Dossiê.
- **Interface Limpa e Ajustável:**
  - Barra superior enxuta com **Menu agrupado**, alternância **Claro / Escuro**, **Executar fluxo** e **Dossiê**.
  - **Painel lateral direito redimensionável** (arraste pela borda esquerda) e **MiniMap interativo** para navegar em fluxos maiores.
- **Tabela Interativa de Auditoria:**
  - Filtro por coluna ao passar o mouse (com busca e seleção múltipla estilo planilha), colunas redimensionáveis arrastando a borda, ordenação por clique, busca global em tempo real, seleção de linhas, altura ajustável e cópia de célula com duplo clique.
- **Vaquinha Guia Interativa (habilitável/desabilitável):**
  - Assistente de documentação local (sem IA) no canto inferior direito com caixa de diálogo navegável por tópicos e busca de dúvidas, podendo ser ocultada ou reativada pelo menu.
- **Aplicativo Desktop Nativo para Windows (Portable e Instalável):**
  - Janela nativa via `pywebview` (Edge WebView2, sem abrir navegador nem janela de console), com tema escuro em **grafite orgânico** confortável aos olhos (alternável para Modo Claro — sincronizado também no Dossiê) e diálogos nativos do Windows.

---

## Arquitetura

```text
┌──────────────────────────────────────────────────────────────────────┐
│           Janela Desktop Nativa (pywebview / Edge WebView2)          │
│  ┌────────┐  ┌──────────────────────────┐  ┌──────────────────────┐  │
│  │ Paleta │  │ Canvas React Flow        │  │ Inspetor da Caixa    │  │
│  │ 8 Bloc.│  │ (Caixas compactas +      │  │ Upload/Pasta XML,    │  │
│  │        │  │  conexões minimalistas)  │  │ Filtros, YAML, SQL,  │  │
│  │        │  ├──────────────────────────┤  │ Agrupar, CSV         │  │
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
        │   ├── Canvas/                         # React Flow, nós compactos, MiniMap e paleta de 8 caixas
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
