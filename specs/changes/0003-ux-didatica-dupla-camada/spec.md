# Spec 0003: UX didática em dupla camada

## Personas
- **Ana, auditora tributária (especialista):** quer velocidade, códigos, SQL e controle total.
- **Bruno, sócio de uma indústria (leigo curioso):** quer entender "estou pagando imposto a mais?".
- **Carla, estudante de Ciências Contábeis (aprendiz):** quer aprender fazendo.

## Histórias de usuário

### H1: Modo Essencial × Especialista (P1)
> **Substituída pela [Spec 0025](../0025-uma-experiencia-so/spec.md)** (2026-12-05): os modos foram
> removidos e a apresentação juntou o didático e o técnico.

**Cenários**
1. **Dado** o primeiro uso, **Então** o app pergunta "Como você prefere usar o Fiscow?" e oferece
   *Essencial (estou aprendendo)* ou *Especialista (já trabalho com isso)*. A escolha pode ser
   alterada a qualquer momento na barra superior.
2. **Dado** o modo Essencial, **Então** a paleta mostra rótulos como "Trazer notas fiscais",
   "Separar o que importa", "Conferir impostos", "Resumir" e "Gerar relatório". A caixa SQL fica
   oculta, e um fluxo já salvo com SQL mostra a caixa como "Consulta avançada (somente leitura)".
3. **Dado** qualquer modo, **Então** os números calculados são **idênticos**. Só muda a apresentação
   (Constituição, Art. VII §1).

### H2: Glossário em todo lugar (P1)
**Cenários**
1. **Dado** um termo cadastrado em `content/glossario.yaml`, **Quando** ele aparece em rótulo,
   cabeçalho de coluna, narrativa ou Ficha SPED, **Então** ganha sublinhado pontilhado, e com o mouse
   ou o foco aparece: nome, explicação simples (até 240 caracteres), exemplo e link "fonte oficial".
2. **Dado** a Vaquinha Guia, **Quando** busco "CST", **Então** o glossário aparece entre os resultados.

### H3: Narrativa por caixa (P1)
**Cenários**
1. **Dado** um Filtro executado com 5 entradas, 4 aprovadas e 1 excluída por "NF-e cancelada",
   **Então** o nó mostra "4 de 5 notas seguiram. 1 foi separada: estava cancelada." No modo
   Especialista mostra também `✓ 4 · ✕ 1`.
2. **Dado** uma Regra com divergências, **Então** a frase usa valores em R$ e cita a regra pelo
   título amigável.

### H4: Linhagem do registro (P2)
**Cenários**
1. **Dado** uma linha selecionada na tabela de qualquer caixa, **Quando** clico em "De onde veio?",
   **Então** vejo a sequência de caixas pela qual a linha passou, com o resultado em cada uma e o
   arquivo de origem (nome, hash curto, `chave_nfe`/`n_item` ou linha SPED).
2. **Dado** uma linha da Trilha de Exclusões, **Então** a linhagem para na caixa que a excluiu e
   mostra o motivo e a base legal.

### H5: Funil e composição de valor (P2)
**Cenários**
1. **Dado** a execução concluída, **Então** o painel de dados mostra o funil entrada → aprovados →
   excluídos (por motivo), e clicar em uma barra filtra a tabela.
2. **Dado** uma divergência de ICMS em um item, **Então** "Entender o cálculo" abre uma cascata com
   base, alíquota esperada, alíquota destacada e diferença, cada degrau com a fórmula em texto
   ("18% de R$ 1.000,00 = R$ 180,00").

### H6: Começar sem medo (P1)
**Cenários**
1. **Dado** um canvas vazio, **Então** aparecem 3 cartões de "Trilhas prontas" e o botão "Carregar
   exemplo didático".
2. **Dado** uma Trilha pronta carregada, **Então** cada caixa traz uma anotação explicando o passo.

## Requisitos funcionais
- **RF-001**: Os textos de interface ficam centralizados em `frontend/src/content/` (rótulos por modo,
  narrativas e glossário), sem strings soltas nos componentes novos.
- **RF-002**: A narrativa é gerada por **template determinístico** versionado, nunca por modelo de linguagem.
- **RF-003**: A preferência de modo fica em `localStorage`, com fallback seguro se o armazenamento falhar.
- **RF-004**: Todos os componentes novos atendem a WCAG 2.2 AA (contraste ≥ 4,5:1, foco visível,
  operação por teclado e status com ícone + texto, não só cor).

## Critérios de sucesso
- **CS-001**: Em teste com 5 leigos, pelo menos 4 executam a trilha de exemplo e explicam o resultado
  em menos de 5 minutos, sem ajuda.
- **CS-002**: Pelo menos 90% das colunas do schema NF-e têm verbete no glossário.
