# Tarefas 0001: Hardening de segurança e privacidade

## Fase 1: Fundação de qualidade (bloqueia o resto)
- [ ] T001 Criar `.github/workflows/ci.yml` com `ruff`, `mypy --strict`, `pytest --cov`, `tsc`, `eslint`, `pip-audit` e `npm audit`
- [ ] T002 [P] Gerar lockfile Python (`uv lock` ou `pip-compile`) e fixar faixas no `pyproject.toml`
- [ ] T003 [P] Ativar o Dependabot (`.github/dependabot.yml`) para pip, npm e github-actions
- [ ] T004 [P] Criar `SECURITY.md` com a política de divulgação responsável

## Fase 2: H1, sandbox SQL (P0)
- [ ] T010 [H1] Teste: `tests/security/test_sql_sandbox.py` com no mínimo 15 vetores (deve falhar hoje)
- [ ] T011 [H1] Criar `engine/sql_sandbox.py` com uma fábrica `open_sandboxed_connection(allowed_dirs, views)` que registra as views, aplica `allowed_directories`, desliga o acesso externo, desliga o autoload e o autoinstall de extensões e chama `lock_configuration`
- [ ] T012 [H1] Usar a fábrica em `_execute_sql_transform` e `execute_lake_sql`; manter `validate_readonly_sql` como camada de UX
- [ ] T013 [H1] Timeout e limite de memória (`memory_limit`, `threads`) e cancelamento via `conn.interrupt()`

## Fase 3: H2, API local (P0)
- [ ] T020 [H2] Teste: requisições sem token ou com Host inválido são rejeitadas
- [ ] T021 [H2] Gerar o token com `secrets.token_urlsafe(32)` no `desktop.py` e injetá-lo na janela via `evaluate_js`/`DesktopApi`
- [ ] T022 [H2] Criar middleware de token e `TrustedHostMiddleware` em `main.py`; CORS só com `FISCOW_DEV=1`
- [ ] T023 [H2] Fazer `services/api.ts` enviar `X-Fiscow-Token` em todas as chamadas
- [ ] T024 [H2] Criar a lista de permissões de pastas da sessão (RF-005) em `config.resolve_data_directory`

## Fase 4: H3, entrada não confiável (P1)
- [ ] T030 [H3] Teste: fixtures maliciosas (`billion_laughs.xml`, `xxe.xml`, arquivo grande)
- [ ] T031 [H3] Adicionar `defusedxml` e trocar o import em `parsers/nfe_xml.py`
- [ ] T032 [H3] Limitar o upload com leitura em streaming (`upload.read(CHUNK)`), um limite por arquivo e um por lote

## Fase 5: H4 e H5, LGPD (P1)
- [ ] T040 [H4] Teste: NF-e com destinatário CPF gera `tipo_documento_dest='CPF'` com máscara na saída
- [ ] T041 [H4] Migrar o schema `cnpj_*` para `documento_*` + `tipo_documento_*` (com aliases de compatibilidade no YAML)
- [ ] T042 [H4] Criar a função de mascaramento em `domain/privacy.py`, aplicada em `reporting/` e no export de CSV
- [ ] T043 [H5] Criar a limpeza de retenção na inicialização e o endpoint `DELETE /api/runs/{run_id}`
- [ ] T044 [H5] UI: botão "Apagar dados desta análise" e selo de privacidade na barra superior

## Fase 6: Correção numérica
- [ ] T050 Teste golden: totais de ICMS com 10 mil itens batem centavo a centavo com o cálculo em `Decimal`
- [ ] T051 Migrar as colunas monetárias para `pl.Decimal(18, 4)` e arredondar na apresentação

## Acabamento
- [ ] T090 Documentar em `capabilities/seguranca.md`
- [ ] T091 Arquivar a mudança
