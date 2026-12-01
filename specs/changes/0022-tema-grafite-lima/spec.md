# Spec 0022: tema Grafite e lima (rebranding, etapa 1: paleta)

- **Status:** Implementada (v0.3.5) · **Data:** 2026-12-01
- **Origem:** pedido do usuário de um rebranding com "aparência mais moderna e paleta de cores
  melhor". Quatro direções foram comparadas numa página (atual, índigo, petróleo, grafite e lima e
  grafite e laranja); o usuário escolheu **Grafite e lima**, com preferência pelo modo escuro.
- **Prioridade:** P2.

## Problema
A paleta atual (oliva, marrom e creme) disputa com o verde de "conforme" (o botão principal e o
selo de situação são verdes parecidos), passa uma ideia rústica e tem pouco contraste entre fundo,
superfície e bordas.

## Decisões
- Dois presets novos em `brand.config.json`, da família `grafite-lima`: **escuro** (padrão de uma
  instalação nova) e **claro**. A paleta Clássica continua disponível, sem mudança visual.
- **Menu → Aparência** escolhe a paleta (Grafite e lima ou Clássica); o botão de sol/lua continua
  alternando claro e escuro dentro da paleta. Quem já tinha um tema salvo continua com ele.
- Tokens novos e opcionais em `BrandTokens` (temas personalizados antigos continuam válidos):
  - `primaryText`: a cor da marca em textos, ícones, bordas e anéis. No claro do grafite e lima é
    `#4D7C0F` (o lima `#84CC16` como texto sobre branco teria 2,0:1);
  - `onPrimary`: o texto sobre botões cheios na cor da marca (grafite sobre lima).
  - No Tailwind, `text/border/ring/outline-brand-primary` usam `--brand-primary-text`;
    `bg-brand-primary` continua com `--brand-primary`; os botões cheios usam `text-brand-on-primary`.
- **Cores de situação reservadas** (conforme, a mais, a menos), sempre com ícone e rótulo. No claro,
  o verde de "conforme" é `#166534` (contraste 6,4:1 sobre o fundo dele).
- O Dossiê usa a cor de texto da marca; o PDF continua com a paleta de impressão neutra.

## Contraste (WCAG)
Escuro: todos os pares de texto acima de 5,8:1. Claro: texto 17:1, secundário 4,6:1, marca em texto
4,8:1, texto no botão 9,0:1, situações 4,5:1 a 6,4:1. O botão lima contra a superfície branca tem
2,0:1; o botão é identificado pelo texto (9,0:1), e um lima mais fechado (`#65A30D`) é a alternativa
se isso incomodar.

## Fora do escopo (próximas etapas do rebranding)
Tipografia (Inter e JetBrains Mono embutidas), logo simplificado da vaquinha, menos bordas e
espaçamento revisado, capturas do Guia no tema novo.

## Testes
`frontend/src/theme/theme.test.tsx` (padrão, claro/escuro, troca de paleta, tema salvo) e
`backend/tests/test_engine.py` (presets em pares, tokens opcionais validados, Dossiê com a cor de
texto da marca).
