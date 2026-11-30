# Instruções para contribuidores e agentes de IA

O Fiscow é um estúdio desktop **local-first e determinístico** de Tax Analytics brasileiro
(FastAPI + Polars + DuckDB no backend, React + React Flow no frontend, pywebview no desktop).
Ele lida com **dados fiscais e pessoais sensíveis**.

## Antes de qualquer mudança
1. Leia [`specs/constitution.md`](specs/constitution.md). Os princípios ali são inegociáveis.
2. Siga o processo de [`specs/README.md`](specs/README.md): proposta → spec → plano → tarefas → código.
3. Verifique se já existe uma mudança aberta em [`specs/changes/`](specs/changes/).

## Regras rápidas
- Nunca use IA, rede ou aleatoriedade no caminho de cálculo.
- Nunca coloque dados reais de clientes em fixtures, logs, issues ou screenshots.
- SQL de usuário só roda em conexão DuckDB sandboxed (veja a Spec 0001).
- XML via `defusedxml`; YAML via `yaml.safe_load` + Pydantic.
- Toda regra fiscal tem `dispositivo_legal`, vigência e fonte.
- Todo termo técnico novo na UI ganha verbete no glossário.

## Comandos de verificação
```powershell
cd backend; pytest -v; ruff check app tests; mypy app
cd frontend; npm run lint; npx tsc --noEmit; npm test
```

Mudou um modelo ou rota da API? Regenere o contrato e os tipos do frontend (o CI confere):
```powershell
cd backend; .\.venv\Scripts\python.exe ..\scripts\export_openapi.py
cd frontend; npm run gen:types
```
