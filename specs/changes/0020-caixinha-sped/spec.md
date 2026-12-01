# Spec 0020: caixinha "Trazer arquivo SPED" conforme o arquivo, e nome da etapa visível

- **Status:** Implementada (v0.3.3) · **Data:** 2026-12-01
- **Origem:** pedido do usuário: "quando eu arrasto a caixinha de arquivo SPED no canvas, ela já vem
  com o nome 'EFD ICMS/IPI' sem a possibilidade de eu mudar ou de ajustar conforme o arquivo".
- **Prioridade:** P1 (correção de interface; o cálculo já reconhecia a escrituração).

## Problema
1. O cartão mostrava "EFD ICMS/IPI" fixo (título do tipo no modo Especialista), mesmo com um
   arquivo da EFD-Contribuições; o painel ("Arquivo SPED (EFD ICMS/IPI)") e a descrição também.
2. A lista de registros era sempre a da EFD ICMS/IPI: com a EFD-Contribuições, oferecia registros
   que ela não tem (E110, H010) e escondia os dela (A100, F100, M100/M200...).
3. O nome da etapa era editável, mas o campo não parecia um campo (sem borda nem ícone).

## Decisões
- Ao enviar o arquivo (ou usar o exemplo), a caixinha lê o cabeçalho e guarda no config a
  escrituração, a competência e o CNPJ. O cartão mostra "EFD-Contribuições · 03/2026 · 0001-95"; a
  descrição e a base legal acompanham.
- **O nome só muda sozinho enquanto for o automático** ("SPED Fiscal N" ou "SPED <escrituração>
  MM/AAAA"); um nome dado pelo usuário nunca é trocado.
- A lista de registros vem do **mesmo leiaute que a leitura usa** (`GET
  /api/sped/layouts/{escrituração}/registros`): "Mais usados" da escrituração e "Todos os
  registros". Registro que a escrituração não tem volta para o C170 (existe nas duas).
- O cabeçalho do painel de qualquer ferramenta vira o campo **Nome da etapa**, com borda e lápis.
- As etapas que o Raio-X monta a partir do SPED já trazem a escrituração no config.
- Fluxos antigos (sem esses dados no config) continuam abrindo: o cartão mostra "Arquivo SPED" até
  o arquivo ser reconhecido.

## Cenários e testes
| # | Cenário | Teste |
|---|---|---|
| 1 | Arquivo da EFD-Contribuições: nome, cartão, descrição e registro ajustados | `frontend/src/features/sped/caixinha.test.tsx` |
| 2 | Nome dado pelo usuário não é trocado | idem |
| 3 | Lista de registros do leiaute de cada escrituração | idem; `backend/tests/test_raiox_sped.py` |
| 4 | Campo "Nome da etapa" visível e editável | `caixinha.test.tsx` |
| 5 | Fluxo antigo sem os dados da escrituração | `caixinha.test.tsx` |
