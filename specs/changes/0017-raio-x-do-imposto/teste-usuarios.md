# Teste com usuários — CS-001 da Spec 0017 (protocolo)

- **Status:** Agendado (ainda não realizado). Não bloqueia a entrega técnica.
- **Objetivo:** medir se uma pessoa sem formação fiscal chega ao gráfico do próprio lote em até
  2 minutos na primeira vez e em até 15 segundos nas seguintes, e se entende o que ele mostra.

## Participantes
5 pessoas sem formação contábil ou tributária (ex.: empreendedores, administrativos). Nenhuma deve
ter usado o Fiscow antes.

## Material
- Instalação nova do Fiscow (última versão), modo Essencial.
- Lote fictício de notas (as notas de exemplo do Fiscow ou um lote gerado por
  `scripts/benchmark_raiox.py`). **Nunca notas reais de clientes.**

## Tarefas (sem instruções além da frase da tarefa)
1. "Descubra quanto de ICMS há nestas notas e se ele está certo." — cronometrar até o gráfico.
2. "Mostre uma nota com imposto cobrado a menos e diga qual regra foi usada."
3. "Mostre como ficaria o gráfico se tudo estivesse certo."
4. Repetir a tarefa 1 com outro lote da mesma empresa — cronometrar (meta: até 15 s).

## Registro (por participante)
| Participante | T1 (tempo) | T2 (ok/não) | T3 (ok/não) | T4 (tempo) | Dúvidas e frases ditas em voz alta |
|---|---|---|---|---|---|

## Critério
CS-001 é atingido se pelo menos 4 de 5 participantes concluírem T1 em até 2 minutos e T4 em até 15
segundos. Dúvidas recorrentes viram itens no backlog.
