# PROJETO FISCOW — EVOLUÇÃO PARA UMA PLATAFORMA DE TAX DATA & ANALYTICS

## 1. Seu papel neste projeto

Atue simultaneamente como um profissional sênior de:

- Engenharia de Software;
- Arquitetura de Software;
- Engenharia de Dados;
- Data Analytics;
- Tax Technology;
- Product Management;
- Product Design;
- UX/UI Design;
- Segurança da Informação;
- Quality Assurance;
- Documentação Técnica.

Você será responsável por evoluir o Fiscow, considerando sua arquitetura existente, suas funcionalidades atuais e sua proposta de longo prazo.

Não quero apenas sugestões conceituais, protótipos visuais, telas estáticas ou exemplos de código isolados. Quero implementações reais, funcionais, integradas, testadas, documentadas e adequadas ao uso diário da aplicação.

As funcionalidades descritas neste documento representam a visão de evolução do produto. Antes de implementar qualquer uma delas, verifique se já existe integralmente ou parcialmente no código-fonte.

Quando existir, evolua a implementação existente em vez de criar uma funcionalidade redundante.

---

## 2. Contexto e propósito do Fiscow

O Fiscow é uma aplicação desktop voltada à análise, exploração, transformação, interpretação e revisão de dados tributários brasileiros.

Seu propósito é unir cinco grandes pilares:

1. Data Analytics: exploração, preparação e transformação de dados.
2. Tax Analytics: cruzamentos, conferências e análises tributárias.
3. Tax Intelligence: identificação de riscos, inconsistências e potenciais oportunidades fiscais.
4. Tax Education: ensino contextualizado de conceitos tributários.
5. Tax Audit: rastreabilidade, fundamentação legal, documentação e reprodução dos resultados.

A visão estratégica é transformar o Fiscow em um **Tax Analytics Studio**, especializado no contexto tributário brasileiro.

O Fiscow não deve ser apenas um visualizador de arquivos fiscais, uma ferramenta de ETL genérica, um repositório de legislação ou um sistema de conferência de impostos.

Ele deve integrar essas experiências em um único ambiente, permitindo que o usuário aprenda conceitos tributários enquanto realiza análises reais.

A experiência ideal é que o usuário consiga:

- Importar dados recebidos de um cliente;
- Compreender a estrutura das informações;
- Aprender o significado dos campos fiscais;
- Verificar a qualidade dos dados;
- Preparar e padronizar informações;
- Cruzar diferentes fontes;
- Executar conferências tributárias;
- Investigar divergências;
- Consultar fundamentação legal;
- Registrar premissas e conclusões;
- Gerar evidências e relatórios;
- Reutilizar a metodologia em outros projetos.

O Fiscow deve apoiar análises tributárias, mas nunca apresentar seus resultados como substitutos de uma validação profissional especializada.

---

## 3. Persona principal

A principal persona do Fiscow é um analista de dados da área de Tax, Tax Technology ou Tax Data & Analytics de uma Big Four ou de outra grande consultoria tributária.

Esse profissional pode possuir conhecimentos intermediários ou avançados em:

- Python;
- SQL;
- Excel;
- Power Query;
- Power BI;
- Alteryx;
- Databricks;
- Bancos de dados;
- ETL;
- Engenharia de Dados;
- Estatística;
- Data Quality;
- Automação de processos.

Entretanto, não necessariamente possui conhecimentos avançados em:

- Legislação tributária brasileira;
- Escriturações fiscais;
- SPED;
- ICMS;
- IPI;
- PIS e COFINS;
- IRPJ e CSLL;
- Retenções;
- Classificações fiscais;
- Apuração de tributos;
- Reforma Tributária.

Não presuma que conhecimento técnico em dados equivale a conhecimento tributário.

O usuário pode saber construir um JOIN complexo em SQL, mas não saber quais registros do SPED devem ser cruzados, qual é a granularidade correta ou quais condições tributárias precisam ser consideradas.

O Fiscow deve preencher essa lacuna.

Outras personas secundárias incluem:

- Analistas fiscais;
- Contadores;
- Auditores;
- Consultores tributários;
- Estudantes;
- Gestores financeiros;
- Especialistas em Tax Technology;
- Revisores técnicos.

A aplicação deve continuar acessível a essas personas, sem sacrificar a produtividade do usuário avançado.

---

## 4. Diretrizes obrigatórias de desenvolvimento

Antes de iniciar as implementações:

1. Analise integralmente a estrutura do repositório.
2. Identifique a stack tecnológica utilizada.
3. Analise o frontend, backend, motor de execução, armazenamento, parsers e componentes.
4. Identifique as funcionalidades existentes.
5. Consulte a documentação e o guia do usuário.
6. Identifique componentes reutilizáveis.
7. Identifique dependências entre funcionalidades.
8. Analise os testes existentes.
9. Identifique riscos de regressão.
10. Elabore um plano incremental de implementação.

Não reinicie o projeto do zero.

Não substitua frameworks, bibliotecas, motores de processamento ou arquiteturas existentes sem justificativa técnica concreta.

Não descarte funcionalidades existentes.

Não remova comportamentos que já funcionam apenas para simplificar a implementação.

Não crie soluções provisórias que pareçam funcionais, mas que utilizem dados fixos ou resultados simulados fora do ambiente de demonstração.

Não adicione botões sem comportamento implementado.

Não utilize informações tributárias fictícias como regras reais.

Não faça alterações destrutivas em dados ou arquivos do usuário.

Não sobrescreva alterações locais de desenvolvimento que não foram realizadas por você.

Mantenha compatibilidade com fluxos e configurações das versões anteriores, sempre que possível. Quando houver mudanças incompatíveis, implemente migrações versionadas e documentadas.

Priorize:

- Código modular;
- Baixo acoplamento;
- Reutilização;
- Manutenibilidade;
- Tipagem consistente;
- Testabilidade;
- Performance;
- Segurança;
- Acessibilidade;
- Rastreabilidade;
- Precisão tributária.

Utilize os padrões existentes no projeto quando forem adequados. Caso identifique problemas arquiteturais, documente-os e proponha melhorias incrementais.

---

# PARTE I — EXPERIÊNCIA DO USUÁRIO E INTERFACE

## 5. Identidade visual e Design System

Preserve a identidade visual atual do Fiscow.

Mantenha:

- O logotipo;
- A paleta de cores existente;
- Os tons de verde, marrom e creme presentes na marca;
- A Vaquinha Guia;
- A linguagem amigável;
- Os temas claro e escuro.

Não descaracterize a marca para tornar o software mais corporativo.

O objetivo é alcançar uma aparência profissional, moderna, acolhedora e tecnicamente sofisticada.

Crie ou consolide um Design System com:

- Tokens de cores;
- Tokens de espaçamento;
- Tipografia;
- Tamanhos de fontes;
- Bordas;
- Elevação e sombras;
- Ícones;
- Componentes de formulário;
- Botões;
- Tooltips;
- Dropdowns;
- Modais;
- Tabelas;
- Cards;
- Estados de execução;
- Mensagens de erro;
- Estados vazios;
- Indicadores de carregamento.

Evite estilos duplicados e valores visuais espalhados pelo código.

Diferencie as cores de identidade visual das cores semânticas.

As cores semânticas devem representar sucesso, alerta, erro, informação e estados neutros.

Nunca utilize exclusivamente cores para transmitir significado. Utilize também textos, ícones ou outros indicadores acessíveis.

A interface deve funcionar adequadamente em monitores convencionais, notebooks, telas de alta resolução e ambientes Windows com diferentes configurações de escala.

---

## 6. Implementação da Home

Crie uma tela inicial que funcione como central de trabalho.

O fluxo fictício de demonstração deve continuar disponível, mas não precisa ser aberto automaticamente em todas as sessões.

A Home deverá apresentar:

### Ações principais

- Novo projeto;
- Novo fluxo;
- Abrir projeto;
- Abrir fluxo existente;
- Importar dados;
- Explorar documento fiscal;
- Consultar conhecimento tributário;
- Abrir biblioteca de templates.

### Projetos recentes

Apresente informações como:

- Nome do projeto;
- Cliente;
- Competência;
- Tipo de análise;
- Última modificação;
- Status;
- Última execução.

### Atividades recentes

Exiba:

- Últimos fluxos executados;
- Últimos documentos explorados;
- Últimas consultas SQL;
- Achados recentes;
- Relatórios gerados.

### Aprendizagem

Inclua recomendações discretas de conteúdos, tutoriais e trilhas práticas.

Permita que o usuário configure qual tela deseja visualizar ao abrir a aplicação:

- Home;
- Último projeto;
- Estúdio;
- Explorador;
- Outra seção disponível.

Implemente estados vazios úteis para usuários que ainda não possuem projetos.

---

## 7. Reestruturação da navegação

Organize as funcionalidades em uma arquitetura de informação clara.

A estrutura conceitual desejada é:

### Workspace

- Início;
- Projetos;
- Estúdio;
- Explorador;
- Data Hub;
- SQL Studio;
- Achados;
- Dashboards;
- Relatórios.

### Conhecimento

- Tax Wiki;
- Academia;
- Biblioteca de Templates;
- Calculadoras;
- Reforma Tributária;
- Catálogos Fiscais.

### Administração

- Configurações;
- Segurança e privacidade;
- Atualizações;
- Diagnóstico técnico;
- Sobre.

Implemente uma navegação global recolhível, preservando o máximo de espaço útil para o Estúdio.

Não sobrecarregue o menu principal com módulos ainda não implementados.

A estrutura deverá crescer conforme as funcionalidades forem disponibilizadas.

Implemente breadcrumbs quando houver navegação hierárquica.

Crie uma busca global capaz de localizar:

- Projetos;
- Fluxos;
- Ferramentas;
- Tabelas;
- Colunas;
- Consultas SQL;
- Conceitos tributários;
- Registros SPED;
- Códigos fiscais;
- Regras;
- Templates;
- Achados.

Implemente uma paleta de comandos, preferencialmente acessível por Ctrl+K.

---

## 8. Evolução dos modos Essencial e Especialista

Preserve a proposta dos modos existentes, mas desacople conhecimento técnico de dados e conhecimento tributário.

O usuário deverá poder configurar independentemente:

### Conhecimento em dados

- Iniciante;
- Intermediário;
- Avançado.

### Conhecimento tributário

- Iniciante;
- Intermediário;
- Avançado.

Um usuário avançado em SQL e iniciante em tributação deverá conseguir utilizar todas as ferramentas técnicas avançadas sem perder as explicações tributárias detalhadas.

Permita personalizar:

- Nomenclatura amigável ou técnica;
- Exibição dos nomes oficiais dos campos;
- Quantidade de explicações contextuais;
- Densidade da interface;
- Disponibilidade de recursos avançados;
- Visibilidade da Vaquinha Guia;
- Exibição de fundamentos legais.

Quando possível, apresente o nome amigável acompanhado do nome técnico.

Exemplo:

Base de cálculo do ICMS  
ICMS.vBC

Essas preferências devem afetar exclusivamente a apresentação e a experiência de uso, nunca os resultados dos cálculos ou a aplicação das regras fiscais.

---

## 9. Evolução do canvas do Estúdio

Transforme o Estúdio em um ambiente visual de ETL robusto e produtivo.

Utilize como referências conceituais ferramentas como Alteryx e editores visuais de pipelines, sem copiar suas identidades visuais.

Implemente ou aperfeiçoe:

- Zoom;
- Pan;
- Minimapa;
- Seleção múltipla;
- Copiar e colar múltiplas ferramentas;
- Duplicação;
- Desfazer e refazer;
- Grade magnética;
- Alinhamento automático;
- Distribuição horizontal e vertical;
- Busca dentro do canvas;
- Agrupamento de ferramentas;
- Contêineres;
- Anotações;
- Favoritos;
- Ferramentas recentes;
- Inserção de uma ferramenta entre conexões existentes;
- Desativação temporária de etapas;
- Subfluxos reutilizáveis;
- Modo tela cheia;
- Painéis redimensionáveis e recolhíveis.

Os contêineres devem permitir organizar etapas por objetivo, como:

- Entrada;
- Preparação;
- Data Quality;
- Conciliação;
- Conferência tributária;
- Consolidação;
- Saída.

Cada ferramenta deverá apresentar informações relevantes sobre sua execução:

- Status;
- Quantidade de registros de entrada;
- Quantidade de registros de saída;
- Registros excluídos;
- Registros com erro;
- Tempo de execução;
- Alertas relevantes;
- Indicador de resultados desatualizados.

Aplique cores por categoria de ferramenta, mantendo a semântica de status separada.

### Execução de fluxos

Implemente, conforme a arquitetura permitir:

- Executar fluxo completo;
- Executar até determinada ferramenta;
- Executar a partir de determinada ferramenta;
- Executar etapas selecionadas;
- Cancelar execução;
- Reutilizar resultados intermediários válidos;
- Identificar quais etapas precisam ser recalculadas.

Se uma configuração, entrada, versão de regra ou dependência mudar, invalide corretamente o cache das etapas afetadas.

Não reutilize resultados antigos como se fossem atuais.

Implemente processamento assíncrono para que a interface continue responsiva durante operações demoradas.

Permita alternar entre abas e consultar resultados já disponíveis durante uma execução, desde que isso seja seguro.

---

## 10. Evolução da tabela de dados

A tabela deverá funcionar como uma ferramenta de exploração analítica, não apenas como uma prévia de resultados.

Implemente:

- Congelamento de colunas;
- Reordenação de colunas;
- Ocultação de colunas;
- Redimensionamento;
- Seleção múltipla de células;
- Seleção múltipla de linhas;
- Cópia para o Excel;
- Busca global;
- Filtros por tipo de dado;
- Ordenação por múltiplas colunas;
- Formatação condicional;
- Agrupamentos;
- Presets de filtros;
- Presets de visualização;
- Estatísticas de seleção;
- Exportação dos registros selecionados;
- Exportação dos resultados filtrados;
- Modo tela cheia;
- Visualização comparativa;
- Paginação ou virtualização;
- Tabelas dinâmicas simplificadas.

Preserve os recursos existentes de resultantes, excluídos, integridade, explicação de campos e rastreabilidade.

Sempre diferencie claramente:

- Registros totais;
- Registros filtrados;
- Registros atualmente visualizados;
- Registros selecionados.

Não apresente estatísticas calculadas sobre uma amostra como se representassem toda a base.

Permita salvar uma configuração de tabela para reutilização posterior.

---

## 11. Data Profiling

Crie uma funcionalidade de perfilamento de dados integrada ao Estúdio, Data Hub e tabelas.

Para cada coluna, apresente, conforme seu tipo:

- Tipo de dado;
- Quantidade de registros;
- Quantidade de valores preenchidos;
- Quantidade de nulos;
- Quantidade de vazios;
- Quantidade de valores distintos;
- Duplicidades;
- Valores mais frequentes;
- Distribuição;
- Mínimo;
- Máximo;
- Média;
- Mediana;
- Desvio padrão;
- Percentis;
- Valores potencialmente atípicos.

Para campos fiscais, adicione validações contextuais.

Exemplos:

- CFOP existente no catálogo aplicável;
- NCM vigente na competência analisada;
- CST compatível com o formato esperado;
- CNPJ estruturalmente válido;
- Chave de acesso com formato válido;
- Datas dentro do período;
- Códigos sem correspondência em cadastros.

Diferencie validade estrutural, validade cadastral e validade tributária.

Um NCM existente no catálogo não significa automaticamente que a classificação da mercadoria está correta.

Permita clicar sobre um problema identificado e acessar os registros correspondentes.

As estatísticas devem ser calculadas eficientemente, utilizando processamento sobre a base completa ou amostragem explicitamente identificada.

---

# PARTE II — ENGENHARIA E ANÁLISE DE DADOS

## 12. Expansão das entradas de dados

Amplie os formatos de entrada suportados.

### Arquivos tabulares

- CSV;
- TXT delimitado;
- XLSX;
- XLS, quando viável;
- Parquet;
- JSON.

### Bancos de dados

Preserve o suporte existente ao SQLite.

Avalie a implementação de:

- DuckDB;
- SQL Server;
- PostgreSQL;
- Oracle;
- ODBC;
- DSN;
- Outras fontes corporativas autorizadas.

As conexões devem ser somente leitura por padrão.

Credenciais não devem ser armazenadas em texto puro nos fluxos, logs ou arquivos de configuração.

### Documentos fiscais

Evolua progressivamente a cobertura de:

- NF-e;
- NFC-e;
- CT-e;
- NFS-e;
- Eventos fiscais;
- Documentos relacionados.

Considere as diferenças de leiaute, versões, municípios, padrões nacionais e particularidades documentais.

### Escriturações

Evolua o suporte operacional para:

- EFD ICMS/IPI;
- EFD-Contribuições;
- ECD;
- ECF;
- EFD-Reinf;
- e-Financeira.

Não confunda disponibilidade de conteúdo didático com suporte operacional completo.

Implemente uma matriz interna de cobertura por escrituração, versão, registro, evento e funcionalidade.

### Importação de pastas

Permita:

- Leitura recursiva de subpastas;
- Seleção de múltiplos diretórios;
- Filtros por extensão;
- Importação de arquivos compactados com segurança;
- Identificação de arquivos repetidos;
- Detecção de arquivos já processados;
- Inventário dos arquivos recebidos.

Proteja a extração de arquivos compactados contra caminhos maliciosos, arquivos excessivamente grandes e expansão descontrolada.

---

## 13. Assistente de importação

Crie um assistente para fontes tabulares capaz de detectar ou configurar:

- Encoding;
- Separador;
- Delimitadores;
- Cabeçalhos;
- Planilha de origem;
- Intervalos;
- Linhas ignoradas;
- Tipos de dados;
- Formatos de datas;
- Separadores decimais;
- Separadores de milhares;
- Valores ausentes;
- Colunas com tipos inconsistentes.

Apresente uma prévia antes da importação.

Permita corrigir automaticamente sugestões de tipos, sem alterar o arquivo original.

Preserve zeros à esquerda em identificadores.

Nunca converta automaticamente CNPJ, CPF, NCM, CFOP, chaves de acesso ou códigos internos em valores numéricos quando isso puder destruir informação.

Registre as decisões de importação na rastreabilidade do fluxo.

---

## 14. Novas ferramentas de ETL

Implemente as ferramentas abaixo de forma modular, utilizando a arquitetura de execução existente ou evoluindo-a quando necessário.

### Prioridade máxima

- Join;
- Union;
- Conciliação;
- Data Profiling;
- Validação de dados;
- Entrada Excel/CSV/Parquet;
- Saída XLSX.

### Prioridade alta

- Unique;
- Lookup;
- Multi-Join;
- Pivot;
- Unpivot;
- Conditional Split;
- Split de colunas;
- Tratamento de datas;
- Contagem distinta;
- Agrupamentos avançados;
- Fórmulas envolvendo múltiplas linhas;
- Window Functions;
- Sample.

### Evolução posterior

- Expressões regulares;
- Fuzzy Matching;
- Subfluxos;
- Macros reutilizáveis;
- Execução de Python e R, somente mediante arquitetura de segurança adequada.

Todas as ferramentas devem possuir:

- Nome amigável;
- Nome técnico;
- Ícone;
- Descrição;
- Configuração;
- Validação;
- Exemplos de uso;
- Estados de execução;
- Mensagens de erro acionáveis;
- Resultado tabular;
- Rastreabilidade;
- Testes automatizados.

Não implemente uma ferramenta apenas visualmente. Ela precisa integrar-se ao motor de execução e ao formato de persistência dos fluxos.

---

## 15. Join visual e auditável

Implemente uma ferramenta de Join que aceite múltiplas entradas, inicialmente duas.

A interface deverá permitir selecionar:

- Base esquerda;
- Base direita;
- Uma ou mais chaves de relacionamento;
- Tipos de Join;
- Colunas de saída;
- Tratamento de nomes repetidos;
- Tratamento de valores nulos;
- Conversões explicitamente autorizadas.

Disponibilize saídas independentes:

- L: registros exclusivos da esquerda;
- J: registros correspondentes;
- R: registros exclusivos da direita.

Suporte INNER JOIN, LEFT JOIN, RIGHT JOIN e FULL OUTER JOIN, diretamente ou pela composição dessas saídas.

Identifique a cardinalidade:

- Um para um;
- Um para muitos;
- Muitos para um;
- Muitos para muitos.

Antes ou durante a execução, apresente alertas sobre:

- Duplicidade de chaves;
- Tipos incompatíveis;
- Chaves ausentes;
- Granularidades incompatíveis;
- Possível multiplicação de registros;
- Possível duplicação de valores financeiros.

Apresente, quando configurado:

- Contagem de registros antes e depois;
- Valores financeiros antes e depois;
- Quantidade de correspondências;
- Quantidade de registros sem correspondência;
- Distribuição das chaves duplicadas.

Preserve a origem de cada linha resultante em ambas as bases.

Exemplo didático:

O usuário está tentando relacionar itens de NF-e a registros agregados do SPED somente pela chave de acesso. O Fiscow deve explicar que o relacionamento pode multiplicar valores e sugerir agregar a base de itens ou revisar as chaves.

Não realize correções de granularidade silenciosamente.

### Critérios de aceite

- Cruzamentos 1:1 produzem resultados corretos.
- Cruzamentos 1:N e N:1 preservam as multiplicidades esperadas.
- Cruzamentos N:N apresentam alertas.
- Registros exclusivos são acessíveis independentemente.
- Chaves nulas seguem comportamento explícito e testado.
- O resultado mantém rastreabilidade das duas origens.

---

## 16. Union

Implemente uma ferramenta capaz de empilhar múltiplas bases.

Permita:

- União por nome de coluna;
- União por posição;
- Mapeamento manual;
- Conversões de tipos;
- Criação de colunas ausentes;
- Identificação da origem;
- Tratamento de colunas incompatíveis.

Apresente diferenças de esquema entre as bases.

Nunca descarte colunas ou converta tipos com perda de informação sem apresentar o comportamento ao usuário.

Permita utilizar a Union para consolidar arquivos de diferentes competências e estabelecimentos.

---

## 17. Ferramenta de conciliação

Crie uma ferramenta dedicada à conciliação de bases.

Ela deverá permitir:

- Selecionar duas fontes;
- Definir chaves;
- Selecionar campos comparáveis;
- Definir tolerâncias absolutas;
- Definir tolerâncias percentuais;
- Definir granularidades;
- Comparar valores monetários;
- Comparar datas;
- Comparar códigos;
- Comparar status.

Classifique os resultados em:

- Correspondência exata;
- Correspondência dentro da tolerância;
- Divergência;
- Somente na origem A;
- Somente na origem B;
- Chave duplicada;
- Dados insuficientes;
- Comparação não aplicável.

Disponibilize comparação lado a lado dos valores.

Preserve diferenças positivas e negativas separadamente, além da diferença líquida.

Não utilize apenas a diferença líquida como indicador, pois divergências podem se compensar e ocultar problemas.

Crie templates específicos de conciliação para:

- XML × SPED;
- XML × ERP;
- ERP × SPED;
- Documentos × apuração;
- Escrituração original × retificadora;
- Contabilidade × informações fiscais.

---

## 18. Modelo de dados fiscal nativo

Crie progressivamente uma camada de dados fiscal padronizada.

O usuário deve continuar tendo acesso aos campos originais e aos registros das fontes.

A camada padronizada deve facilitar análises entre documentos com estruturas diferentes.

Considere entidades como:

- Empresas;
- Estabelecimentos;
- Competências;
- Participantes;
- Produtos;
- Documentos fiscais;
- Itens de documentos;
- Tributos;
- Eventos fiscais;
- Escriturações;
- Registros;
- Apurações;
- Ajustes;
- Créditos;
- Obrigações.

Para cada entidade, documente:

- Granularidade;
- Chaves primárias;
- Chaves de relacionamento;
- Cardinalidade;
- Origem;
- Campos originais;
- Transformações;
- Tipos de dados;
- Vigência.

Não force todas as fontes a uma única granularidade.

Preserve cabeçalhos, itens, resumos analíticos e apurações em estruturas adequadas.

### Mapeamento fiscal

Crie um catálogo de correspondências entre campos.

Exemplos:

- Chave NF-e no XML ↔ C100.CHV_NFE;
- Número do documento ↔ C100.NUM_DOC;
- CFOP do item ↔ campos correspondentes do SPED;
- Código de produto ↔ cadastros e registros aplicáveis;
- Base de ICMS ↔ campos de bases fiscais;
- Valor de ICMS ↔ campos de valores fiscais.

Esses relacionamentos são candidatos que precisam considerar a perspectiva do emitente e destinatário, a competência, a granularidade e as condições de escrituração.

Não trate correspondências semânticas como garantias de igualdade.

---

## 19. Evolução do Data Lake para Data Hub

Preserve o armazenamento em Parquet e a rastreabilidade existente.

Organize conceitualmente o armazenamento em camadas:

### Bronze

Dados originais ou representações fiéis das fontes recebidas.

### Silver

Dados tratados, padronizados, relacionados e validados.

### Gold

Dados destinados a análises, indicadores, conciliações, achados e relatórios.

Essa organização não deve obrigar a duplicação física desnecessária de arquivos.

Respeite as políticas de retenção e segurança.

Crie um catálogo com:

- Nome da tabela;
- Descrição;
- Projeto;
- Cliente;
- Competência;
- Granularidade;
- Esquema;
- Colunas;
- Tipos;
- Quantidade de registros;
- Qualidade;
- Origem;
- Última atualização;
- Versão;
- Dependências;
- Rota de tratamento.

Implemente versionamento de resultados quando necessário.

Permita comparar versões de tabelas e identificar registros adicionados, removidos ou alterados.

Permita reutilizar tabelas como fontes de novos fluxos.

---

## 20. SQL Studio

Crie um ambiente dedicado à exploração SQL.

Integre-o ao Data Hub, às fontes disponíveis e aos catálogos fiscais.

Implemente:

- Editor SQL;
- Syntax highlighting;
- Autocomplete;
- Formatação;
- Histórico;
- Favoritos;
- Múltiplas abas;
- Execução de trechos selecionados;
- Esquema das tabelas;
- Prévia de dados;
- Tempo de execução;
- Cancelamento;
- Limites configuráveis de recursos;
- Mensagens de erro detalhadas;
- Exportação;
- Snippets;
- Consultas parametrizadas.

Permita acessar a definição tributária de uma coluna diretamente a partir do editor ou do catálogo.

Crie uma biblioteca de consultas reutilizáveis, como:

- Total de operações por CFOP;
- Perfil de alíquotas por NCM;
- Análise por CST;
- Identificação de duplicidades;
- Conciliação de documentos;
- Evolução mensal dos valores tributários.

Quando tecnicamente viável, permita converter consultas SQL em ferramentas do canvas e visualizar a representação SQL de transformações visuais.

Preserve o isolamento e as restrições de leitura existentes.

Não permita acesso arbitrário ao sistema de arquivos ou a recursos externos por meio de funções SQL não autorizadas.

---

# PARTE III — CONTEÚDO E INTELIGÊNCIA TRIBUTÁRIA

## 21. Tax Wiki

Evolua os Guias SPED para uma base de conhecimento tributária integrada.

Preserve o conteúdo existente e organize-o em categorias:

- Tributos;
- Regimes tributários;
- Obrigações acessórias;
- Documentos fiscais;
- Escriturações;
- Registros;
- Campos;
- Códigos fiscais;
- Apuração;
- Créditos;
- Retenções;
- Benefícios;
- Legislação;
- Reforma Tributária;
- Relacionamentos entre dados fiscais.

Cada página deverá apresentar:

1. Definição simples.
2. Explicação técnica.
3. Contexto de aplicação.
4. Exceções relevantes.
5. Exemplos práticos.
6. Campos envolvidos.
7. Registros relacionados.
8. Granularidade.
9. Erros comuns.
10. Possíveis análises.
11. Base legal.
12. Fonte oficial.
13. Vigência.
14. Data da última revisão.
15. Limitações.

Crie hiperlinks internos entre conceitos.

Por exemplo, ao consultar CFOP, permita navegar para:

- CST;
- ICMS;
- Operações internas;
- Operações interestaduais;
- NF-e;
- C170;
- C190;
- Templates de análise.

Permita acessar conteúdos da Wiki sem perder a configuração ou o contexto atual do Estúdio.

O conteúdo didático não deve depender exclusivamente de conexão com a internet.

---

## 22. Catálogos fiscais

Crie um módulo centralizado de consulta de códigos fiscais.

Inclua progressivamente:

- CFOP;
- NCM;
- CEST;
- CST de ICMS;
- CST de IPI;
- CST de PIS;
- CST de COFINS;
- CSOSN;
- CNAE;
- cClassTrib;
- Classificações IBS/CBS;
- Códigos de ajustes de apuração;
- Naturezas de receitas;
- Códigos de benefícios fiscais;
- Outros catálogos pertinentes.

Cada catálogo deverá possuir:

- Código;
- Descrição oficial;
- Descrição didática;
- Categoria;
- Vigência inicial;
- Vigência final;
- Fonte;
- Versão;
- Informações complementares.

Permita buscar por código, descrição, sinônimos e competência.

Permita utilizar esses catálogos como tabelas auxiliares nos fluxos.

Não presuma que a existência de um código no catálogo confirma sua correta utilização tributária.

---

## 23. Expansão das conferências tributárias

Evolua progressivamente as conferências existentes.

### ICMS próprio

- Alíquotas;
- Bases de cálculo;
- CFOP;
- CST;
- Operações internas;
- Operações interestaduais;
- Reduções de base;
- Isenções;
- Diferimentos;
- Benefícios fiscais;
- Ajustes de apuração.

### ICMS-ST

- CEST;
- NCM;
- MVA;
- Base de cálculo;
- Protocolos e convênios;
- Contexto da operação;
- Ressarcimento e complemento, quando aplicável.

### DIFAL e FCP

- Contexto da operação;
- UF de origem e destino;
- Tipo de destinatário;
- Bases;
- Alíquotas;
- Hipóteses de incidência;
- Vigência.

### IPI

- NCM;
- TIPI;
- CST;
- Enquadramento;
- Bases;
- Alíquotas.

### PIS e COFINS

- Regimes cumulativo e não cumulativo;
- Débitos;
- Créditos;
- Bases;
- Operações monofásicas;
- Alíquota zero;
- Suspensão;
- Isenções;
- Naturezas de receita;
- Hipóteses de creditamento;
- Exclusões e ajustes aplicáveis.

### IRPJ e CSLL

- Conciliação contábil-fiscal;
- Regimes de apuração;
- Adições;
- Exclusões;
- Compensações;
- Relacionamentos ECD × ECF;
- Análise dos controles aplicáveis.

### ISS e retenções

- Serviços;
- Municípios;
- Local de incidência;
- Retenções;
- IRRF;
- CSRF;
- INSS;
- Conciliação com escriturações e eventos.

### IBS, CBS e Imposto Seletivo

- Classificações;
- Bases;
- Campos documentais;
- Alíquotas;
- Regimes específicos;
- Regras de transição;
- Conferências compatíveis com a competência.

A implementação deve ocorrer por pacotes pequenos, com escopo delimitado, documentação, fontes oficiais e testes.

Não considere um tributo integralmente suportado apenas porque algumas de suas regras foram implementadas.

---

## 24. Motor de regras tributárias

O motor tributário é um componente crítico do produto.

Não implemente regras com base apenas em uma alíquota genérica.

Considere, quando aplicável:

- Competência;
- Vigência legal;
- Regime tributário;
- Estabelecimento;
- UF;
- Município;
- Tipo de operação;
- Produto;
- NCM;
- CFOP;
- CST;
- Destinatário;
- Finalidade;
- Benefícios;
- Regimes especiais;
- Exceções;
- Disponibilidade de dados.

Cada regra deverá possuir uma estrutura versionada com:

- Identificador único;
- Nome;
- Descrição;
- Categoria;
- Tributo;
- Escopo;
- Fontes compatíveis;
- Campos necessários;
- Condições;
- Exceções;
- Fórmula;
- Tolerância;
- Severidade;
- Precedência;
- Vigência inicial;
- Vigência final;
- Fundamentação legal;
- Fonte oficial;
- Versão;
- Status de revisão;
- Casos de teste.

Implemente suporte a precedência entre regras e identificação de conflitos.

Não permita que duas regras incompatíveis sejam aplicadas silenciosamente ao mesmo cenário.

Diferencie regras oficiais, regras personalizadas e regras experimentais.

Regras experimentais não devem produzir conclusões fiscais definitivas.

---

## 25. Editor visual de regras

Crie uma interface de edição de regras tributárias integrada ao motor existente.

Permita:

- Selecionar o tributo;
- Selecionar os campos envolvidos;
- Criar condições;
- Combinar condições com E e OU;
- Criar exceções;
- Definir fórmulas;
- Definir alíquotas;
- Definir tolerâncias;
- Definir vigência;
- Registrar fundamentação legal;
- Definir prioridade;
- Definir severidade;
- Executar testes;
- Visualizar amostras;
- Comparar versões.

Apresente uma descrição em linguagem natural da regra configurada.

Permita importar e exportar regras em formato estruturado, preservando compatibilidade com o mecanismo existente.

Implemente validação de sintaxe e segurança.

Uma regra inválida não deve substituir a última configuração válida.

Alterações em regras padrão devem ser tratadas como customizações versionadas, sem destruir a regra original.

---

## 26. Classificação dos resultados fiscais

Não classifique automaticamente toda diferença como erro tributário.

Utilize status distintos:

- Conforme a regra testada;
- Divergência;
- Requer investigação;
- Dados insuficientes;
- Não aplicável;
- Regra não mapeada;
- Fora do escopo;
- Erro técnico de execução.

Diferencie:

- Erro estrutural;
- Problema de qualidade;
- Divergência matemática;
- Divergência tributária potencial;
- Risco fiscal;
- Oportunidade fiscal;
- Achado confirmado.

Uma alíquota diferente da referência pode decorrer de benefício fiscal, redução de base, isenção, diferimento, particularidades da operação ou informações ainda não disponíveis.

O sistema deve explicar quais condições foram avaliadas e quais não puderam ser avaliadas.

### Cobertura

Calcule indicadores de cobertura:

- População recebida;
- População elegível;
- População fora do escopo;
- População efetivamente testada;
- População conforme;
- População divergente;
- População com informações insuficientes;
- População sem regra mapeada.

Defina explicitamente os denominadores utilizados.

Não apresente uma população parcialmente testada como integralmente validada.

---

## 27. Versionamento legal e temporal

Todas as análises tributárias devem considerar a legislação aplicável ao período analisado.

Uma análise histórica não deve utilizar automaticamente uma regra recente incompatível com a competência.

Implemente versionamento de:

- Leiautes;
- Regras;
- Catálogos;
- Fundamentações;
- Parâmetros;
- Fluxos;
- Resultados.

Cada execução deve registrar as versões efetivamente utilizadas.

Utilize fontes oficiais, conforme o tema:

- Portal SPED;
- Receita Federal;
- Portal Nacional da NF-e;
- Portal Nacional do CT-e;
- Portal Nacional da NFS-e;
- CONFAZ;
- SEFAZ estaduais;
- Legislação publicada oficialmente;
- Órgãos responsáveis pela regulamentação aplicável.

Verifique fontes e datas antes de implementar conteúdo tributário.

Nunca invente leis, artigos, alíquotas, decisões ou obrigações.

Não transforme automaticamente conteúdo extraído de um novo guia em regra operacional aprovada.

Implemente um processo de:

1. Obtenção da fonte.
2. Identificação das alterações.
3. Validação do conteúdo.
4. Implementação.
5. Testes de regressão.
6. Revisão.
7. Publicação versionada.

Quando uma regra depender de interpretação especializada ainda não validada, sinalize essa limitação e mantenha a regra como experimental ou não disponível para conclusões definitivas.

---

# PARTE IV — EXPERIÊNCIA DIDÁTICA

## 28. Evolução da Vaquinha Guia

Preserve a mascote, suas características visuais e sua identidade.

Transforme a Vaquinha Guia em uma assistente contextual integrada ao produto.

A assistente deverá compreender o contexto da interface, como:

- Ferramenta selecionada;
- Coluna selecionada;
- Registro SPED;
- Documento fiscal;
- Tipo de tributo;
- Mensagem de erro;
- Regra aplicada;
- Divergência encontrada;
- Template em utilização.

Inicialmente, implemente essa experiência de maneira determinística, utilizando a base de conhecimento local.

Exemplos:

### Ao selecionar um registro C190

Explicar sua finalidade, granularidade, relação com o C100 e diferenças em relação ao C170.

### Ao selecionar uma coluna NCM

Explicar o conceito, a possibilidade de consultar o catálogo e análises relacionadas.

### Ao configurar um Join

Explicar cardinalidade, granularidade e possíveis riscos de duplicação.

### Ao identificar uma divergência

Apresentar hipóteses de investigação, informações faltantes, fundamentos e próximos passos.

### Ao identificar um erro

Explicar o motivo e orientar como corrigir a configuração.

A assistente deve ser discreta, opcional e não intrusiva.

Evite pop-ups recorrentes, animações excessivas e interrupções.

Permita abrir conteúdos aprofundados sem abandonar a análise.

---

## 29. Fiscow Academy

Crie um ambiente de aprendizagem prática.

Diferencie a Academy dos templates profissionais.

Organize trilhas como:

- Fundamentos tributários;
- Conceitos de NF-e;
- Introdução ao SPED;
- EFD ICMS/IPI;
- EFD-Contribuições;
- ECD;
- ECF;
- EFD-Reinf;
- Conciliação fiscal;
- ICMS;
- PIS e COFINS;
- Data Quality fiscal;
- SQL aplicado a Tax;
- Reforma Tributária.

Cada aula deverá possuir:

- Objetivo;
- Explicação;
- Exemplo;
- Base sintética;
- Fluxo de demonstração;
- Exercício;
- Resultado esperado;
- Feedback;
- Conceitos relacionados;
- Fundamentação, quando aplicável.

Implemente acompanhamento local de progresso.

Crie exercícios que ensinem erros comuns, como:

- Duplicação de valores por Join;
- Mistura de granularidades;
- Soma incorreta de valores de cabeçalho;
- Tratamento inadequado de nulos;
- Uso de regras fora da vigência;
- Interpretação incorreta de divergências.

As bases didáticas devem ser claramente identificadas como fictícias.

---

## 30. Biblioteca de templates profissionais

Crie uma biblioteca de fluxos reutilizáveis e parametrizáveis.

Organize os templates por finalidade:

### Integridade

- Documentos duplicados;
- Documentos cancelados;
- Lacunas de numeração;
- Integridade cadastral;
- Documentos ausentes.

### Conciliação

- XML × SPED;
- ERP × SPED;
- XML × ERP;
- Documentos × apuração;
- Escrituração original × retificadora.

### Revisão tributária

- ICMS;
- PIS e COFINS;
- IPI;
- ICMS-ST;
- DIFAL;
- FCP;
- Retenções;
- Créditos;
- Ajustes fiscais.

### Analytics

- Perfil tributário;
- Perfil por fornecedor;
- Perfil por produto;
- Séries temporais;
- Materialidade;
- Distribuição de alíquotas;
- Análise por NCM, CFOP, CST e UF.

### Reforma Tributária

- Diagnóstico de prontidão;
- Cobertura de classificações;
- Consistência dos campos;
- Simulação de cenários.

Cada template deverá informar:

- Objetivo;
- Arquivos necessários;
- Parâmetros;
- Escopo;
- Granularidade;
- Regras utilizadas;
- Competências suportadas;
- Limitações;
- Resultados esperados;
- Versão.

Permita utilizar templates sem alterar o modelo original.

---

# PARTE V — INVESTIGAÇÃO E TAX INTELLIGENCE

## 31. Central de Achados Fiscais

Crie um módulo dedicado ao gerenciamento de achados tributários.

Divergências identificadas nos fluxos poderão ser convertidas em achados individuais ou agrupados.

Cada achado deverá possuir:

- Identificador;
- Projeto;
- Cliente;
- Estabelecimento;
- Competência;
- Tributo;
- Categoria;
- Descrição;
- Regra de origem;
- Execução de origem;
- Quantidade de registros afetados;
- Materialidade;
- Valor potencial;
- Fundamentação legal;
- Evidências;
- Premissas;
- Limitações;
- Responsável;
- Revisor;
- Comentários;
- Status;
- Conclusão.

Implemente um ciclo de vida:

1. Identificado.
2. Em investigação.
3. Aguardando documentação.
4. Em revisão.
5. Confirmado.
6. Descartado.
7. Incluído no relatório.
8. Encerrado.

Preserve o histórico de alterações.

Um achado descartado deve manter sua justificativa.

Permita reavaliar descartes quando regras, competências, circunstâncias ou evidências mudarem.

---

## 32. Materialidade e priorização

Crie mecanismos de classificação dos achados por:

- Impacto financeiro potencial;
- Quantidade de registros;
- Frequência;
- Recorrência;
- Criticidade;
- Qualidade da evidência;
- Urgência;
- Complexidade da investigação.

Diferencie claramente:

- Valor divergente;
- Exposição potencial;
- Oportunidade potencial;
- Valor confirmado;
- Valor efetivamente recuperado;
- Valor não estimado.

Não presuma que imposto destacado a maior representa automaticamente um crédito recuperável.

Não presuma que imposto destacado a menor representa automaticamente um débito exigível.

Evite dupla contagem de valores identificados por diferentes regras.

Implemente identificação de possíveis sobreposições entre populações de achados.

---

## 33. Dashboards interativos

Crie um módulo de análise visual integrado ao Data Hub e à Central de Achados.

Disponibilize:

- Indicadores;
- Gráficos de barras;
- Gráficos temporais;
- Pareto;
- Heatmaps;
- Histogramas;
- Distribuições;
- Tabelas dinâmicas;
- Waterfall;
- Rankings;
- Matrizes de risco.

Inclua dimensões fiscais como:

- Competência;
- Tributo;
- Estabelecimento;
- UF;
- Município;
- NCM;
- CFOP;
- CST;
- Produto;
- Fornecedor;
- Categoria de achado.

Implemente filtros e drill-down.

Ao selecionar um indicador, o usuário deverá conseguir acessar a população que originou aquele resultado.

Exiba indicadores como:

- Documentos analisados;
- Itens analisados;
- Cobertura das regras;
- Registros divergentes;
- Registros não testados;
- Exposição potencial;
- Oportunidades potenciais;
- Achados confirmados;
- Achados pendentes.

Não tente reproduzir toda a complexidade de uma ferramenta de BI genérica.

Priorize visualizações úteis à investigação tributária.

---

# PARTE VI — EXPLORADORES E REFORMA TRIBUTÁRIA

## 34. Evolução do Explorador SPED

Preserve a visualização hierárquica existente.

Acrescente modos complementares:

- Árvore;
- Tabela;
- Relacionamentos;
- Comparação.

### Árvore

Preserve registros pais e filhos, navegação, alertas e fichas.

### Tabela

Permita explorar todos os registros de determinado tipo, com filtros e estatísticas.

### Relacionamentos

Permita navegar entre registros relacionados, inclusive quando a relação não corresponde à hierarquia física do arquivo.

Por exemplo:

- C100;
- C170;
- C190;
- 0150;
- 0200;
- Registros de unidades;
- Registros de apuração;
- Outros registros aplicáveis.

Explique cardinalidades e campos de relacionamento.

### Comparação

Permita comparar:

- Escrituração original e retificadora;
- Escriturações de diferentes competências;
- Escriturações de diferentes estabelecimentos, quando apropriado.

Identifique:

- Registros adicionados;
- Registros removidos;
- Registros alterados;
- Campos modificados;
- Diferenças monetárias;
- Mudanças de classificação;
- Diferenças de apuração.

Não utilize apenas o número da linha como identidade de um registro entre arquivos diferentes.

Considere chaves adequadas à estrutura de cada registro.

---

## 35. Integração entre Explorador e Estúdio

Permita selecionar um registro ou uma população no Explorador e enviá-la ao Estúdio.

A ação deverá criar uma entrada ou referência configurada, preservando a origem e os filtros utilizados.

Na direção inversa, permita selecionar um resultado do Estúdio e abrir seu registro original no Explorador.

Essa integração deve funcionar também para resultados de conciliações e achados.

---

## 36. Explorador de documentos fiscais

Crie um visualizador de documentos fiscais com:

- Árvore XML;
- Tags originais;
- Nomes amigáveis;
- Explicações;
- Identificação de grupos tributários;
- Informações do documento;
- Itens;
- Totais;
- Eventos;
- Status;
- Histórico;
- Fundamentações relevantes.

Permita pesquisar tags e valores.

Implemente um decodificador de chaves de acesso.

Diferencie a representação visual do documento de documentos auxiliares oficiais.

Não afirme que um documento está autorizado ou cancelado apenas porque determinados campos existem, quando não houver evidência documental suficiente.

---

## 37. Reforma Tributária Lab

Transforme o conteúdo existente da Reforma Tributária em um ambiente de conhecimento, diagnóstico e simulação.

### Conhecimento

Apresente:

- Conceitos;
- IBS;
- CBS;
- Imposto Seletivo;
- Classificações;
- Regimes específicos;
- Regras de transição;
- Obrigações;
- Mudanças de leiaute;
- Notas técnicas;
- Vigências.

Diferencie normas vigentes, futuras, condicionais e questões ainda pendentes de definição.

### Diagnóstico

Permita verificar:

- Disponibilidade dos novos campos;
- Classificações;
- Compatibilidade de leiaute;
- Dados cadastrais;
- Campos ausentes;
- Operações não mapeadas;
- Prontidão das fontes de dados.

### Simulação

Permita criar cenários com parâmetros explicitamente definidos.

Considere:

- Estabelecimentos;
- Produtos;
- Segmentos;
- Fornecedores;
- Operações;
- Competências;
- Bases de cálculo;
- Alíquotas;
- Hipóteses de créditos;
- Formação de preços;
- Impactos financeiros.

Salve as premissas de cada cenário.

Permita comparar cenários.

Diferencie claramente parâmetros hipotéticos de regras oficiais.

Não apresente simulações simplificadas como apurações legalmente definitivas.

---

# PARTE VII — GESTÃO DE PROJETOS E PRODUTIVIDADE

## 38. Projetos e workspaces

Crie um conceito de projeto superior ao fluxo.

Cada projeto deverá possuir:

- Nome;
- Descrição;
- Cliente;
- Estabelecimentos;
- Período;
- Objetivo;
- Responsáveis;
- Fontes;
- Fluxos;
- Parâmetros;
- Tabelas;
- Consultas;
- Execuções;
- Achados;
- Evidências;
- Relatórios;
- Anotações.

Implemente isolamento de dados entre projetos.

O usuário não deve misturar inadvertidamente informações de clientes diferentes.

Permita arquivar, duplicar e restaurar projetos, respeitando permissões e políticas de retenção.

---

## 39. Perfil fiscal multiempresa e histórico

Evolua o Perfil Fiscal da Empresa para suportar:

- Grupos econômicos;
- Múltiplas empresas;
- Múltiplos estabelecimentos;
- CNPJ;
- Inscrição estadual;
- UF;
- Município;
- CNAE;
- Regime tributário;
- Regimes especiais;
- Características operacionais;
- Histórico de mudanças.

Associe as informações ao período de validade.

Diferencie:

- Informação detectada automaticamente;
- Informação declarada pelo usuário;
- Informação obtida de uma fonte;
- Informação confirmada;
- Informação desconhecida.

Não presuma que o regime tributário pode ser determinado apenas pelos XMLs.

Implemente compatibilidade com CNPJ numérico e alfanumérico conforme as especificações oficiais aplicáveis.

Revise parsers, validações, esquemas, fórmulas, relacionamentos, armazenamento e exportações que atualmente possam assumir um CNPJ exclusivamente numérico.

---

## 40. Fluxos parametrizados

Permita criar parâmetros reutilizáveis.

Exemplos:

- CLIENTE;
- ESTABELECIMENTO;
- COMPETENCIA_INICIAL;
- COMPETENCIA_FINAL;
- PASTA_XML;
- PASTA_SPED;
- REGIME_TRIBUTARIO;
- TOLERANCIA_MONETARIA;
- VERSAO_REGRAS.

Suporte tipos de parâmetro, valores padrão, validações e campos obrigatórios.

Crie um assistente de execução que apresente apenas os parâmetros necessários para utilizar determinado fluxo.

Não exija que o usuário reconfigure manualmente todas as ferramentas a cada execução.

Registre os valores efetivamente utilizados.

---

## 41. Processamento em lote

Permita executar fluxos para múltiplos estabelecimentos, competências e conjuntos de arquivos.

Crie uma fila de processamento com:

- Status;
- Progresso;
- Tempo decorrido;
- Etapa atual;
- Registros processados;
- Erros;
- Cancelamento;
- Reexecução;
- Resultados.

Implemente tratamento de falhas parciais.

Uma competência com erro não deve necessariamente impedir o processamento das demais.

Respeite limites de CPU, memória e armazenamento.

Permita consolidar resultados de diferentes execuções.

Avalie futuramente uma CLI para integração com agendadores e pipelines corporativos autorizados.

---

## 42. Persistência e recuperação

Implemente:

- Autosave;
- Recuperação de sessão;
- Restauração de abas;
- Recuperação após falhas;
- Histórico de execuções;
- Versionamento de fluxos;
- Identificação de alterações não salvas;
- Comparação entre versões;
- Backups, conforme políticas configuradas.

O autosave não deve sobrescrever silenciosamente versões importantes.

Preserve compatibilidade com o formato de fluxo existente.

---

# PARTE VIII — RELATÓRIOS E DOCUMENTAÇÃO

## 43. Evolução do Dossiê Executivo

Preserve o Dossiê existente.

Evolua-o para gerar diferentes tipos de entregáveis:

- Resumo executivo;
- Relatório técnico;
- Working paper;
- Relatório de qualidade de dados;
- Relatório de exceções;
- Relatório de oportunidades;
- Pacote de evidências;
- Relatório de conciliação.

Os relatórios deverão permitir selecionar os módulos incluídos.

### Working papers

Inclua:

- Identificação do projeto;
- Objetivo;
- Escopo;
- Período;
- Fontes;
- População;
- Exclusões;
- Metodologia;
- Premissas;
- Testes;
- Regras;
- Versões;
- Resultados;
- Achados;
- Evidências;
- Limitações;
- Conclusão;
- Responsável;
- Revisor.

Não apresente hipóteses não confirmadas como conclusões definitivas.

---

## 44. Exportações

Preserve os formatos existentes.

Acrescente progressivamente:

- XLSX;
- DOCX;
- Parquet;
- JSON;
- ZIP estruturado.

### Excel

Permita gerar arquivos contendo abas como:

- Resumo;
- Premissas;
- População;
- Qualidade;
- Regras;
- Resultados;
- Divergências;
- Excluídos;
- Evidências;
- Memória de cálculo;
- Fundamentação;
- Glossário.

Formate números e datas adequadamente.

Preserve identificadores como texto quando necessário.

Trate o limite de linhas do Excel, evitando truncamento silencioso.

Para bases muito grandes, ofereça divisão em arquivos ou formatos alternativos.

Proteja exportações tabulares contra formula injection.

Permita exportar:

- Base completa;
- Base filtrada;
- Registros selecionados;
- Agregações;
- Achados.

Implemente personalização de relatórios e identidade visual corporativa quando autorizado.

---

# PARTE IX — FUNCIONALIDADES COMPLEMENTARES

## 45. Calculadoras tributárias

Crie calculadoras independentes do Estúdio.

Inclua progressivamente:

- ICMS;
- ICMS-ST;
- DIFAL;
- FCP;
- IPI;
- PIS e COFINS;
- Retenções;
- Créditos;
- IBS e CBS.

Cada calculadora deve informar:

- Campos necessários;
- Premissas;
- Condições;
- Fórmulas;
- Memória de cálculo;
- Limitações;
- Vigência;
- Fundamentação.

Não permita calcular resultados definitivos quando faltarem informações essenciais.

---

## 46. Ferramentas auxiliares

Implemente progressivamente:

- Calendário tributário;
- Checklists;
- Decodificador de chave de acesso;
- Comparador de arquivos;
- Amostragem;
- Gerador de dados sintéticos;
- Caderno de anotações;
- Favoritos;
- Histórico;
- Biblioteca de consultas;
- Monitor de atualizações legislativas.

A amostragem deverá permitir:

- Amostragem aleatória reproduzível;
- Amostragem estratificada;
- Amostragem por materialidade;
- Definição de seed;
- Registro dos critérios.

O gerador de dados sintéticos deve produzir cenários claramente fictícios, inclusive com erros intencionais para treinamento e testes.

---

# PARTE X — SEGURANÇA, GOVERNANÇA E ARQUITETURA

## 47. Privacidade e processamento local

Preserve o princípio local-first do Fiscow.

Não envie dados fiscais, documentos, resultados, logs ou informações de clientes a serviços externos sem autorização explícita.

Não introduza telemetria silenciosa.

Não utilize dados reais como fixtures públicas ou exemplos de documentação.

Amplie a proteção de:

- CPF;
- CNPJ, quando exigido pela política de confidencialidade;
- Dados pessoais;
- Dados comerciais;
- Valores financeiros;
- Identificadores sensíveis;
- Credenciais.

Implemente políticas de mascaramento configuráveis.

Diferencie mascaramento visual, pseudonimização e exclusão efetiva de dados.

Proteja arquivos temporários, caches, logs, exportações e backups.

---

## 48. Armazenamento compartilhado

O usuário pode utilizar pastas locais, de rede ou sincronizadas.

A interface deve informar claramente as condições de armazenamento identificáveis.

Diferencie:

- Armazenamento local;
- Pasta compartilhada;
- Pasta possivelmente sincronizada;
- Ambiente corporativo gerenciado;
- Condição desconhecida.

Não prometa que dados nunca sairão do computador quando estiverem em uma pasta sincronizada por outro aplicativo.

Permita políticas corporativas que restrinjam destinos de armazenamento e exportação.

---

## 49. Segurança corporativa

Prepare progressivamente o Fiscow para avaliação por equipes de TI e Segurança da Informação.

Implemente ou documente:

- Assinatura digital do instalador;
- Verificação de integridade;
- SBOM;
- Gestão de dependências;
- Análise de vulnerabilidades;
- Atualizações verificadas;
- Isolamento de projetos;
- Controle de acesso, quando aplicável;
- Criptografia em repouso, conforme arquitetura e política;
- Gerenciamento seguro de credenciais;
- Logs de auditoria;
- Políticas de retenção;
- Backups;
- Controle de exportações.

Não oriente o usuário a ignorar políticas corporativas de antivírus, SmartScreen ou segurança.

A assinatura digital real depende de certificado e infraestrutura de assinatura autorizados. Caso ainda não estejam disponíveis, prepare o processo de build, documente a dependência e não simule uma assinatura válida.

---

## 50. Rastreabilidade e auditoria

Preserve a trilha de exclusões, a memória de cálculo e a rota de tratamento.

Amplie a rastreabilidade para suportar:

- Múltiplas fontes;
- Joins;
- Unions;
- Agregações;
- Conciliações;
- Regras;
- Achados;
- Exportações.

Permita navegar de um resultado agregado até a população que o originou.

Cada execução deverá possuir um manifesto com:

- ID da execução;
- Projeto;
- Data e horário;
- Versão do aplicativo;
- Versão do fluxo;
- Versão das regras;
- Versão dos catálogos;
- Parâmetros;
- Arquivos de entrada;
- Hashes;
- Transformações;
- Contagens;
- Resultados;
- Exclusões;
- Exceções;
- Erros;
- Responsáveis;
- Hashes dos resultados relevantes.

Preserve a possibilidade de reprodução das análises.

A rastreabilidade deve ser eficiente e não exigir duplicação desnecessária de toda a base em cada etapa.

---

## 51. Performance e escalabilidade

Considere que projetos de consultoria podem possuir milhões de registros e muitos gigabytes de informações.

Avalie a arquitetura atual antes de definir tecnologias adicionais.

Considere, quando apropriado:

- DuckDB;
- Polars;
- Apache Arrow;
- Parquet;
- Processamento colunar;
- Streaming;
- Processamento em lotes;
- Lazy evaluation;
- Cache;
- Predicate pushdown;
- Processamento em disco;
- Execução incremental.

Não migre o motor existente apenas por preferência tecnológica.

Implemente benchmarks reproduzíveis com bases sintéticas de diferentes tamanhos.

Avalie:

- Tempo de importação;
- Tempo de execução;
- Uso de memória;
- Uso de CPU;
- Tamanho dos resultados;
- Tempo de consultas;
- Tempo de renderização de tabelas.

Evite carregar grandes populações integralmente no frontend.

Utilize virtualização, paginação, processamento no motor e carregamento sob demanda.

Preserve precisão monetária e regras explícitas de arredondamento.

Não utilize aritmética de ponto flutuante inadequada para valores financeiros quando isso puder produzir resultados incorretos.

---

## 52. Acessibilidade

Adote boas práticas de acessibilidade.

Implemente:

- Navegação por teclado;
- Indicadores de foco;
- Labels;
- Tooltips acessíveis;
- Contraste adequado;
- Escala de fonte;
- Compatibilidade com leitores de tela, conforme viabilidade;
- Redução de animações;
- Controle de densidade visual;
- Mensagens claras;
- Indicadores não dependentes exclusivamente de cores.

Teste os temas claro e escuro.

Preserve uma experiência confortável para longas sessões de trabalho.

---

## 53. Inteligência artificial opcional

Não transforme a IA em dependência central do Fiscow.

Uma integração futura poderá auxiliar em:

- Explicação de conceitos;
- Sugestão de SQL;
- Sugestão de fluxos;
- Interpretação de mensagens de erro;
- Busca de documentação;
- Redação de relatórios;
- Sugestão de investigações.

Priorize soluções locais ou ambientes corporativos autorizados.

Separe rigorosamente:

### Motor determinístico

Responsável por cálculos, regras, resultados, conciliações e evidências.

### Assistente de IA

Responsável por sugestões, explicações e apoio à investigação.

A IA não deverá:

- Inventar fundamentações;
- Alterar regras sem revisão;
- Determinar automaticamente créditos recuperáveis;
- Produzir conclusões definitivas sem evidências;
- Enviar dados confidenciais sem autorização;
- Executar SQL ou alterações críticas sem os controles necessários.

O Fiscow deve continuar funcional sem IA.

---

# PARTE XI — QUALIDADE E VALIDAÇÃO

## 54. Testes automatizados

Crie ou amplie testes:

- Unitários;
- Integração;
- End-to-end;
- Regressão;
- Performance;
- Segurança;
- Acessibilidade;
- Migração;
- Reprodutibilidade;
- Regras tributárias.

Utilize fixtures sintéticas.

Inclua cenários de:

- Arquivos válidos;
- Arquivos inválidos;
- Arquivos vazios;
- Campos ausentes;
- Duplicidades;
- Valores nulos;
- Valores negativos;
- Diferentes formatos de data;
- Diferentes encodings;
- Leiautes históricos;
- Valores monetários extremos;
- CNPJ alfanumérico;
- Relacionamentos 1:1, 1:N e N:N;
- Regras conflitantes;
- Regras fora da vigência;
- Dados insuficientes;
- Cancelamento de execução;
- Falhas parciais;
- Recuperação de sessão.

Os testes tributários devem utilizar valores esperados fundamentados e revisáveis.

Não ajuste resultados esperados apenas para fazer um teste passar.

---

## 55. Revisão crítica das funcionalidades atuais

Durante a auditoria inicial, verifique especialmente:

- A abertura automática do fluxo de demonstração;
- A separação entre modos Essencial e Especialista;
- A disponibilidade de entradas tabulares;
- O suporte a subpastas;
- A limitação de tempo das consultas SQL;
- O bloqueio de abas durante execução;
- A persistência das abas;
- A rastreabilidade após agregações;
- O versionamento de regras;
- A política de retenção;
- O perfil fiscal;
- As exportações;
- A segurança do instalador;
- O mascaramento;
- A interpretação das oportunidades fiscais;
- A cobertura real de cada escrituração;
- A interpretação de divergências.

Revise também possíveis falsos positivos.

Exemplos:

- Lacunas de numeração não comprovam isoladamente ausência de documentos.
- Totais de documentos e itens podem exigir consideração de componentes adicionais.
- A ausência de determinados registros SPED pode ser permitida dependendo da operação e do leiaute.
- Um código fiscal válido não comprova sua utilização correta.
- Uma divergência em relação à alíquota geral não comprova irregularidade.
- Informações insuficientes não devem ser convertidas em valores zero ou resultados conformes.

Corrija comportamentos incorretos com base em evidências, preservando testes de regressão.

---

# PARTE XII — ROADMAP DE IMPLEMENTAÇÃO

## 56. Estratégia incremental

Não tente implementar integralmente este documento em uma única alteração massiva.

Organize o desenvolvimento em fases com entregas funcionais independentes.

A numeração das versões abaixo é uma proposta. Adapte-a à estratégia de versionamento existente.

### Fase 0 — Auditoria e preparação

- Analisar a arquitetura;
- Mapear funcionalidades;
- Mapear cobertura tributária;
- Identificar dependências;
- Identificar riscos;
- Consolidar padrões de UI;
- Executar testes existentes;
- Criar backlog;
- Definir estratégia de migração.

### Fase 1 — Fiscow 0.3: Produtividade analítica

Priorize:

- Entrada XLSX, CSV e Parquet;
- Join;
- Union;
- Conciliação;
- Data Profiling;
- Melhorias da tabela;
- Exportação XLSX;
- Execução parcial;
- Cache;
- Autosave;
- Home;
- Compatibilidade com CNPJ alfanumérico;
- Correções críticas de segurança e precisão.

### Fase 2 — Fiscow 0.4: Tax Intelligence

Priorize:

- Catálogos fiscais;
- Tax Wiki;
- Versionamento temporal;
- Editor de regras;
- Cobertura de testes;
- Templates profissionais;
- Central de Achados;
- Vaquinha Guia contextual;
- Modelo fiscal padronizado inicial;
- Expansão das conferências;
- Diagnóstico inicial de IBS/CBS.

### Fase 3 — Fiscow 0.5: Tax Workspace

Priorize:

- Projetos;
- Perfil fiscal multiempresa;
- Fluxos parametrizados;
- Processamento em lote;
- SQL Studio;
- Data Hub;
- Dashboards;
- Working papers;
- Comparador de escriturações;
- Reforma Tributária Lab;
- Academy.

### Fase 4 — Fiscow 1.0: Preparação corporativa

Priorize:

- Conectores corporativos;
- Controle de acesso;
- Revisão formal;
- Colaboração;
- Macros;
- CLI;
- Testes de carga;
- Políticas gerenciadas;
- Auditoria avançada;
- Documentação de TI;
- Distribuição segura.

Segurança, precisão, rastreabilidade e versionamento não devem ser postergados quando forem pré-requisitos das fases anteriores.

---

## 57. Backlog persistente

Crie ou utilize arquivos equivalentes dentro da documentação do repositório, respeitando sua organização existente:

- PRODUCT_VISION.md
- PRODUCT_BACKLOG.md
- ROADMAP.md
- ARCHITECTURE.md
- TAX_COVERAGE.md
- DESIGN_SYSTEM.md
- SECURITY.md
- TEST_STRATEGY.md
- DEVELOPMENT_STATUS.md
- CHANGELOG.md

Esses nomes são sugestões. Não duplique documentos equivalentes.

O backlog deverá conter, para cada item:

- Identificador;
- Título;
- Descrição;
- Objetivo;
- Persona beneficiada;
- Prioridade;
- Dependências;
- Requisitos;
- Critérios de aceite;
- Status;
- Testes;
- Limitações;
- Decisões relevantes.

Utilize prioridades:

- P0: crítica ou indispensável;
- P1: alta;
- P2: importante;
- P3: evolução futura.

Mantenha um registro de decisões arquiteturais quando houver mudanças relevantes.

Atualize o status ao concluir cada implementação.

Não marque uma tarefa como concluída quando houver apenas protótipo, interface, implementação parcial ou testes pendentes.

Esses documentos deverão permitir que novas sessões de desenvolvimento retomem o projeto sem perder contexto.

---

## 58. Definição de pronto

Uma funcionalidade somente poderá ser considerada concluída quando:

1. Os requisitos funcionais estiverem implementados.
2. A interface estiver integrada.
3. O backend ou motor estiver funcional.
4. A persistência estiver funcionando.
5. Os estados de carregamento estiverem implementados.
6. Os estados de erro estiverem implementados.
7. Os estados vazios estiverem implementados.
8. A rastreabilidade estiver preservada.
9. Os testes relevantes estiverem passando.
10. A documentação estiver atualizada.
11. As questões de segurança estiverem avaliadas.
12. A compatibilidade estiver verificada.
13. Não houver regressões conhecidas introduzidas sem registro.
14. Os temas existentes estiverem funcionando.
15. As limitações estiverem documentadas.

Para funcionalidades tributárias, acrescente:

16. Fundamentação oficial verificável.
17. Vigência definida.
18. Escopo explícito.
19. Exceções documentadas.
20. Casos de teste tributários.
21. Revisão especializada registrada quando necessária.

Uma implementação tecnicamente funcional não equivale automaticamente a uma regra tributária validada para produção.

---

## 59. Indicadores de qualidade do produto

Avalie a evolução do Fiscow utilizando:

- Tempo até a primeira análise;
- Tempo de importação;
- Tempo de preparação;
- Tempo de conciliação;
- Tempo de investigação;
- Tempo de documentação;
- Cobertura das regras;
- Taxa de falsos positivos;
- Reprodutibilidade;
- Tempo de execução;
- Uso de memória;
- Reutilização dos fluxos;
- Facilidade de aprendizagem;
- Sucesso na conclusão de tarefas.

Essas medições devem utilizar testes locais, bases sintéticas ou participação voluntária e autorizada de usuários.

Não introduza coleta automática de dados confidenciais.

---

## 60. Procedimento para iniciar o desenvolvimento

A partir deste prompt:

### Primeiro

Inspecione o repositório e identifique o estado real do projeto.

Não se limite à leitura do README. Analise os componentes, módulos, serviços, modelos, parsers, regras, testes, arquivos de configuração e documentação relevantes.

### Segundo

Crie uma matriz de aderência entre o estado atual e os requisitos deste documento.

Classifique cada requisito como:

- Implementado;
- Parcialmente implementado;
- Não implementado;
- Requer correção;
- Requer investigação;
- Bloqueado por dependência externa.

### Terceiro

Defina a ordem de implementação com base em impacto, dependências, esforço, riscos e compatibilidade.

Crie ou atualize o backlog persistente.

### Quarto

Inicie efetivamente as implementações prioritárias.

Não encerre sua atuação apenas apresentando um plano de desenvolvimento.

Implemente uma entrega coerente e funcional por vez.

Antes de realizar mudanças extensas, identifique quais partes da aplicação serão afetadas.

Utilize os testes existentes e acrescente novos testes.

Quando existirem escolhas arquiteturais importantes, adote a solução mais compatível com o projeto e documente a justificativa.

Solicite minha intervenção apenas quando houver uma decisão realmente necessária, dependência indisponível, operação destrutiva, necessidade de credencial ou requisito impossível de determinar com segurança.

### Quinto

Ao finalizar cada etapa, apresente:

- Funcionalidades implementadas;
- Arquivos relevantes modificados;
- Decisões técnicas;
- Testes executados;
- Resultados dos testes;
- Limitações;
- Riscos identificados;
- Próximas tarefas.

Não declare que um teste foi executado se isso não ocorreu.

Não declare que uma funcionalidade está concluída quando ela ainda depende de integração ou validação.

### Sexto

Atualize o backlog e os documentos de continuidade.

Se o contexto da sessão estiver próximo do limite, finalize a unidade de trabalho atual quando possível e registre precisamente:

- O que foi implementado;
- O que está pendente;
- O estado dos testes;
- Os arquivos relevantes;
- As decisões tomadas;
- O próximo item prioritário.

---

## 61. Visão final do produto

A arquitetura conceitual desejada para o Fiscow é:

### Fiscow Studio

ETL visual, transformação, automação e análises tributárias.

### Fiscow Data Hub

Armazenamento, catálogo, qualidade e reutilização de dados.

### Fiscow SQL Studio

Exploração avançada e consultas reutilizáveis.

### Fiscow Explorer

Exploração de documentos, escriturações e relacionamentos.

### Fiscow Findings

Achados, investigações, evidências e revisão.

### Fiscow Tax Wiki

Conhecimento tributário contextualizado.

### Fiscow Academy

Aprendizagem prática.

### Fiscow Tax Lab

Simulações, calculadoras e Reforma Tributária.

### Fiscow Dossier

Relatórios, working papers e documentação.

### Fiscow Core

Motor de execução, regras tributárias, governança, segurança, versionamento e rastreabilidade.

### Vaquinha Guia

Assistência contextual integrada a todo o ecossistema.

Esses nomes representam uma organização conceitual. Não crie serviços independentes ou microserviços desnecessários apenas para reproduzir essa nomenclatura.

A arquitetura técnica deve refletir as necessidades reais do projeto.

O resultado esperado é uma aplicação desktop profissional, didática, modular, segura, escalável e confiável, capaz de acompanhar a rotina de um analista de Tax Data & Analytics desde o recebimento dos dados até a entrega de uma análise tributária documentada.

O Fiscow deve ensinar o usuário não apenas a executar uma análise, mas também a compreender:

- O que está analisando;
- Por que está analisando;
- Quais dados precisa utilizar;
- Como relacionar esses dados;
- Quais regras se aplicam;
- Quais limitações existem;
- Como interpretar o resultado;
- Como defender tecnicamente suas conclusões.

Preserve a essência, a identidade e os diferenciais do Fiscow durante toda a evolução.

Comece agora pela auditoria do repositório, pela matriz de aderência e pela implementação da primeira entrega prioritária.