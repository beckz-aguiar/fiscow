# Spec 0021: Cadastros SPED no Data Lake

- **Status:** Implementada (v0.3.4) · **Data:** 2026-12-01
- **Origem:** pedido do usuário para seguir com o próximo passo dos Cadastros SPED (Spec 0018, H3):
  levar a base consolidada ao Data Lake para consultar e cruzar com SQL. Item B-337 (parte
  "exportação Parquet") do backlog.
- **Prioridade:** P1.

## Problema
A base de Cadastros SPED só podia ser vista na própria tela ou exportada em CSV. Não dava para
cruzá-la com outras tabelas (por exemplo, o NCM do cadastro com o NCM das notas), nem compartilhá-la
com a equipe com a origem registrada.

## Decisões
- Botão **Enviar para o Data Lake** na aba Cadastros SPED. Grava, na pasta do Lake escolhida no
  Fiscow (Menu → Data Lake), seis tabelas Parquet:

| Tabela | Conteúdo |
|---|---|
| `cadastros_produtos` | Versão mais recente de cada produto, com primeira e última competência, mudanças e a descrição do tipo do item |
| `cadastros_participantes` | Versão mais recente de cada participante |
| `cadastros_estabelecimentos` | Versão mais recente de cada CNPJ |
| `cadastros_produtos_por_competencia` | Cada produto, competência a competência e por escrituração, com o arquivo de origem |
| `cadastros_participantes_por_competencia` | Cada participante, competência a competência |
| `cadastros_mudancas` | Mudanças entre competências e divergências entre EFD ICMS/IPI e EFD-Contribuições, com código e nome do campo |

- Cada tabela leva a **rota de tratamento**: os arquivos SPED de origem (nome, escrituração,
  competência, CNPJ, SHA-256 e se foi substituído por retificadora), a leitura do bloco 0, a
  consolidação e a montagem da tabela.
- **Consultas prontas** gravadas no Lake (tag `cadastros-sped`): produtos que mudaram de NCM,
  mudanças fiscais por competência, divergências entre escriturações, produtos sem NCM válido e
  produtos por tipo do item.
- **CPF sempre mascarado** no Lake (pode ser pasta compartilhada): a coluna `cpf` entrou na lista de
  colunas pessoais mascaradas pelo Data Lake, e os valores de CPF em `cadastros_mudancas` também.
- Cada envio **substitui** as tabelas (o Lake guarda a foto atual da base); a mesma base gera as
  mesmas tabelas (ordem estável). O identificador da "foto" vem dos SHA-256 dos arquivos. A
  referência da empresa é o nome da matriz (uma raiz de CNPJ = uma empresa).
- O cruzamento com as notas é feito no SQL do Data Lake, com uma tabela tratada das notas publicada
  por um fluxo (exemplo no Guia). Ler uma tabela do Lake dentro de um fluxo do Estúdio continua no
  backlog (B-301), junto com a ferramenta Join (B-304).

## Cenários e testes
| # | Cenário | Teste |
|---|---|---|
| 1 | Envio do exemplo: seis tabelas com as linhas esperadas, rota com os seis arquivos e SHA-256 | `backend/tests/test_cadastros_sped.py` |
| 2 | CPF mascarado nas tabelas de participantes | idem |
| 3 | Consultas prontas no catálogo e rodando no SQL do Lake | idem |
| 4 | Mesmo envio duas vezes: mesmas tabelas | idem |
| 5 | Base vazia: recusa com mensagem; API envia para a pasta pedida | idem |
| 6 | Tela: tabelas explicadas, envio para a pasta escolhida, consultas listadas, "Abrir o Data Lake" | `frontend/src/features/cadastros/cadastros.test.tsx` |
