<p align="center">
  <img src="logo_grande.png" alt="Fiscow — Tax Analytics visual, auditável e 100% determinístico" width="460" />
</p>

<p align="center">
  <strong>Tax Analytics brasileiro open source (MIT), 100% local, sem IA embarcada, auditável e aplicativo desktop nativo para Windows.</strong>
</p>

---

## O que é o Fiscow?

O **Fiscow** é um estúdio visual desktop para construir, executar e documentar trilhas de análise tributária no Brasil. Inspirado na agilidade visual de ferramentas em blocos (como Taxcel Studio e Desata), ele elimina caixas-pretas e garante rastreabilidade fiscal de ponta a ponta.

### Filosofia: Zero Caixa-Preta e Zero IA Embarcada

- **100% Determinístico:** Toda transformação fiscal usa álgebra relacional e SQL puro sobre **Polars** e **DuckDB**. Os mesmos XMLs e regras produzem sempre o mesmo resultado, linha por linha.
- **Trilha de Exclusões (*Audit Drill-Through*):** Nenhum registro some silenciosamente. Todo nó salva separadamente o que **passou** e o que foi **excluído**, acompanhado de `motivo_exclusao` e da chave fiscal (`chave_nfe`, `n_item`).
- **Data Quality Fiscal Nativo na Entrada:** Antes de qualquer cálculo, a ingestão executa check-up automático de integridade (duplicidade de chaves, notas canceladas/denegadas, lacunas de sequência numérica e divergência entre cabeçalho e itens).
- **Base Legal Plugável e Versionada:** Regras tributárias vivem em pacotes declarativos YAML (`rules_packs/`) com vigência e dispositivo legal explícito — prontos para futura integração com tabelas oficiais (SVRS/Portal NF-e) e Calculadora RTC (IBS/CBS).
- **Aplicativo Desktop Nativo (Windows):** Roda como um programa dedicado em janela própria (Edge WebView2 via `pywebview`) com diálogos nativos do Windows para selecionar pastas/XMLs e salvar fluxos/dossiês — disponível em versão **Portable** e **Instalável (`setup.exe`)**.
- **Governança Git-friendly:** Fluxos (`.fiscow.json`), pacotes de regras YAML e identidade visual do desenvolvedor (`brand.config.json`) são arquivos texto legíveis e versionáveis.

---

## Arquitetura (v0.1)

```text
┌──────────────────────────────────────────────────────────────────────┐
│           Janela Desktop Nativa (pywebview / Edge WebView2)          │
│  ┌────────┐  ┌──────────────────────────┐  ┌──────────────────────┐  │
│  │ Paleta │  │ Canvas React Flow        │  │ Inspetor de Caixas   │  │
│  │ Caixas │  │ (Nós compactos + Notas)  │  │ Upload/Pasta XML,    │  │
│  │        │  ├──────────────────────────┤  │ Filtros, Regras YAML │  │
│  │        │  │ Gaveta de Dados/Excl.    │  │ e Base Legal         │  │
│  └────────┘  └──────────────────────────┘  └──────────────────────┘  │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │ HTTP Local (127.0.0.1:47615) + DesktopApi
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│                Engine DAG Determinística (Python 3.11+)              │
│   XMLs NF-e ──► [Polars Parser + Data Quality]                       │
│                        │ (Arrow Zero-Copy)                           │
│                        ▼                                             │
│                 [DuckDB Sessão Local (%LOCALAPPDATA%\Fiscow\runs)]   │
│                  ├── node_<id>__approved  (Registros válidos)        │
│                  ├── node_<id>__excluded  (Trilha + motivo_exclusao) │
│                  └── audit_node_summary / audit_run_meta             │
│                        │                                             │
│   YAML Rules ──► [legal_rule_apply] ──► [dossier_export HTML / MD]   │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Estrutura do Projeto

```text
fiscow/
├── README.md
├── LICENSE                         # Licença MIT
├── brand.config.json               # Identidade visual e tokens (configuração do desenvolvedor)
├── logo_grande.png                 # Logotipo horizontal oficial do Fiscow
├── logo_pequeno.png                # Ícone compacto oficial do Fiscow
├── rules_packs/
│   └── exemplo_revisao_icms.yaml   # Pacote declarativo de regras fiscais com base legal
├── packaging/                      # Empacotamento Windows (Portable + Instalador Inno Setup)
│   ├── build.py                    # Compila Fiscow.exe, .zip portable e setup.exe
│   ├── installer.iss               # Script Inno Setup 6 (instalação por usuário, PT-BR)
│   ├── launcher.py                 # Entrypoint desktop sem console
│   └── make_icon.py                # Gera ícones transparentes (.png/.ico) e telas do wizard
├── backend/
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py                 # API FastAPI + serviço do frontend compilado
│   │   ├── desktop.py              # Janela nativa pywebview + diálogos do Windows
│   │   ├── domain/                 # Contratos Pydantic v2
│   │   ├── engine/                 # Validador DAG, DuckDB Audit Store e Executor
│   │   ├── parsers/                # Parser XML NF-e + Data Quality + base SPED TXT
│   │   ├── rules/                  # Carregador declarativo de pacotes YAML
│   │   ├── reporting/              # Gerador determinístico de Dossiê (HTML/MD)
│   │   └── api/                    # Rotas REST (execução, upload XML, inspeção, dossiê)
│   └── tests/
│       ├── fixtures/nfe/           # 5 XMLs sintéticos didáticos
│       ├── test_engine.py
│       └── test_api.py
└── frontend/
    ├── package.json
    └── src/
        ├── theme/                  # ThemeProvider (CSS Variables + alternância Claro/Escuro)
        ├── components/
        │   ├── Canvas/             # React Flow, nós compactos e paleta lateral de caixas
        │   ├── Inspector/          # Painel de configuração (upload/pasta XML, filtros, YAML) e Gaveta de Dados
        │   └── DossierModal/       # Prévia e salvamento nativo do Dossiê HTML/MD
        ├── services/               # Cliente tipado da API FastAPI
        └── types/                  # Contratos espelhados do backend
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

Testes, linter e tipagem estrita:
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

Ou para abrir diretamente em **janela desktop nativa** durante o desenvolvimento (após `npm run build` no `frontend`):
```powershell
.\backend\.venv\Scripts\python.exe packaging\launcher.py
```

---

## Gerar Distribuições Windows (Portable e Instalável)

```powershell
# 1. Compilar o frontend
cd frontend
npm run build
cd ..

# 2. Gerar Fiscow.exe (janela nativa), Fiscow-0.1.0-portable.zip e Fiscow-0.1.0-setup.exe
.\backend\.venv\Scripts\python.exe packaging\build.py
```

Os artefatos são gerados em `dist/`:
- `dist/Fiscow/Fiscow.exe` — Pasta executável pronta para uso direto
- `dist/Fiscow-0.1.0-portable.zip` — Versão **Portable** compactada
- `dist/Fiscow-0.1.0-setup.exe` — **Instalador Windows** (Inno Setup 6, instalação por usuário em `%LOCALAPPDATA%\Programs\Fiscow`, sem exigir privilégios de administrador)

---

## Personalização de Marca (White-Label para Desenvolvedores)

A identidade visual é controlada exclusivamente em tempo de desenvolvimento / distribuição (não exposta como configuração na interface do usuário final):
- Edite [`brand.config.json`](brand.config.json) (nome, subtítulo e tokens semânticos de marca/auditoria para os modos claro e escuro);
- Substitua `logo_grande.png` e `logo_pequeno.png` na raiz e execute `packaging/make_icon.py` (ou `packaging/build.py`) para regerar os ícones transparentes, o `.ico` do aplicativo e as telas do instalador;
- Toda a interface React e o template HTML do Dossiê consomem exclusivamente **CSS Variables** (`--brand-*` e `--status-*`), sem cores hexadecimais hardcoded nos componentes.

---

## Licença

Distribuído sob a licença **MIT**. Consulte [`LICENSE`](LICENSE).
