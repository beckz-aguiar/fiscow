# Spec 0016: Habilitadores da 0.3 (formato do fluxo, plugins, portas, Unir tabelas e manifesto)

- **Status:** Implementada (v0.2.5) · **Data:** 2026-11-30
- **Origem:** [`backlog.md`](../../backlog.md), itens B-251 a B-255 da 0.2.5, aprovados pelo usuário.
  Absorve a mudança 0010 ("nós como plugins").
- **Prioridade:** P1 (destrava Join, Union, Conciliação, cache, salvamento automático e lote).

## Problema

1. O `.fiscow.json` não tinha versão: qualquer mudança de formato quebraria arquivos antigos.
2. Uma etapa com várias entradas **empilhava as tabelas sem avisar** (`pl.concat` implícito).
3. O executor despachava as etapas num `if/elif` central (contra a Constituição, Art. IV §2), e as
   ligações não tinham portas nomeadas, o que impede ferramentas como Join (esquerda/direita).
4. Não havia manifesto de execução (Constituição, Art. I §3).
5. Benchmark e testes de ponta a ponta só existiam fora do repositório.

## Decisões

- **`schema_version` no fluxo (formato 2).** Fluxos sem o campo são do formato 1 e são migrados
  **na leitura**, por uma função pura (`domain/migrations.py`). A migração 1→2 insere uma
  ferramenta **Unir tabelas** antes de cada etapa que recebia várias entradas, com aviso. O
  resultado é o mesmo de antes, agora visível. Fluxo de formato mais novo é recusado com mensagem.
- **Unir tabelas (`union`)**: empilha pelo nome das colunas (`diagonal_relaxed`); coluna ausente em
  uma entrada fica vazia; opção de coluna `origem_etapa`. Entra já na 0.2.5 porque a migração precisa
  dela (no backlog era B-305, na 0.3).
- **Registro de etapas** (`engine/nodes/`): cada tipo se registra com `@register(tipo, entradas=...,
  portas=...)`. O executor só consulta o registro. Antes de executar, `validate_inputs` confere:
  entradas de dados não recebem ligações; etapas de uma entrada recebem no máximo uma; etapas com
  portas recebem exatamente uma ligação por porta (`EdgeDefinition.target_handle`). Detalhes e
  desvios em [ADR 0001](../../adr/0001-registro-de-etapas.md).
- **Várias entradas** só em Unir tabelas e no Dossiê (que une explicitamente pelo nome das colunas).
- **Manifesto de execução** gravado no DuckDB da própria execução (some na retenção ou em "Apagar
  dados desta análise"), devolvido na resposta da execução e em `GET /api/runs/{id}/manifest`.
  Guarda só o **nome** dos arquivos, nunca o caminho. Ver [ADR 0002](../../adr/0002-manifesto-de-execucao.md).
- **Frontend:** abrir um `.fiscow.json` passa por `POST /api/flows/migrate` e mostra os avisos; salvar
  grava `schema_version`; o canvas recusa ligações inválidas com explicação; o menu ganhou "Baixar
  manifesto da execução".

## Histórias e cenários

### H1: Formato versionado e migração
- **Dado** um fluxo sem versão com duas entradas ligadas a um Filtro, **quando** é aberto, **então**
  ganha "Unir tabelas" antes do Filtro, um aviso explica a mudança e o resultado tem as mesmas linhas.
- **Dado** um fluxo de formato mais novo, **então** a abertura é recusada pedindo atualização.
- A migração é determinística e não altera o arquivo de origem.

### H2: Ligações válidas
- **Dado** um Filtro já ligado, **quando** o usuário liga uma segunda tabela, **então** o canvas recusa
  e sugere "Unir tabelas"; o motor recusa o mesmo caso se ele chegar por outro caminho.
- Entradas de dados não recebem ligações. Ferramentas com portas exigem uma ligação por porta.

### H3: Unir tabelas
- **Dado** tabelas com colunas diferentes, **então** a saída tem todas as colunas, com vazio onde a
  coluna não existe, e opcionalmente `origem_etapa`.

### H4: Manifesto
- Cada execução registra: versão do Fiscow, versão do formato, grafo e SHA-256 do grafo, ordem, nome e
  SHA-256 de cada arquivo lido (XML, SPED, banco), `pack_id`, versão, origem e SHA-256 do conteúdo de
  cada pacote aplicado, contagens por etapa e o ambiente (Python, Polars, DuckDB, sistema).
- O mesmo fluxo gera o mesmo `grafo_sha256`.

### H5: Benchmark e ponta a ponta no repositório
- `scripts/benchmark_sintetico.py` gera uma base SQLite fictícia e determinística e mede a cadeia de
  ferramentas (tempo por etapa e pico de memória). Um teste roda o script numa base pequena.
- Teste de ponta a ponta pela API: abrir arquivo antigo → executar → manifesto → CSV → apagar.

### H6: Tipos do frontend gerados do OpenAPI (B-256, aprovado pelo usuário)
- `scripts/export_openapi.py` grava o contrato em `frontend/openapi.json` (versionado, sem a versão
  do app, para só mudar quando o contrato mudar); `npm run gen:types` gera `src/types/api.gen.ts`
  com `openapi-typescript` 7.13.0 (dependência de desenvolvimento, versão fixa).
- `src/types/fiscow.ts` virou apelidos dos tipos gerados (de ~690 para ~190 linhas); só a ponte do
  desktop (pywebview), que não é HTTP, continua escrita à mão.
- O contrato marca como obrigatórios os campos com `default_factory`, que o backend sempre devolve
  (`app/api/contract.py`); rotas que devolviam `dict` sem tipo ganharam modelos (`GuiaAtualizacao`,
  `GuiaUpdateJob`, `FuncaoFormula`) e `ColunaInfo.tipo`/`EsquemaEntrada.origem` viraram `Literal`.
- O CI falha se `openapi.json` ou `api.gen.ts` estiverem defasados; um teste do backend faz a mesma
  conferência localmente.

## Constitution Check
- Art. I §3 (manifesto): ✅ implementado.
- Art. II (privacidade): ✅ manifesto sem caminhos nem conteúdo; apagado com a execução.
- Art. IV §1 (`domain/` sem I/O): ✅ migrações puras sobre dicionários.
- Art. IV §2 (nós como plugins): 🟡 sem `if/elif` central; módulos agrupados por categoria e protocolo
  só com `executar` (ver ADR 0001).
- Art. IV §5 (tipos gerados do OpenAPI): ✅ ver H6. §6 (tamanho de componentes): ⏳ continua como
  alerta de revisão (`App.tsx`, `NodeConfigPanel`, `DataPreviewDrawer` seguem grandes).
- Art. VII (didática): ✅ verbetes "Unir tabelas" e "Manifesto da execução".

## Medições
`scripts/benchmark_sintetico.py --linhas 300000` (i5-10400F, 16 GB): banco de 23,5 MB, cadeia de 8
etapas em 3,1 s, pico de 525 MB.

## Fora de escopo
- Join, Conciliação e a interface de portas no canvas (0.3: B-304, B-310).
- Execução parcial, cache e salvamento automático (B-307, B-308).
- Testes de ponta a ponta pela interface (exigem uma dependência de automação de navegador).
