# Spec 0019: Raio-X com TXT do SPED e conciliação XML × SPED

- **Status:** Implementada (v0.3.2) · **Data:** 2026-12-01
- **Origem:** pedido do usuário: "o Fiscow precisa aceitar não apenas XML, mas TXT também, pois os
  dois são complementares na área tributária". Escolhas do usuário: o TXT é o **SPED (EFD)**; quando
  vierem XML e SPED juntos, **conciliar os dois**.
- **Prioridade:** P1.

## Problema

A entrada do Raio-X ("arraste as notas") só aceitava `.xml`. O motor já lia o SPED (registro C170,
Spec 0017 T-019), mas só num fluxo montado à mão no Estúdio. Foi uma lacuna, não uma decisão: a
Entrega 2 da Spec 0017 começou pelo XML e a ligação do SPED à entrada automática ficou faltando.

Na prática tributária o XML (o documento) e o SPED (a escrituração) se completam: o Fisco cruza os
dois, e uma nota emitida ou recebida que não foi escriturada, ou escriturada com valores
diferentes, é um dos achados mais comuns de uma revisão.

## Decisões

### H1. A entrada aceita XML e TXT do SPED, juntos ou separados
- Arrastar, escolher arquivos ou pasta aceita `.xml` (NF-e) e `.txt` (EFD ICMS/IPI e
  EFD-Contribuições, reconhecidas sozinhas). Outros TXT (ECD, ECF, arquivo que não é SPED) são
  listados como **ignorados, com o motivo**, nunca somem em silêncio.
- O envio pela interface passa a aceitar `.txt` (limite por arquivo igual ao do Explorador SPED,
  4 GB; o limite do lote vale só para os XML).
- A tela diz o que foi recebido: "4 notas (XML) · EFD ICMS/IPI de mar/2026 (12.345.678/0001-95)".

### H2. Só SPED: o Raio-X sai dos itens do SPED (C170)
- **Empresa:** a do registro 0000 (sem pergunta quando há uma só).
- **Regime de PIS/COFINS:** deduzido do registro 0110 da EFD-Contribuições (COD_INC_TRIB 1 = não
  cumulativo, 2 = cumulativo, 3 = os dois, que vira pergunta); sem EFD-Contribuições, é perguntado.
- **Fluxo automático:** uma etapa "Trazer arquivo SPED" (C170) por arquivo da empresa (matriz e
  filiais, pela raiz do CNPJ), **Unir tabelas** quando há mais de um (com a coluna de origem), e as
  conferências do SPED: ICMS (base × alíquota do C170) e PIS/COFINS conforme o regime.
- O gráfico usa **uma escrituração**: a EFD ICMS/IPI quando houver; senão, a EFD-Contribuições
  (as duas juntas contariam o mesmo item duas vezes).
- As conferências passam a ser ligadas aos itens por **(arquivo, linha)**, não só pela linha, porque
  com vários arquivos a mesma linha se repete.

### H3. XML e SPED juntos: Raio-X das notas + conciliação
- O gráfico continua vindo do XML (é o documento, com a composição completa do valor).
- **Conciliação XML × SPED**, por escrituração enviada (EFD ICMS/IPI e/ou EFD-Contribuições), pela
  **chave da NF-e** (C100 CHV_NFE):

| Situação | Quando | O que costuma significar |
|---|---|---|
| ✓ Confere | Nas duas, mesma situação, valores iguais (tolerância de R$ 0,01) | — |
| ≠ Valores diferentes | Nas duas, algum valor diferente | Erro de escrituração ou, na entrada, crédito escriturado menor que o destacado (ex.: uso e consumo) |
| ⚠ Situação diferente | Cancelada num lado e regular no outro | Nota cancelada escriturada como válida, ou o contrário |
| ▲ Só no XML | Nota da empresa, no período dos SPEDs, sem C100 | Nota não escriturada: na saída, receita omitida; na entrada, crédito possivelmente perdido |
| ▼ Só no SPED | C100 com chave sem o XML no lote | Só falta o XML no envio (informativo) |

- **Escopo do "só no XML":** notas em que a empresa (raiz do CNPJ do 0000/0140/C010) é emitente ou
  destinatária e cuja data de emissão está dentro do período das escriturações daquele tipo. Fora
  do período: contadas à parte ("fora do período dos SPEDs"), nunca como erro.
- **Campos comparados (nota):** total do documento (VL_DOC × vNF), mercadorias (VL_MERC × soma de
  vProd), desconto, ICMS, ICMS-ST, IPI, PIS e COFINS. Nota cancelada: compara só a situação.
  **Campo ausente no XML:** confere com R$ 0,00 escriturado (o SPED exige 0,00 quando não há
  valor); com valor escriturado, é diferença. O vazio nunca é somado como zero nos totais.
- **Itens:** quando o SPED tem C170 da nota, compara item a item (NUM_ITEM × nItem): valor do item,
  desconto, ICMS, ICMS-ST, IPI, PIS e COFINS, e aponta itens que só existem num lado. CFOP não é
  comparado: na entrada, o SPED traz o CFOP do destinatário (1/2xxx) e o XML o do emitente (5/6xxx).
- Determinística e local; o resultado fica guardado **na própria execução** (tabelas
  `conciliacao_*` no DuckDB da análise, com o SHA-256 de cada SPED). A conciliação não é uma etapa
  do canvas nesta versão (backlog: ferramenta "Conciliar XML × SPED" no Estúdio).
- **Tela:** na visão Dinheiro, uma alternância **Caminho do dinheiro | Conciliação XML × SPED**
  (só aparece quando há conciliação). Resumo por situação (com ícone e rótulo), lista de notas com
  filtro por situação e escrituração, detalhe com a comparação campo a campo e item a item, a
  orientação de cada situação e exportação CSV.

### H4. Exemplo
"Usar o exemplo" passa a trazer as notas de exemplo **e** uma EFD ICMS/IPI fictícia de mar/2026
da mesma empresa, com diferenças de propósito (gerada por `scripts/gerar_exemplo_conciliacao.py`).

## Cenários e testes

| # | Cenário | Teste |
|---|---|---|
| 1 | Lote com XML, EFD e um TXT que não é SPED: os três tipos são reconhecidos e o ignorado tem motivo | `test_raiox_sped.py` |
| 2 | Só SPED: empresa do 0000, regime do 0110, fluxo com uma etapa por arquivo + Unir + conferências | idem |
| 3 | Só SPED com dois meses: o Sankey liga cada conferência ao item certo (arquivo, linha) | idem |
| 4 | XML + SPED: confere, valores diferentes, situação diferente, só no XML, só no SPED, fora do período | `test_conciliacao.py` |
| 5 | Itens: valor diferente e item só num lado | idem |
| 6 | Determinística: mesma entrada, mesmo resultado; guardada na execução, com os SHA-256 | idem |
| 7 | Upload aceita `.txt` e `.xml` juntos | idem |
| 8 | Tela: entrada aceita TXT, mostra o que recebeu; conciliação com resumo, filtro e detalhe | `frontend/.../conciliacao.test.tsx` |

## Fora do escopo (backlog)
- Ferramenta "Conciliar XML × SPED" no canvas e seção no Dossiê.
- Conciliação SPED × SPED (EFD ICMS/IPI × EFD-Contribuições) e com C190/E110 (apuração).
- NF-e no leiaute TXT do emissor.
