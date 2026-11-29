# Proposta 0002: Parser SPED e Explorador visual em árvore

- **Status:** Aprovada para especificação
- **Data:** 2026-11-29
- **Capacidades afetadas:** nova `ingestao-sped`, nova `explorador-sped`

## Problema

Os arquivos da EFD (ICMS/IPI e Contribuições) são TXT com milhares ou milhões de linhas
`|REG|campo|...|`. A relação **pai → filho** entre os registros (por exemplo, a nota C100 e seus
itens C170 e resumos C190) é **implícita**: depende da ordem das linhas e do "nível hierárquico"
descrito no Guia Prático. Hoje:

- o Fiscow só tem `parsers/sped_base.py`, uma leitura linear sem hierarquia e sem nenhum parser concreto;
- para quem não é da área, `|C170|1|000123|...|` não significa nada;
- para o especialista, achar "qual nota tem item sem resumo C190" exige planilha e paciência.

## Proposta

1. **Parser SPED hierárquico e declarativo:** os leiautes oficiais (registro, nível, ocorrência,
   campos, tipos e versão do leiaute) ficam em `layouts/efd_icms_ipi/<versao>.yaml`. O parser monta a
   árvore com uma pilha de níveis e grava, por linha: `linha`, `reg`, `nivel`, `linha_pai`, `bloco`
   e campos nomeados.
2. **Explorador SPED** com três vistas sincronizadas:
   - **Mapa do arquivo** (para o leigo): blocos como cartões ou treemap com contagens em linguagem
     natural ("Bloco C: documentos de mercadorias. 1.240 notas, 8.930 itens").
   - **Árvore navegável** (para os dois públicos): pais e filhos expansíveis, carregamento sob
     demanda e selos de integridade.
   - **Ficha do registro**: cada campo com nome oficial, explicação simples e valor, com trilha de
     navegação `Arquivo › Bloco C › Nota 000123 (C100) › Item 2 (C170)`.
3. **Validações estruturais** visíveis na árvore: filho sem pai, registro fora de ordem, contagem do
   9900 divergente, total do 9999 divergente, soma dos C190 diferente do C100.
4. **Nova caixa no canvas:** "Importar SPED", que entrega tabelas por registro (`C100`, `C170`...)
   já com a coluna `linha_pai`, para uso em filtros, regras e SQL.

## Valor

- **Leigo:** entende *o que tem* no arquivo sem ler o Guia Prático.
- **Especialista:** encontra inconsistências estruturais em segundos e cruza o SPED com o XML.

## Fora de escopo (nesta mudança)

- ECD/ECF (a mesma arquitetura atende depois, com novos leiautes YAML).
- Edição ou correção do arquivo SPED. O Explorador é **somente leitura**.
- Validação completa equivalente ao PVA da Receita. Fazemos apenas as validações estruturais.
