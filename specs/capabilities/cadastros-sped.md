# Capacidade: Cadastros SPED consolidados

> Verdade atual do Fiscow (origem: [Spec 0018](../changes/0018-ajustes-031/spec.md), H3).

## O que faz

Junta numa base local única os cadastros do bloco 0 de vários arquivos SPED (EFD ICMS/IPI e
EFD-Contribuições): estabelecimentos (0000/0140), participantes (0150), unidades (0190) e produtos
(0200/0205), competência a competência. Mostra a versão mais recente de cada cadastro, as
competências que faltam, o histórico, **o que mudou** e o que diverge entre as escriturações.

## Regras

- Só leitura, só o bloco 0 (a leitura para no 0990). Arquivo enviado pela interface é apagado
  depois de lido.
- Cada arquivo entra uma vez (SHA-256). Retificadora vale sobre a original; entre iguais, o de
  maior SHA-256 (a ordem de chegada não muda o resultado).
- Mudança: campo diferente da competência anterior na mesma escrituração. Mudança fiscal: NCM, tipo
  do item, EX TIPI, CEST, alíquota, serviço, documento, IE, UF, SUFRAMA, perfil. Divergência: mesmo
  cadastro e competência, valores diferentes entre EFD ICMS/IPI e EFD-Contribuições (só campos que
  as duas têm).
- CPF mascarado por padrão (tela, mudanças e CSV).

## Cenários

| # | Dado / Quando / Então | Teste |
|---|---|---|
| 1 | Dados SPEDs de vários meses, então competências, a que falta, mudanças e divergências aparecem | `backend/tests/test_cadastros_sped.py` |
| 2 | Retificadora vale; repetido não entra; ordem não importa | idem |
| 3 | CPF mascarado salvo pedido | idem |
| 4 | Leituras e gravações em paralelo não falham | idem |
| 5 | Tela: entrada, matriz, lista, histórico e mudanças | `frontend/src/features/cadastros/cadastros.test.tsx` |

| 6 | Enviar para o Data Lake: seis tabelas com rota (SHA-256 dos SPED), CPF mascarado, consultas prontas (Spec 0021) | `backend/tests/test_cadastros_sped.py`, `cadastros.test.tsx` |

## Limites conhecidos
- Não lê 0220, 0300/0305, 0400/0450 nem ECD/ECF.
- No Data Lake, os cadastros são cruzados por SQL; ler uma tabela do Lake dentro de um fluxo do
  Estúdio ainda não existe.
- Base única por instalação (separe por estabelecimento com o filtro).
