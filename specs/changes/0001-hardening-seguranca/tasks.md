# Tarefas 0001: Hardening de segurança e privacidade

Alvo: **v0.1.1**

## Fase 1: Fundação de qualidade (bloqueia o resto)
- [x] T001 Criar `.github/workflows/ci.yml` com `ruff`, `mypy --strict`, `pytest --cov`, `tsc`, `eslint`, `vitest`, `pip-audit` e `npm audit`
- [x] T002 [P] Fixar faixas no `pyproject.toml` e gerar `backend/requirements-lock.txt` (usado como `-c` no CI)
- [x] T003 [P] Ativar o Dependabot (`.github/dependabot.yml`) para pip, npm e github-actions
- [x] T004 [P] Criar `SECURITY.md` com a política de divulgação responsável

## Fase 2: H1, sandbox SQL (P0)
- [x] T010 [H1] Teste: `tests/security/test_sql_sandbox.py` com 30+ vetores
- [x] T011 [H1] `engine/sql_sandbox.py`: conexão em memória, acesso externo e extensões desligados, configuração travada
- [x] T012 [H1] Caixa SQL e Data Lake usam o sandbox; o Lake registra datasets PyArrow (o DuckDB não recebe caminhos)
- [x] T013 [H1] Timeout (30 s, via `conn.interrupt()`), `memory_limit` e `threads`

## Fase 3: H2, API local (P0)
- [x] T020 [H2] Teste: sem token, token errado, Host estranho e Origin estranha são rejeitados
- [x] T021 [H2] Token aleatório por inicialização, entregue em `GET /api/session` (lido só pela própria origem)
- [x] T022 [H2] `LocalApiGuardMiddleware` (Host + Origin + token); CORS só com `FISCOW_DEV=1`
- [x] T023 [H2] `services/api.ts` envia `X-Fiscow-Token` em todas as chamadas e renova o token após reinício
- [x] T024 [H2] RF-005 revisto (ver spec): caminhos só de chamadas autenticadas

## Fase 4: H3, entrada não confiável (P1)
- [x] T030 [H3] Teste: billion laughs, XXE e upload acima do limite
- [x] T031 [H3] `defusedxml` com `forbid_dtd=True` em `parsers/nfe_xml.py`
- [x] T032 [H3] Upload em streaming com limites por arquivo (25 MB), por lote (2 GB) e de quantidade (20 mil)

## Fase 5: H4 e H5, LGPD (P1)
- [x] T040 [H4] Teste: NF-e com destinatário CPF gera `cpf_dest` e máscara na saída
- [x] T041 [H4] Colunas `cpf_emit`/`cpf_dest` separadas de `cnpj_*`
- [x] T042 [H4] `domain/privacy.py` + `engine/privacy.py`, aplicados na tabela, no CSV e na publicação no Lake
- [x] T043 [H5] Limpeza por retenção na inicialização (`FISCOW_RETENTION_DAYS`, padrão 30) e `DELETE /api/runs/{run_id}`
- [x] T044 [H5] UI: botão "Apagar dados desta análise", selo de privacidade e opção "Exibir documentos completos"

## Fase 6: Correção numérica
- [x] T050 Teste: totais e ICMS esperado batem centavo a centavo (golden do fluxo de exemplo)
- [x] T051 Colunas monetárias em `pl.Decimal(18, 2)` e cálculo do ICMS esperado em DECIMAL no DuckDB

## Acabamento
- [ ] T090 Documentar em `capabilities/seguranca.md`
- [ ] T091 Arquivar a mudança após o merge da v0.1.1
