<p align="center">
  <img src="logo_grande.png" alt="Fiscow — Tax Analytics visual, auditável e 100% determinístico" width="460" />
</p>

<p align="center">
  <strong>Tax Analytics brasileiro open source (MIT), 100% local, sem IA embarcada, auditável e white-label.</strong>
</p>

---

## O que é o Fiscow?

O **Fiscow** é uma plataforma visual e didática para construir, executar e documentar trilhas de análise tributária no Brasil. Inspirado na clareza de ferramentas baseadas em blocos/nós, ele foi projetado desde o primeiro dia para eliminar caixas-pretas e garantir rastreabilidade fiscal de ponta a ponta.

### Filosofia: Zero Caixa-Preta e Zero IA Embarcada

- **100% Determinístico:** Toda transformação fiscal usa álgebra relacional e SQL puro sobre **Polars** e **DuckDB**. Os mesmos XMLs e as mesmas regras sempre produzem o mesmo resultado, linha por linha.
- **Trilha de Exclusões (*Audit Drill-Through*):** Nenhum registro some silenciosamente. Todo nó salva separadamente o que **passou** e o que foi **excluído**, acompanhado da coluna `motivo_exclusao` e da chave fiscal (`chave_nfe`, `n_item`).
- **Data Quality Fiscal Nativo na Entrada:** Antes de qualquer cálculo, a ingestão executa um check-up automático de integridade (duplicidade de chaves, notas canceladas/denegadas, lacunas de sequência numérica e divergência entre soma dos itens e totais do cabeçalho).
- **Base Legal Plugável e Versionada:** Regras tributárias vivem em pacotes declarativos YAML (`rules_packs/`) com vigência e dispositivo legal explícito — prontos para futura integração com tabelas oficiais (SVRS/Portal NF-e) e Calculadora RTC (IBS/CBS).
- **Dossiê Didático Determinístico:** O fluxo executado gera automaticamente um relatório em **HTML (autocontido)** e **Markdown** explicando o raciocínio tributário passo a passo em português claro, herdando o logotipo e a paleta ativa.
- **Governança Git-friendly:** Grafos, pacotes de regras e identidade visual (`brand.config.json`) são arquivos texto legíveis e fáceis de versionar em Git.

---

## Arquitetura (v0.1)

```text
┌──────────────────────────────────────────────────────────────────────┐
│                   Frontend Visual (React + Vite + TS)                │
│  ┌──────────────┐  ┌──────────────────┐  ┌────────────────────────┐  │
│  │  React Flow  │  │  Inspector       │  │ ThemeDrawer + Dossiê   │  │
│  │  (Nós/DAG)   │  │  Passaram vs.    │  │ White-Label via CSS    │  │
│  │              │  │  Excluídos       │  │ Variables (0 hex fixo) │  │
│  └──────┬───────┘  └────────┬─────────┘  └───────────┬────────────┘  │
└─────────┼───────────────────┼────────────────────────┼───────────────┘
          │ HTTP JSON (Contratos Pydantic v2 / TS)     │
          ▼                                            ▼
┌──────────────────────────────────────────────────────────────────────┐
│                     API Local (FastAPI + Pydantic v2)                │
│  /api/flows/default  ·  /api/flows/run  ·  /api/runs/{id}/nodes/...  │
└───────────────────────────────┬──────────────────────────────────────┘
                                │
                                ▼
┌──────────────────────────────────────────────────────────────────────┐
│                  Engine DAG Determinística (Python 3.11+)            │
│                                                                      │
│   XMLs NF-e ──► [Polars Parser + Data Quality]                       │
│                        │ (Arrow Zero-Copy)                           │
│                        ▼                                             │
│                 [DuckDB Sessão Local (.duckdb)]                      │
│                  ├── node_<id>__approved  (Registros válidos)        │
│                  ├── node_<id>__excluded  (Trilha + motivo_exclusao) │
│                  └── audit_node_summary / audit_data_quality         │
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
├── brand.config.json               # Identidade visual padrão (marca, logos e paleta)
├── logo_grande.png                 # Logotipo horizontal oficial do Fiscow
├── logo_pequeno.png                # Ícone compacto oficial do Fiscow
├── rules_packs/
│   └── exemplo_revisao_icms.yaml   # Pacote didático de regras fiscais com base legal
├── backend/
│   ├── pyproject.toml              # Polars, DuckDB, FastAPI, Pydantic v2, Pytest, Ruff
│   ├── app/
│   │   ├── main.py                 # Entrypoint FastAPI
│   │   ├── domain/                 # Contratos Pydantic (Graph, Audit, LegalRule, BrandTheme)
│   │   ├── engine/                 # Validador DAG, DuckDB Session Store e Executor
│   │   ├── parsers/                # Parser XML NF-e + Data Quality + base SPED TXT
│   │   ├── rules/                  # Carregador declarativo de pacotes YAML
│   │   ├── reporting/              # Gerador determinístico de Dossiê (HTML/MD)
│   │   └── api/                    # Rotas REST
│   └── tests/
│       ├── fixtures/nfe/           # 5 XMLs sintéticos (válidas, cancelada/inconsistente, duplicada)
│       ├── test_engine.py          # Testes de determinismo, DAG, trilha e Data Quality
│       └── test_api.py             # Testes ponta a ponta da API
└── frontend/
    ├── package.json
    └── src/
        ├── theme/                  # ThemeProvider, presets, CSS Variables e validador WCAG
        ├── components/
        │   ├── Canvas/             # React Flow + nós com badges de auditoria
        │   ├── Inspector/          # Abas Dados Resultantes, Excluídos, Data Quality e Base Legal
        │   ├── ThemeDrawer/        # Personalização white-label ao vivo + importar/exportar JSON
        │   └── DossierModal/       # Prévia e download do Dossiê HTML/Markdown estilizado
        ├── services/               # Cliente tipado da API FastAPI
        └── types/                  # Contratos espelhados do backend
```

---

## Como Rodar Localmente (em menos de 1 minuto)

### Pré-requisitos

- **Python 3.11+**
- **Node.js 20+** (com `npm`)

### 1. Backend (FastAPI + Polars + DuckDB)

```bash
cd backend
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# Linux / macOS
# source .venv/bin/activate

pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

Para rodar a suíte de testes e o linter do backend:

```bash
pytest -v
ruff check app tests
```

### 2. Frontend (React + Vite + React Flow)

Em outro terminal:

```bash
cd frontend
npm install
npm run dev
```

Abra **`http://localhost:5173`** no navegador. O Fiscow já carrega um **fluxo didático pronto** conectado às 5 notas fiscais sintéticas (`backend/tests/fixtures/nfe/`) e ao pacote `rules_packs/exemplo_revisao_icms.yaml`. Basta clicar em **"Executar Fluxo"** para inspecionar:
1. O **Data Quality Fiscal** detectando duplicidade de chave, nota cancelada, divergência entre cabeçalho e itens e lacuna de sequência numérica;
2. O **Filtro Auditável** separando vendas tributadas (`CFOP 5102 / 6102`) de notas canceladas/remessas, com motivo exato na aba *Registros Excluídos*;
3. A **Aplicação da Regra Fiscal (ICMS)** apontando divergências item a item com dispositivo legal vinculado;
4. O **Dossiê Didático** pronto para visualização e download em HTML autocontido ou Markdown.

### 3. Gerar o Executável Windows (`Fiscow.exe`)

Para empacotar o Fiscow em um executável local que já inclui a interface visual compilada, o ícone da marca, `brand.config.json` e `rules_packs/` editáveis:

```powershell
cd frontend
npm run build
cd ..
.\backend\.venv\Scripts\python.exe -m pip install pyinstaller pillow
.\backend\.venv\Scripts\python.exe scripts\build_exe.py
```

O executável será gerado em `dist/Fiscow/Fiscow.exe`. Basta dar duplo clique: ele inicia o servidor local automaticamente em uma porta livre e abre o navegador com o Fiscow pronto para uso.

---

## Customização White-Label (Marca e Paleta Modulares)

O Fiscow foi construído sem cores hexadecimais hardcoded na interface nem nos templates do dossiê. Toda a aparência é governada por **Design Tokens (CSS Variables)** divididos em duas camadas independentes:

| Camada | Tokens CSS | Finalidade |
| :--- | :--- | :--- |
| **Marca** | `--brand-primary`, `--brand-secondary`, `--brand-accent`, `--brand-surface`, `--brand-background`, `--brand-text-primary`, `--brand-text-muted`, `--brand-border` | Identidade visual da empresa, escritório ou consultoria. |
| **Semântica de Auditoria** | `--status-approved`, `--status-approved-bg`, `--status-excluded`, `--status-excluded-bg`, `--status-warning`, `--status-warning-bg` | Preserva a clareza visual entre registros aprovados, excluídos e alertas de Data Quality, independentemente da paleta de marca. |

### Como personalizar

1. **Via arquivo central (`brand.config.json`):**
   Edite `appName`, `subtitle`, `logoFullPath`, `logoCompactPath` e as paletas dos presets em [`brand.config.json`](brand.config.json). Substitua `logo_grande.png` e `logo_pequeno.png` por qualquer PNG ou SVG da sua marca.
2. **Ao vivo pela interface ("Aparência & Marca"):**
   Clique em **Aparência & Marca** no topo da aplicação para:
   - Alternar entre os presets **Fiscow Padrão**, **Modo Escuro** e **Alto Contraste**;
   - Editar nome, subtítulo, logotipo (upload local ou URL) e cores em tempo real com verificação automática de contraste WCAG;
   - Importar/exportar o arquivo JSON de tema (salvo automaticamente no `localStorage`).
3. **Herança automática no Dossiê HTML:**
   Ao exportar o Dossiê, o tema e o logotipo ativos são enviados ao backend, validados e embutidos diretamente no HTML (com imagem em Base64), gerando um documento 100% autocontido com a identidade escolhida.

---

## Como Contribuir

Contribuições são muito bem-vindas! Algumas frentes prioritárias para as próximas versões:
- Novos pacotes declarativos de regras em `rules_packs/` (PIS/COFINS, IPI, ISS, IBS/CBS RTC);
- Expansão do parser base de SPED Fiscal (EFD ICMS/IPI e EFD Contribuições);
- Novos nós determinísticos (agregação/pivot auditável, cruzamento XML x SPED, conferência de NCM/CEST).

1. Faça um fork e crie uma branch (`git checkout -b feat/minha-contribuicao`);
2. Adicione testes automatizados em `backend/tests/` ou no frontend;
3. Garanta que `pytest` e `ruff check` / `npm run build` passem sem erros;
4. Abra um Pull Request explicando o cenário tributário ou técnico coberto.

---

## Licença

Distribuído sob a licença **MIT**. Consulte o arquivo [`LICENSE`](LICENSE) para mais detalhes.
