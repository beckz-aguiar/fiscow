# Capacidades: a verdade atual do Fiscow

Cada arquivo descreve o comportamento **que existe hoje**: requisitos e cenários, sem histórico.
Quando uma mudança de `changes/` é concluída, o arquivo da capacidade é atualizado no mesmo PR.

| Capacidade | Arquivo | Status |
|---|---|---|
| Ingestão de XML NF-e + Data Quality | `ingestao-nfe.md` | A documentar (backfill) |
| Filtro auditável e Trilha de Exclusões | `filtro-auditavel.md` | A documentar |
| Regras fiscais YAML | `regras-yaml.md` | A documentar |
| Agrupar/Totalizar | `agrupar.md` | A documentar |
| Transformação SQL | `sql-transform.md` | A documentar |
| Export CSV | `export-csv.md` | A documentar |
| Dossiê Executivo | `dossie.md` | A documentar |
| Data Lake Parquet + Queries | `data-lake.md` | A documentar |
| Perfil da empresa e oportunidades | `perfil-oportunidades.md` | A documentar |
| API local e shell desktop | `api-local.md` | A documentar |

**Backfill:** documentar uma capacidade existente é uma boa primeira tarefa. Leia o código e os
testes, escreva os cenários Dado/Quando/Então que eles cobrem e marque como lacuna o que não tem teste.
