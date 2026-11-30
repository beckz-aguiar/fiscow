# Spec 0001: Hardening de segurança e privacidade

## Histórias de usuário

### H1: SQL do usuário confinado (P0)
**Como** auditor que escreve SQL ou importa uma `.query.json` de um colega, **quero** que a consulta
só enxergue os dados da análise e do Data Lake, **para** que uma query maliciosa ou errada nunca
leia nem grave arquivos do meu computador.

**Cenários**
1. **Dado** uma caixa SQL, **Quando** executo `SELECT * FROM read_text('C:/Windows/win.ini')`,
   **Então** a execução é recusada com a mensagem "Esta consulta tenta acessar arquivos fora da
   análise. Por segurança, o Fiscow só permite consultar as tabelas da análise e do Data Lake." e
   nenhum conteúdo do arquivo aparece.
2. **Dado** o Data Lake, **Quando** executo `SELECT * FROM read_parquet('../../outra_pasta/*.parquet')`,
   **Então** a consulta é recusada.
3. **Dado** uma consulta, **Quando** tento `SET enable_external_access=true` dentro de uma CTE ou
   subconsulta, **Então** a consulta é recusada porque a configuração está travada.
4. **Dado** uma consulta legítima `SELECT cfop, SUM(v_icms) FROM input GROUP BY 1`, **Então** ela
   funciona como hoje.
5. **Dado** uma consulta que demora mais que o limite configurado (padrão de 30 s), **Então** ela é
   interrompida com uma mensagem clara.

### H2: API local acessível só pelo app (P0)
**Como** usuário, **quero** que apenas a janela do Fiscow consiga falar com o motor local, **para**
que um site aberto no navegador não consiga enviar arquivos nem ler resultados.

**Cenários**
1. **Dado** o app aberto, **Quando** uma requisição chega sem o token de sessão válido, **Então** a
   API responde `401` sem detalhes.
2. **Dado** uma requisição com `Host: evil.example`, **Então** a API responde `400`.
3. **Dado** o modo desenvolvimento (`FISCOW_DEV=1`), **Então** o token é lido de variável de
   ambiente e o CORS libera apenas `localhost:5173`.

### H3: XMLs não confiáveis tratados com segurança (P1)
**Cenários**
1. **Dado** um XML com expansão de entidades ("billion laughs") ou entidade externa (XXE),
   **Quando** é importado, **Então** ele é ignorado e aparece no check-up de Integridade como
   "XML inválido ou inseguro" (`XML_UNSAFE`), e o restante do lote segue normalmente.
2. **Dado** um arquivo acima de 10 MB ou um lote acima de 20.000 arquivos ou 2 GB (limites
   configuráveis), **Então** o upload é recusado com uma explicação e uma sugestão de usar
   "Selecionar pasta".

### H4: CPF tratado como dado pessoal (P1)
**Como** auditor, **quero** que os CPFs de pessoas físicas apareçam mascarados por padrão, **para**
cumprir a LGPD ao compartilhar o Dossiê.

**Cenários**
1. **Dado** uma NF-e com destinatário pessoa física, **Quando** é importada, **Então** a coluna
   `cpf_dest` recebe o CPF e `cnpj_dest` fica vazio (o mesmo vale para `cpf_emit`/`cnpj_emit`).
   *Decisão de implementação:* colunas `cpf_*` separadas em vez de `documento_*` + `tipo_*`, o que
   mantém compatíveis os fluxos salvos que filtram por `cnpj_*`.
2. **Dado** a tabela interativa, o Dossiê e o CSV exportado, **Então** o CPF aparece como
   `***.456.789-**`, a menos que a opção "Exibir documentos pessoais completos" esteja ativa. A
   opção vale só para a sessão e o Dossiê registra que ela foi usada.

### H5: Retenção e "Apagar dados" (P1)
**Cenários**
1. **Dado** execuções com mais de N dias (padrão de 30), **Quando** o app inicia, **Então** elas
   são removidas e o usuário vê um aviso discreto.
2. **Dado** uma análise aberta, **Quando** clico em "Apagar dados desta análise" e confirmo,
   **Então** o `.duckdb` da execução e o lote de upload correspondente são removidos.

## Requisitos funcionais
- **RF-001**: Toda conexão DuckDB que executa SQL de usuário DEVE ser criada com o acesso externo
  desabilitado, o diretório permitido limitado à sessão/Lake, o autoload e o autoinstall de extensões
  desabilitados e a configuração travada, **antes** de executar qualquer SQL do usuário.
- **RF-002**: As tabelas do Lake DEVEM ser registradas pelo backend (views criadas antes do
  travamento), e o usuário as referencia só pelo nome.
- **RF-003**: A API DEVE exigir o cabeçalho `X-Fiscow-Token` em todas as rotas `/api/*`, exceto
  `/api/health`.
- **RF-004**: A API DEVE validar o `Host` contra `127.0.0.1:<porta>` e `localhost:<porta>`.
- **RF-005**: Caminhos de origem de dados vindos do cliente só são aceitos de chamadas
  autenticadas pelo token de sessão (RF-003/RF-004); caminhos relativos e `uploads/` são resolvidos
  com contenção (`relative_to`). *Decisão de implementação:* a lista de permissões por diálogo
  nativo foi descartada porque impediria reabrir fluxos salvos com pasta de rede depois de
  reiniciar o app; com o token, nenhum site ou processo sem a sessão consegue apontar caminhos.
- **RF-006**: O parser de XML DEVE usar um parser endurecido e tratar cada arquivo isoladamente.
- **RF-007**: Valores monetários DEVEM usar decimal de precisão fixa: `DECIMAL(18,2)` nos valores
  do documento e fração de alíquota com 8 casas no cálculo do ICMS esperado.
- **RF-008**: Logs NÃO DEVEM conter conteúdo de documento fiscal, CPF, CNPJ completo ou chave de acesso completa.

## Requisitos não funcionais
- **RNF-001**: O overhead de segurança na execução de SQL deve ser menor que 50 ms por consulta.
- **RNF-002**: Testes de regressão de segurança (cenários H1 a H3) ficam em `tests/security/` e
  rodam no CI.

## Privacidade (LGPD)
- **Dados pessoais:** CPF, nome e endereço de pessoa física presentes em NF-e e SPED.
- **Finalidade:** auditoria fiscal da empresa contratante (base legal: art. 7º, II e VI, da LGPD).
- **Minimização:** endereço não é extraído enquanto nenhuma trilha precisar dele.

## Critérios de sucesso
- **CS-001**: 0 bypass nos testes de sandbox SQL, cobrindo no mínimo 15 vetores conhecidos
  (`read_*`, `glob`, `COPY`, `ATTACH`, `INSTALL`, `LOAD`, `SET`, `PRAGMA`, `httpfs`, path traversal e
  comentários `/* */` para esconder palavras-chave).
- **CS-002**: Todos os gates de segurança do CI estão verdes.
