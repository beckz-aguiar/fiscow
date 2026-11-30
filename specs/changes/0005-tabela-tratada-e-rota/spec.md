# Spec 0005: Tabela tratada no Lake, rota de tratamento e Dossiê completo (v0.2.0)

- **Status:** Implementada (v0.2.0) · **Data:** 2026-11-30
- **Origem:** objetivos do produto definidos pelo usuário (item 8):
  a) ensinar Tax de forma didática e prática, com foco nos SPEDs (Spec 0004);
  b) o Dossiê completo e didático de uma análise;
  c) criar a tabela tratada dentro do Lake;
  d) ter a rota de tratamento da tabela tratada.

## Histórias

### H1: Salvar a tabela tratada no Lake como passo do fluxo (P1)
1. **Dado** a nova caixa "Salvar tabela tratada", **Quando** executo o fluxo, **Então** o resultado da
   caixa anterior é gravado em Parquet no Data Lake, com CPF mascarado.
2. A tabela ganha um arquivo de **rota de tratamento** ao lado (`<tabela>.rota.json`).

### H2: Rota de tratamento (P1)
1. **Dado** uma tabela tratada, **Então** a rota registra, em ordem: arquivos de origem (nome e
   SHA-256), cada caixa percorrida (o que faz, configuração, regras e versão dos pacotes, entradas,
   saídas e excluídos), data, versão do Fiscow e identificador da execução.
2. **Dado** o Data Lake, **Quando** abro uma tabela, **Então** vejo a rota como uma linha do tempo
   didática.
3. Reexecutar o mesmo fluxo sobre os mesmos arquivos gera a mesma rota (exceto data e id).

### H3: Dossiê completo (P1)
1. O Dossiê inclui a rota de tratamento, as tabelas tratadas publicadas e um glossário dos termos usados.

## Requisitos
- **RF-001**: A rota é gerada a partir do grafo executado (somente o caminho até a caixa de saída).
- **RF-002**: A rota não contém dados de documentos, apenas metadados (Constituição, Art. II).
- **RF-003**: Nome da tabela validado (`[a-z0-9_]`), sem sobrescrever silenciosamente: a versão
  anterior é substituída e a rota registra a data.
