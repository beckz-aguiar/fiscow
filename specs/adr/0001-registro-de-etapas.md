# ADR 0001: Registro de etapas (plugins) no motor

- **Status:** Aceita · **Data:** 2026-11-30 · **Spec:** [0016](../changes/0016-habilitadores/spec.md)

## Contexto
O executor despachava cada tipo de etapa num `if/elif` central e lia várias entradas com um
empilhamento implícito. A Constituição (Art. IV §2) pede que cada nó seja um plugin registrado, e a
0.3 precisa de ferramentas com entradas nomeadas (Join: esquerda e direita).

## Decisão
- `app/engine/nodes/base.py` define `NodeSpec(tipo, executar, entradas, portas)`, o registro
  `NODE_SPECS` e o decorador `@register`. O executor só chama `get_spec(tipo).executar(...)`.
- `entradas` ∈ {`nenhuma`, `uma`, `varias`}; `portas` lista entradas nomeadas, ligadas por
  `EdgeDefinition.target_handle`. `validate_inputs` confere tudo antes de executar.
- Os plugins ficam em módulos **por categoria** (`ingest`, `transform`, `fiscal`, `output`), não um
  arquivo por tipo.
- Um teste garante que todo `NodeType` tem plugin registrado.

## Desvios da Constituição (registrados)
- Art. IV §2 pede um módulo por tipo (`engine/nodes/<tipo>.py`) e o protocolo `config_schema`,
  `execute`, `explain`. Agrupamos por categoria para não espalhar funções pequenas em muitos arquivos;
  `config_schema` continua na validação das ferramentas (`engine/tools/registry.py`) e `explain` nas
  narrativas do frontend. Revisitar quando um tipo novo justificar arquivo próprio (ex.: Join) ou
  numa emenda que aceite módulos por categoria.

## Consequências
- Ferramenta nova = função com `@register` num módulo de `engine/nodes/`, sem tocar no executor.
- `executor.py` caiu de 879 para 232 linhas (a maior parte é o fluxo de exemplo).
