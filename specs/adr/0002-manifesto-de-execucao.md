# ADR 0002: Manifesto de execução e versão do formato do fluxo

- **Status:** Aceita · **Data:** 2026-11-30 · **Spec:** [0016](../changes/0016-habilitadores/spec.md)

## Contexto
A Constituição (Art. I §3) exige um manifesto por execução. O `.fiscow.json` não tinha versão, o
que impedia mudar o formato sem quebrar arquivos salvos.

## Decisão
- **Versão do formato:** `GraphDefinition.schema_version` (atual: 2). Migrações puras e encadeadas em
  `app/domain/migrations.py` (`MIGRATIONS[v]` converte v → v+1), aplicadas por um validador do modelo
  e expostas em `POST /api/flows/migrate` para a interface mostrar os avisos. Formato mais novo que o
  suportado é recusado.
- **Manifesto:** `RunManifest` montado ao fim da execução (`app/engine/manifest.py`) e gravado na tabela
  `audit_run_manifest` do DuckDB da execução. Hashes de arquivos são registrados pelas próprias etapas
  de entrada (`RunContext.entradas`), sem reler os arquivos; o hash do pacote de regras é o SHA-256 do
  seu JSON canônico (distingue edições com a mesma versão).
- O manifesto guarda **nomes** de arquivos, não caminhos (o caminho pode conter o nome do usuário).

## Consequências
- Retenção e "Apagar dados desta análise" removem o manifesto junto com a execução.
- Execuções anteriores à 0.2.5 não têm manifesto (a API responde 404 com explicação).
- Próximos passos que dependem disto: cache por etapa (chave = hash da entrada + configuração),
  salvamento automático e projetos.
