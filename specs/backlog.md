# Backlog, roadmap e estado atual do Fiscow

Documento único de planejamento: substitui um BACKLOG, um ROADMAP e um DEVELOPMENT_STATUS separados
(capítulo 59 do [`PRODUCT_SPECIFICATION.md`](../PRODUCT_SPECIFICATION.md)). A visão de produto está
na especificação; as regras inegociáveis, na [Constituição](constitution.md); o processo, no
[README](README.md). Cada item vira uma mudança em `changes/` antes de ser implementado.

- **Atualizado em:** 2026-12-01
- **Versão publicada:** 0.3.7 (trocar arquivo sem apagar a caixinha, aviso ao fechar, abertura no tema novo) · **Próxima:** a definir

## Estado atual (resumo da auditoria de 2026-11-30)

| Situação | Itens |
|---|---|
| Implementado | Privacidade local (CPF mascarado, retenção, apagar análise, token, `defusedxml`, sandbox SQL), NF-e e SPED (EFD ICMS/IPI e Contribuições), SQLite, ferramentas genéricas, Filtro E/OU, Agregação, Lake Parquet com rota, Dossiê HTML/MD/PDF, Explorador SPED (4 escriturações), Guias SPED (6) com atualização, Reforma Tributária (consulta), glossário, guias de fluxo, desfazer, modos Essencial/Especialista, temas |
| Parcial | Design system, navegação, canvas, tabela, Data Hub, SQL Studio, Tax Wiki, motor de regras, Vaquinha, templates, perfil (uma empresa), salvamento (manual), exportações (CSV/Parquet), segurança corporativa, rastreabilidade, desempenho, acessibilidade, testes |
| Não implementado | Home, busca global/Ctrl+K, profiling, entradas CSV/XLSX/Parquet/JSON, assistente de importação, Join, Union, Conciliação, modelo de dados fiscal, catálogos, Achados, materialidade, dashboards, explorador de documentos, projetos, parâmetros, lote, calculadoras |
| Bloqueado (externo) | Assinatura do instalador (certificado de code signing) |

## Prioridades

P0 corrige precisão ou segurança · P1 destrava outras entregas · P2 produtividade · P3 evolução.

## Roadmap

### 0.2.4: Fundamentos (P0) — Spec [0015](changes/0015-conferencia-honesta/spec.md)
| ID | Item | Cap. | Estado |
|---|---|---|---|
| B-201 | Situação `DADOS_INSUFICIENTES`: dado ausente nunca vira zero (motor, parser NF-e, Dossiê) | 26 | Feito |
| B-202 | Vigência aplicada pela data do documento, com motivo nos Excluídos | 24, 27 | Feito |
| B-203 | `fonte` obrigatória nos pacotes distribuídos; vigências revisadas; fim de PIS/COFINS em 2026 | 24 | Feito (início do PIS cumulativo a confirmar) |
| B-204 | Cobertura visível: conferidos × sem dados × fora da vigência no funil e no Dossiê | 26 | Feito |
| B-205 | CSV protegido contra injeção de fórmulas | 44, 49 | Feito |
| B-206 | Aviso de amostra na tabela + "Carregar mais" | 10 | Feito |
| B-207 | CNPJ alfanumérico na formatação do perfil | 39 | Feito |
| B-208 | `SECURITY.md` atualizado | 49 | Feito |

### 0.2.5: Habilitadores (P1) — Spec [0016](changes/0016-habilitadores/spec.md)
| ID | Item | Cap. | Estado |
|---|---|---|---|
| B-251 | `schema_version` no fluxo salvo + migrações (inclui tornar explícita a união implícita de várias entradas) | 27, 42 | Feito |
| B-252 | Manifesto único de execução (versões de pacotes, guias e app; hashes; parâmetros) — Constituição Art. I §3 | 50 | Feito |
| B-253 | Nós como plugins (registro único no lugar do `if/elif`) — mudança 0010 | — | Feito (desvio parcial no [ADR 0001](adr/0001-registro-de-etapas.md)) |
| B-254 | Ligações com portas nomeadas (entrada esquerda/direita) | 15, 16 | Feito no motor; interface junto com o Join |
| B-255 | Testes ponta a ponta e benchmark com dados sintéticos no repositório (`scripts/`) | 51, 54 | Feito (pela API; pela interface exige dependência nova) |
| B-256 | Tipos do frontend gerados do OpenAPI (Constituição Art. IV §5) ou emenda | — | Feito (tipos gerados com openapi-typescript; CI confere) |

### 0.3: Raio-X do imposto (P1, prioridade definida pelo usuário em 2026-11-30) — Spec [0017](changes/0017-raio-x-do-imposto/spec.md)
| ID | Item | Cap. | Depende de |
|---|---|---|---|
| B-321 | Leitura completa dos valores da NF-e e do C170 (PIS, COFINS, IPI, ST, frete, desconto, CRT...) | 12 | Feito (Entrega 1) |
| B-322 | Abas separadas: Guias SPED × Regras tributárias, com endereço por regra | 21, 24 | Feito (Entrega 1) |
| B-323 | Subiu-viu: upload gera a análise sozinho, com até duas perguntas didáticas por empresa | 6, 13 | Feito (Entrega 2) |
| B-324 | Visão Dinheiro (Sankey) ao lado do canvas: escopo, agrupamento, trilha, filtro da tabela | 9, 10 | Feito (Entregas 2 e 3; NF-e e SPED C170) |
| B-325 | Faixa → regra na versão do cálculo (painel por cima) | 24, 27 | Feito (Entrega 2) |
| B-326 | Como está / como deveria ser / comparar; Sankey do item; Dossiê antes e depois | 26, 43 | Feito (Entrega 3) |
| B-327 | Regras de PIS/COFINS para notas (hoje só SPED), com fonte e vigência | 23, 24 | Feito (Entrega 1) |

### 0.3.1: Ajustes pedidos pelo usuário — Spec [0018](changes/0018-ajustes-031/spec.md)
| ID | Item | Cap. | Estado |
|---|---|---|---|
| B-331 | Zoom na visão Dinheiro (ajustar à tela, −/+, Ctrl + roda, arrastar) | 9 | Feito |
| B-332 | Cobertura de regras: ICMS interno das 27 UFs, 4% importados, IPI, ICMS-ST, FCP, ISS e a matriz "O que o Fiscow confere" | 23, 24 | Feito |
| B-333 | Cadastros SPED consolidados (bloco 0 de vários arquivos, competências, mudanças e divergências) | 12, 21 | Feito |
| B-334 | PDF do Dossiê em A4, fundo branco, sem cortes | 43 | Feito |
| B-335 | Tela de inicialização centralizada | 49 | Feito |
| B-336 | Alíquotas por produto (TIPI, TEC, MVA/ST, benefícios), ISS por município, DIFAL | 23, 24 | A fazer |
| B-337 | Cadastros: exportação Parquet para o Data Lake ([Spec 0021](changes/0021-cadastros-no-data-lake/spec.md)) | 12 | Feito (0.3.4) |
| B-338 | Cadastros: registros 0220, 0300/0305 e 0400/0450 | 12 | A fazer |

### 0.3.2: Raio-X com SPED e conciliação — Spec [0019](changes/0019-raiox-sped-e-conciliacao/spec.md)
| ID | Item | Cap. | Estado |
|---|---|---|---|
| B-341 | Entrada do Raio-X aceita TXT do SPED (EFD ICMS/IPI e Contribuições) | 12, 13 | Feito |
| B-342 | Conciliação XML × SPED (C100/C170) na visão Dinheiro | 28 | Feito |
| B-343 | Ferramenta "Conciliar XML × SPED" no canvas e seção no Dossiê | 28, 43 | A fazer |
| B-344 | Conciliação SPED × SPED e com a apuração (C190/E110) | 28 | A fazer |

### 0.4: Produtividade analítica (antiga 0.3, P2)
| ID | Item | Cap. | Depende de |
|---|---|---|---|
| B-301 | Entradas CSV, XLSX e Parquet com assistente de importação | 12, 13 | nova dependência XLSX (aprovar) |
| B-302 | Tabela com paginação, busca e filtros no servidor | 10 | — |
| B-303 | Profiling de colunas (tipos, vazios, distintos, extremos) | 11 | B-302 |
| B-304 | Join | 15 | B-254 |
| B-305 | Union explícita | 16 | Antecipado para a 0.2.5 ("Unir tabelas") |
| B-306 | Exportação XLSX | 44 | dependência XLSX |
| B-307 | Execução parcial e cache por etapa; guias livres durante a execução | 9 | B-252 |
| B-308 | Salvamento automático e recuperação | 42 | B-251 |
| B-309 | Home (no lugar de abrir o demo direto) | 6 | — |
| B-310 | Conciliação (ex.: NF-e × SPED) | 17 | B-304 |

### 0.5 e depois (Fases 2 a 4 da especificação)
| ID | Item | Cap. | Depende de |
|---|---|---|---|
| B-401 | Motor de regras: precedência, conflitos, status oficial/experimental, testes de regra | 24, 25 | B-202 |
| B-402 | Matriz de cobertura tributária | 26 | B-401 |
| B-403 | Catálogos fiscais (CFOP, NCM, CST) | 22 | — |
| B-404 | Achados e materialidade | 31, 32 | B-310, B-402 |
| B-405 | Conferências de CBS/IBS/IS quando as alíquotas estiverem definidas | 37 | B-401 |
| B-501 | Projetos, perfil multiempresa, parâmetros e lote | 38–41 | B-308, B-252, B-307 |
| B-502 | Busca global (Ctrl+K) | 7 | — |
| B-601 | Assinatura do instalador e SBOM | 49 | certificado (externo) |

Mudanças já registradas que continuam valendo: 0011 (desempenho do parser SPED), 0012 (eSocial,
Reinf e e-Financeira em XML), 0013 (bancos de servidor).

## Próximo item
Spec 0018 concluída (0.3.1). Falta o teste com usuários da Spec 0017 (CS-001). Próximos
candidatos: B-336 (DIFAL é a maior lacuna visível no Raio-X), B-337 e a 0.4 (produtividade
analítica).
