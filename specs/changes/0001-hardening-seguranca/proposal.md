# Proposta 0001: Hardening de segurança e privacidade

- **Status:** Aprovada para especificação
- **Data:** 2026-11-29
- **Capacidades afetadas:** sql-transform, data-lake, ingestao-nfe, api-local, dossie

## Problema

A auditoria inicial do código, feita em 2026-11-29 no commit `4f960e1`, encontrou lacunas que
contrariam a Constituição (Art. II e III). Todas foram verificadas:

| # | Achado | Evidência | Severidade |
|---|---|---|---|
| S1 | **Leitura arbitrária de arquivos via SQL.** O validador usa regex e lista de palavras proibidas, mas funções de tabela do DuckDB como `read_text`, `read_csv`, `read_json` e `read_parquet` com qualquer caminho passam livremente. | Teste manual: `validate_readonly_sql("SELECT content FROM read_text('C:/Windows/win.ini')")` foi aceito e retornou o conteúdo do arquivo. Código em `backend/app/engine/datalake.py:25-58` e `engine/executor.py:447-464`. | **Alta** |
| S2 | **API local sem autenticação nem validação de `Host`.** Qualquer página aberta no navegador pode tentar falar com `127.0.0.1:47615` (DNS rebinding), e o upload `multipart` é uma *simple request* sem preflight de CORS. | `backend/app/main.py` (sem `TrustedHostMiddleware` e sem token); `allow_credentials=True` com `allow_methods=["*"]`. | Alta |
| S3 | **Parser XML com a stdlib.** `xml.etree.ElementTree` não é recomendado para XML não confiável (expansão de entidades). | `backend/app/parsers/nfe_xml.py:5` | Média |
| S4 | **Upload sem limite de tamanho ou de quantidade.** Um lote gigante esgota o disco e a memória. | `backend/app/api/routes.py:141-176` (`await upload.read()` integral) | Média |
| S5 | **CPF misturado com CNPJ.** O campo `cnpj_emit`/`cnpj_dest` recebe o CPF quando o participante é pessoa física, e esse dado pessoal fica sem tratamento diferenciado nem mascaramento. | `backend/app/parsers/nfe_xml.py:171,175` | Média (LGPD) |
| S6 | **Sem retenção.** `runs/` e `uploads/` crescem indefinidamente em `%LOCALAPPDATA%\Fiscow`. | `backend/app/config.py:68-70` | Média (LGPD) |
| S7 | **Caminho absoluto arbitrário aceito via HTTP.** `resolve_data_directory` aceita qualquer pasta absoluta enviada pelo cliente. | `backend/app/config.py:118-141` | Baixa (com S2 corrigido) |
| S8 | **Valores monetários em `Float64`.** Há risco de erro de arredondamento acumulado em totais. | `NFE_SCHEMA` em `nfe_xml.py:14-40` | Média (correção) |
| S9 | **Sem CI nem auditoria de dependências.** Os pacotes usam versão mínima (`>=`), sem lockfile Python. | `backend/pyproject.toml`; não existe `.github/` | Média |

## Proposta

Fechar S1 a S7 com controles impostos pelo próprio runtime (DuckDB, middleware e defusedxml),
e não só por validação textual. Tratar CPF como dado pessoal de primeira classe e criar uma política
de retenção. S8 e S9 entram como tarefas de fundação.

## Valor

- **Especialista:** confiança de que o Fiscow pode ser usado com dados reais de clientes.
- **Leigo:** um "Selo de privacidade" visível ("seus dados não saem deste computador") com
  explicação simples.

## Fora de escopo

- Criptografia em repouso da pasta `runs/` (avaliar em ADR futuro com DPAPI do Windows).
- Assinatura de código do instalador (depende de certificado).
