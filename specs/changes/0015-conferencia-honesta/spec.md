# Spec 0015: Conferência honesta e fundamentos de segurança (v0.2.4)

- **Status:** Implementada (branch `feat/0.2.4-fundamentos`) · **Data:** 2026-11-30
- **Origem:** auditoria do repositório frente ao [`PRODUCT_SPECIFICATION.md`](../../../PRODUCT_SPECIFICATION.md)
  (capítulos 24, 26, 27, 39, 44, 47, 49 e 55), aprovada pelo usuário como primeira entrega.
- **Prioridade:** P0 (precisão tributária e segurança vêm antes da Fase 1 do roadmap).

## Problema

1. **Dado ausente virava zero.** A conferência convertia base, alíquota ou valor vazios em 0. Um item
   sem base de cálculo podia sair como "Conforme" (0 × 18% = 0) ou "Divergente", sem aviso. O parser
   de NF-e fazia o mesmo com `vBC`, `pICMS` e `vICMS` ausentes, e o Dossiê imprimia vazio como R$ 0,00.
2. **A vigência das regras era declarada, mas não era aplicada.** Uma regra revogada continuava
   conferindo documentos de qualquer data.
3. **Nenhuma regra tinha `fonte`**, exigida pela Constituição (Art. V §1) e pelo AGENTS.md. Algumas
   datas de início estavam erradas (PIS não cumulativo e PIS/COFINS cumulativos com 2004-02-01; 7% da
   Res. SF 22/1989 desde maio/1989), e PIS/COFINS não tinham fim apesar da extinção em 2027.
4. **CSV exportado sem proteção contra injeção de fórmulas** (OWASP "CSV Injection").
5. **A tabela mostrava 200 linhas e filtrava só elas**, sem dizer que era uma amostra.
6. **CNPJ alfanumérico** (IN RFB nº 2.229/2024) perdia as letras na formatação do perfil.
7. `SECURITY.md` ainda listava a 0.1.x como versão suportada.

## Decisões

- **Nova situação `DADOS_INSUFICIENTES`.** Se faltar base, alíquota ou valor, o item é *testado mas
  não conclusivo*: fica na tabela conferida com esse status, sem valor esperado nem diferença, e fora
  dos totais. Não usamos "Não aplicável" nesta versão: a aplicabilidade continua decidida pelas
  condições da regra (quem não se enquadra vai para os Excluídos com o motivo).
- **Vigência pela data do documento.** NF-e: `data_emissao`; SPED: `DT_DOC` do registro pai (ex.:
  `c100_DT_DOC`). Limites inclusivos. Linha fora da vigência de uma regra pode ser conferida pela
  próxima regra vigente do pacote; se nenhuma servir, vai para os Excluídos com
  `regra_id = FORA_DA_VIGENCIA` e o motivo (regra, período e data do documento). Sem data (coluna
  ausente ou vazia) a regra é aplicada e o caso é contado em `itens_vigencia_nao_verificada`.
- **`fonte` obrigatória nos pacotes distribuídos** (o carregador recusa o pacote). Pacotes criados ou
  editados pelo usuário podem omitir a fonte, para não bloquear o trabalho; o editor ganhou o campo.
- **Datas de vigência validadas** no modelo (formato AAAA-MM-DD e fim ≥ início).
- **CSV:** células de texto que começam com `=`, `+`, `-`, `@`, TAB ou CR recebem um apóstrofo;
  números em texto (`-12,50`) e colunas numéricas não mudam.
- **Tabela:** aviso explícito de amostra e botão "Carregar mais" (500 linhas por vez). Paginação e
  filtros no servidor ficam para a 0.3 (backlog B-302).
- **Totais da conferência** somam só itens com dados completos, para destacado × esperado continuarem
  comparáveis.

### Vigências revisadas

| Pacote | Início | Fim | Fonte principal |
|---|---|---|---|
| PIS não cumulativo (1,65%) | 2002-12-01 | 2026-12-31 | Lei 10.637/2002, art. 68, II |
| COFINS não cumulativa (7,6%) | 2004-02-01 | 2026-12-31 | Lei 10.833/2003, art. 93, I |
| COFINS cumulativa (3%) | 1999-02-01 | 2026-12-31 | Lei 9.718/1998, arts. 8º e 17, I |
| PIS cumulativo (0,65%) | 1996-03-01 **[a confirmar]** | 2026-12-31 | Lei 9.715/1998, art. 8º, I; art. 18 (retroação suspensa pela Res. SF 10/2005) |
| ICMS interestadual 12% / 7% | 1989-06-01 / 1990-01-01 | — | Res. SF 22/1989, arts. 1º e 2º |
| Exemplo ICMS-SP 18% | 2000-11-30 | — | RICMS/SP, art. 52, I |
| C170 base × alíquota | 2009-01-01 | — | Guia Prático EFD ICMS/IPI |

O fim de PIS/COFINS segue a EC 132/2023, art. 126, II, b (extinção em 2027, com a CBS). A data de
início do PIS cumulativo depende da noventena da MP 1.212/1995 e deve ser confirmada por um
especialista; ela não afeta arquivos da EFD-Contribuições (obrigatória a partir de 2011).

## Histórias e cenários

### H1: Dado ausente não vira zero
- **Dado** um item com CFOP 5102 sem base de cálculo, **quando** a conferência roda, **então** a
  situação é `DADOS_INSUFICIENTES`, valor esperado e diferença ficam vazios e o item não entra nos
  totais.
- **Dado** um item de NF-e com ICMS40 (sem `vBC`), **quando** o XML é lido, **então** base, alíquota
  e valor do ICMS ficam vazios (não 0).
- **Dado** um campo vazio no Dossiê, **então** ele aparece como "—", não como R$ 0,00.

### H2: Vigência aplicada
- **Dado** uma regra que vale até 31/12/2026, **quando** o documento é de 05/01/2027, **então** o item
  vai para os Excluídos com `FORA_DA_VIGENCIA` e um motivo com a regra, o período e a data.
- **Dado** documentos no primeiro e no último dia da vigência, **então** eles são conferidos.
- **Dado** duas regras sucessivas no tempo, **então** cada documento é conferido pela regra da sua data.

### H3: Fonte obrigatória
- **Dado** um pacote distribuído com uma regra sem `fonte`, **quando** o Fiscow o carrega, **então**
  ele é recusado com a lista das regras sem fonte.
- Toda regra distribuída tem dispositivo legal, vigência e fonte (teste sobre todos os pacotes).

### H4: Cobertura visível
- O funil (frase da etapa), o Dossiê (cartões e memória de cálculo) e "Entender esta linha" mostram
  quantos itens ficaram sem dados ou fora da vigência, separados dos conferidos.

### H5: Segurança e identificação
- CSV: `=HYPERLINK(...)` sai como `'=HYPERLINK(...)`; `-12,50` sai igual.
- CNPJ `12ABC34501DE35` é formatado como `12.ABC.345/01DE-35`.
- `SECURITY.md` lista a 0.2.x como suportada e descreve os controles.

### H6: Tabela honesta
- **Dado** uma etapa com mais linhas do que as carregadas, **então** a tabela avisa que busca,
  filtros e ordenação valem só para as linhas carregadas e oferece "Carregar mais".

## Constitution Check
- Art. I (determinismo, Decimal, rastreabilidade): ✅ nada de rede, IA ou aleatoriedade; Decimal
  preservado; motivo de exclusão explícito.
- Art. II/III (segurança e privacidade): ✅ CSV protegido; máscara de CPF mantida antes da proteção.
- Art. IV (modularidade): ✅ a conferência saiu do `executor.py` (de 1.076 para cerca de 880 linhas)
  para `engine/conferencia.py`, uma função pura e testável; condições em `engine/conditions.py`.
- Art. V (regras fiscais): ✅ `dispositivo_legal`, vigência e fonte em todas as regras distribuídas.
- Art. VII (didática): ✅ verbetes "Situação fiscal" (atualizado) e "Vigência da regra" (novo).

## Impacto em fluxos existentes
- Resultados mudam quando havia dado ausente (antes "Conforme"/"Divergente"; agora "Dados
  insuficientes") ou documento fora da vigência (antes conferido; agora excluído com motivo).
- Contagens do funil e do Dossiê podem mudar pelo mesmo motivo. O formato do fluxo salvo não muda.

## Fora de escopo (backlog)
- Precedência e conflito entre regras, status "experimental/oficial" e testes de regra (B-401).
- Paginação e filtros da tabela no servidor (B-302).
- Escolha manual da coluna de data da vigência na interface.
