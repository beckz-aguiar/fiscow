# Spec 0014: Aba "Reforma Tributária" nos Guias SPED

- **Status:** Implementada (incluída nos arquivos da v0.2.3, atualizados em 2026-11-30) · **Data:** 2026-11-30
- **Origem:** pedido do usuário: "no Guia de SPED, ter uma aba com a explicação da reforma
  tributária, considerando as novas siglas e o que muda a partir de 2027".

## Decisões
- **Só consulta:** o conteúdo fica em `frontend/src/content/reforma.ts` e não entra no caminho de
  cálculo. Nenhuma regra fiscal nova foi criada: a conferência de CBS, IBS e IS fica para quando as
  alíquotas estiverem definidas, com dispositivo legal, vigência e fonte (regra de specs/constitution.md).
- **Situação explícita:** cada etapa traz "Em vigor", "Previsto em lei" ou "Pendente", a base legal e
  a data de revisão (`REVISADO_EM`). O que depende de decisão (resolução do Senado, conversão de MP,
  regulamentação) aparece em "Ainda em definição" e não como regra definitiva.
- **Fontes oficiais** sempre que possível (Planalto, Receita Federal, Secom, Senado). A MP 1.399/2026
  é citada pelo número e pela data do DOU.
- **Independente do SPED escolhido:** a reforma vale para todas as escriturações.

## Histórias

### H1: Visão geral
- Explica o IVA dual (CBS + IBS), o Imposto Seletivo, o princípio do destino e a não cumulatividade
  plena, com a base legal (EC 132/2023, LC 214/2025 e LC 227/2026).

### H2: Linha do tempo 2026–2033
- 2026 teste (CBS 0,9% e IBS 0,1%, com dispensa de recolhimento para quem cumpre as obrigações
  acessórias); 2027 CBS no lugar de PIS/COFINS (0,1 ponto abaixo da referência), IPI zero fora da ZFM,
  início do IS, IBS 0,1%, opção semestral do Simples; 2028 igual; 2029–2032 ICMS/ISS a 90/80/70/60%;
  2033 fim do ICMS e do ISS.

### H3: Novas siglas
- RTC, IVA dual, CBS, IBS, IS, CGIBS, alíquota de referência, CST IBS/CBS, cClassTrib, split payment,
  cashback, regimes diferenciados e específicos, cada uma com a base.

### H4: O que muda a partir de 2027
- Notas fiscais, PIS/COFINS e EFD-Contribuições, apuração da CBS, EFD ICMS/IPI e crédito amplo.

### H5: Pendências e relação com o Fiscow
- Alíquota da CBS de 2027 (TCU 11,3%, aguardando resolução do Senado), alíquotas do IS (MP 1.399/2026)
  e split payment. O Fiscow ainda não confere CBS, IBS nem IS.

## Critérios de aceite
- Toda etapa, sigla e pendência tem base legal; a alíquota da CBS de 2027 não aparece como definitiva.
- Novos termos com verbete no glossário (CBS, IBS, Imposto Seletivo, CGIBS, cClassTrib, split payment,
  Reforma Tributária do Consumo).
- Links de fonte abrem fora do app e só apontam para domínios oficiais.

## Manutenção
- Revisar quando o Senado fixar a alíquota da CBS de 2027, quando a MP 1.399/2026 for convertida (ou
  perder a validade) e quando a obrigatoriedade do split payment for regulamentada. Atualizar
  `REVISADO_EM`.
