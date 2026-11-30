# Spec 0004: Guias SPED editáveis (v0.2.0)

- **Status:** Implementada (v0.2.0) · **Data:** 2026-11-30
- **Origem:** pedido do usuário (itens 4 e 8a): uma aba "Guias SPED" que mostre de forma visual,
  didática e minimalista as regras e as taxas envolvidas nos SPEDs. As regras devem ser
  **editáveis** e devem ser as mesmas que rodam no fluxo.

## Fontes (carga inicial)

| Documento | Versão | Origem |
|---|---|---|
| Guia Prático da EFD ICMS/IPI | 3.2.2 (11/02/2026) | sped.rfb.gov.br, item 8112 |
| Guia Prático da EFD-Contribuições | 1.35 (18/06/2021) | sped.rfb.gov.br, item 5836 |

A extração é reproduzível por `packaging/extract_guia_sped.py`. O resultado fica versionado em
`rules_packs/guias/*.json` (com o SHA-256 do PDF de origem).

## Histórias

### H1: Aprender o SPED navegando (P1)
**Como** estudante, **quero** uma aba que explique o que é cada SPED, como os blocos se organizam e o
que significa cada registro e campo, **para** entender o arquivo sem ler 362 páginas.

1. **Dado** a aba Guias SPED, **Então** vejo uma visão geral de cada SPED (para que serve, quem entrega,
   blocos) e um mapa visual dos blocos.
2. **Dado** um registro (ex.: C100), **Então** vejo título, descrição oficial, nível, ocorrência,
   registro pai e filhos, a tabela de campos (tipo, tamanho, obrigatoriedade na entrada e na saída) e as
   regras do Guia para cada campo.
3. **Dado** a busca, **Quando** digito "C190" ou "ICMS ST", **Então** encontro registros e campos.

### H2: Editar as regras de validação (P1)
1. **Dado** uma regra reconhecida automaticamente no Guia (valores válidos, soma dos filhos,
   referência a cadastro, maior que zero, data até o fim do período), **Então** ela aparece com o texto
   oficial de origem e um interruptor "ativa".
2. **Quando** desativo uma regra ou mudo a severidade/tolerância e salvo, **Então** o Explorador SPED e a
   caixa "Trazer arquivo SPED" passam a usar a regra editada na próxima abertura do arquivo.
3. **Dado** "Restaurar padrão do Guia", **Então** as edições do usuário são descartadas.

### H3: Editar alíquotas e conferências (P1)
1. **Dado** os pacotes de conferência (ICMS interno, ICMS interestadual, PIS/COFINS, consistência do
   SPED), **Então** cada regra aparece como um cartão: quando se aplica (condições), alíquota esperada,
   tolerância, base legal e vigência.
2. **Quando** edito, adiciono ou removo regras e salvo, **Então** a caixa "Conferir impostos" usa o
   pacote editado na próxima execução, e o Dossiê registra a versão do pacote.
3. O pacote original nunca é sobrescrito: a edição fica em `%LOCALAPPDATA%\Fiscow\rules_packs\` e pode
   ser restaurada.

## Requisitos
- **RF-001**: O leiaute de leitura passa a ser derivado do catálogo do Guia (todos os registros), com
  as explicações amigáveis do leiaute curado aplicadas por cima.
- **RF-002**: O parser detecta automaticamente se o arquivo é EFD ICMS/IPI ou EFD-Contribuições.
- **RF-003**: Regras executáveis têm id estável `REG.CAMPO.tipo`; edições do usuário são guardadas por id.
- **RF-004**: Conferências aceitam qualquer base, valor e alíquota (`campo_base`, `campo_valor`,
  `campo_aliquota`), permitindo conferir ICMS de NF-e e do SPED e PIS/COFINS.
- **RF-005**: Toda edição é validada (Pydantic) antes de salvar; arquivo inválido nunca é gravado.
- **RF-006**: Determinismo: o resultado registra `pack_id@versao` e se a regra veio do padrão ou de
  edição do usuário.

## Fora de escopo
- Validação equivalente ao PVA (só os padrões reconhecidos viram regra executável; o resto é consulta).
- Edição do leiaute (registros, níveis e campos).
- Alíquotas internas de cada UF (variam por estado e produto): ficam como regras editáveis de exemplo.
