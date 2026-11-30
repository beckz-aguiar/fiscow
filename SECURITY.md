# Política de Segurança

O Fiscow processa dados fiscais e pessoais. Levamos vulnerabilidades a sério.

## Versões suportadas

| Versão | Recebe correções de segurança |
|---|---|
| 0.2.x (mais recente) | ✅ |
| 0.1.x e anteriores | ❌ Atualize para a versão mais recente |

## Como relatar uma vulnerabilidade

**Não abra uma issue pública.** Use o recurso
[**Report a vulnerability**](https://github.com/beckz-aguiar/fiscow/security/advisories/new)
(GitHub Private Vulnerability Reporting) e inclua:

- versão do Fiscow e do Windows;
- passo a passo para reproduzir, usando **apenas dados fictícios** (nunca notas fiscais reais);
- impacto esperado (ex.: leitura de arquivos, execução de código, vazamento de dados pessoais).

Prazos-alvo: confirmação em até 5 dias úteis e correção ou mitigação publicada em até 30 dias para
falhas altas ou críticas. Damos crédito a quem relatou, se desejar.

## Escopo

Estão no escopo, entre outros:

- leitura ou gravação de arquivos a partir de consultas SQL ou de arquivos importados (XML, SPED,
  YAML, `.query.json`, Parquet);
- acesso à API local (`127.0.0.1`) por outro site ou programa sem o token da sessão;
- exposição de CPF ou de outros dados pessoais sem mascaramento;
- execução de código a partir de arquivos de entrada.

- injeção de fórmulas em planilhas exportadas (CSV aberto no Excel ou LibreOffice).

## Controles existentes

- **Só local:** a API escuta apenas em `127.0.0.1`, exige o token da sessão e confere os cabeçalhos
  `Host` e `Origin`. Sem telemetria; a rede só é usada quando o usuário pede a atualização dos Guias
  SPED, e apenas para domínios gov.br.
- **Arquivos de entrada:** XML lido com `defusedxml` (sem entidades externas), YAML com
  `yaml.safe_load` + validação Pydantic, limites de tamanho por arquivo e por lote; arquivos enviados
  ficam confinados à pasta de uploads e pacotes de regras só são lidos da pasta de pacotes.
- **SQL do usuário:** só leitura, em conexão DuckDB isolada (sem acesso a arquivos externos nem
  extensões), com tempo e memória limitados.
- **Dados pessoais (LGPD):** CPF mascarado nas telas e exportações (revelar exige ação explícita),
  "Apagar dados desta análise" e retenção automática de 30 dias.
- **Exportações:** CSV com proteção contra injeção de fórmulas (texto iniciado por `=`, `+`, `-`, `@`,
  TAB ou CR recebe um apóstrofo).
- **Distribuição:** `SHA256SUMS.txt` em cada release, auditoria de dependências no CI (`pip-audit` e
  `npm audit`) e Dependabot. O instalador ainda **não é assinado** digitalmente (depende de um
  certificado de code signing); confira o checksum antes de instalar.

Detalhes na [Constituição do projeto](specs/constitution.md) (Art. II e III), na
[Spec 0001](specs/changes/0001-hardening-seguranca/spec.md) e na
[Spec 0015](specs/changes/0015-conferencia-honesta/spec.md).
