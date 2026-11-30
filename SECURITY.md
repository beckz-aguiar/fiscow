# Política de Segurança

O Fiscow processa dados fiscais e pessoais. Levamos vulnerabilidades a sério.

## Versões suportadas

| Versão | Recebe correções de segurança |
|---|---|
| 0.1.x (mais recente) | ✅ |
| Anteriores | ❌ Atualize para a versão mais recente |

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

## Controles existentes

Veja a [Constituição do projeto](specs/constitution.md) (Art. II e III) e a
[Spec 0001](specs/changes/0001-hardening-seguranca/spec.md).
