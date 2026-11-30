# Changelog

Todas as mudanças relevantes do Fiscow são registradas aqui.
O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/), e o projeto usa
[Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Não lançado]

## [0.1.1] - 2026-11-29

Veja as [notas da release](docs/releases/v0.1.1.md).

### Adicionado
- Explorador SPED (EFD ICMS/IPI): Mapa do arquivo, árvore pai → filho e Ficha do registro, com
  validações estruturais, busca e navegação por teclado (Spec 0002).
- Leiaute declarativo `layouts/efd_icms_ipi.yaml` e caixa de fluxo "Trazer arquivo SPED".
- Interface em dupla camada (Spec 0003): modos Essencial/Especialista, glossário integrado, frase de
  resultado por caixa, "De onde veio?", "Entender o cálculo", funil de aprovação e trilhas prontas.
- Endpoints de linhagem e de motivos de exclusão.
- Selo de privacidade, "Apagar dados desta análise" e retenção automática de 30 dias.
- CI com ruff, mypy strict, pytest com cobertura, tsc, eslint, vitest, pip-audit e npm audit;
  Dependabot; `SECURITY.md`; lock de dependências do backend.
- Guia do Usuário com capturas de tela e ferramentas para regerá-las.
- Base de Spec-Driven Development (`specs/`) e workflow de release automatizado.

### Alterado
- CPF separado do CNPJ (`cpf_emit`/`cpf_dest`) e mascarado nas saídas (LGPD).
- Valores monetários em `Decimal(18,2)` e ICMS esperado calculado em aritmética decimal.
- "Resumir e somar" soma colunas `VL_*` do SPED e ignora totais de cabeçalho repetidos.

### Segurança
- SQL de usuário em sandbox do DuckDB (sem acesso a arquivos, rede ou extensões, com configuração
  travada) e com tempo limite.
- API local protegida por validação de Host e Origin e por token de sessão; CORS só em desenvolvimento.
- XML lido com `defusedxml`; limites de tamanho e de quantidade nos envios.

## [0.1.0] - 2026-11-29

Primeira versão pública (beta). Veja as [notas da release](docs/releases/v0.1.0.md).

[Não lançado]: https://github.com/beckz-aguiar/fiscow/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/beckz-aguiar/fiscow/releases/tag/v0.1.1
[0.1.0]: https://github.com/beckz-aguiar/fiscow/releases/tag/v0.1.0
