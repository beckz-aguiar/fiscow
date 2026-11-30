"""Parser determinístico e em streaming da EFD (SPED) com hierarquia pai → filho (Spec 0002).

O pai de cada linha é a linha anterior mais próxima com nível hierárquico menor
(Guia Prático, seção de registros). O algoritmo usa uma pilha de níveis: O(n) em tempo e
memória proporcional à profundidade da árvore, não ao tamanho do arquivo.

O parser não conhece banco de dados: entrega as linhas em lotes a um `sink` e devolve
estatísticas e alertas estruturais. Quem persiste é a engine (`engine/sped_explorer.py`).
"""

from __future__ import annotations

import codecs
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

from app.domain.sped import AlertSeverity, SpedAlert, SpedLayout
from app.parsers.sped_layout import (
    fallback_level,
    field_values,
    format_brl,
    parse_decimal,
)

LineRow = dict[str, Any]
Sink = Callable[[list[LineRow]], None]

DEFAULT_BATCH_SIZE = 50_000
MAX_SPED_FILE_BYTES = 4 * 1024 * 1024 * 1024
MONEY_TOLERANCE = Decimal("0.01")
#: Alertas guardados por tipo; acima disso apenas a contagem (arquivo muito problemático).
MAX_ALERTS_PER_CODE = 1000

# Documento (pai) cujos resumos (filhos) devem somar o valor total
SUM_CHECKS: dict[str, tuple[str, str, str]] = {
    # pai: (filho, campo do filho, campo do pai)
    "C100": ("C190", "VL_OPR", "VL_DOC"),
    "D100": ("D190", "VL_OPR", "VL_DOC"),
}
CANCELLED_SITUATIONS = {"02", "03", "04", "05"}
VALUE_REGS = {"0000", "9900", "9999"}


@dataclass
class _OpenNode:
    linha: int
    reg: str
    nivel: int
    values: dict[str, str] = field(default_factory=dict)
    child_sum: Decimal = Decimal("0")
    child_count: int = 0


@dataclass
class SpedParseStats:
    """Estatísticas e alertas da leitura de um arquivo SPED."""

    total_linhas: int = 0
    header: dict[str, str] = field(default_factory=dict)
    reg_counts: Counter[str] = field(default_factory=Counter)
    block_lines: Counter[str] = field(default_factory=Counter)
    block_open_line: dict[str, int] = field(default_factory=dict)
    oper_counts: Counter[tuple[str, str]] = field(default_factory=Counter)
    declared_9900: dict[str, tuple[int, int]] = field(default_factory=dict)
    alerts: list[SpedAlert] = field(default_factory=list)
    alert_totals: Counter[str] = field(default_factory=Counter)
    encoding: str = "latin-1"

    def add_alert(self, alert: SpedAlert) -> None:
        self.alert_totals[alert.codigo] += 1
        if self.alert_totals[alert.codigo] <= MAX_ALERTS_PER_CODE:
            self.alerts.append(alert)


def _alert(
    stats: SpedParseStats,
    linha: int,
    reg: str,
    codigo: str,
    severidade: AlertSeverity,
    titulo: str,
    explicacao: str,
) -> None:
    if stats.alert_totals[codigo] >= MAX_ALERTS_PER_CODE:
        stats.alert_totals[codigo] += 1  # só conta: evita criar milhões de objetos
        return
    stats.add_alert(
        SpedAlert(
            linha=linha,
            reg=reg,
            codigo=codigo,
            severidade=severidade,
            titulo=titulo,
            explicacao=explicacao,
        )
    )


def _detect_encoding(path: Path) -> str:
    with path.open("rb") as fh:
        head = fh.read(4)
    return "utf-8-sig" if head.startswith(codecs.BOM_UTF8) else "latin-1"


def _close_node(node: _OpenNode, stats: SpedParseStats) -> None:
    check = SUM_CHECKS.get(node.reg)
    if check is None or node.child_count == 0:
        return
    child_reg, _child_field, parent_field = check
    if node.values.get("COD_SIT", "") in CANCELLED_SITUATIONS:
        return
    total = parse_decimal(node.values.get(parent_field, "")) or Decimal("0")
    if abs(total - node.child_sum) > MONEY_TOLERANCE:
        _alert(
            stats,
            node.linha,
            node.reg,
            "SOMA_RESUMO_DIFERENTE",
            "error",
            f"Resumos ({child_reg}) não somam o total do documento",
            (
                f"A soma dos {child_reg} ({format_brl(node.child_sum)}) é diferente do valor "
                f"total do documento ({format_brl(total)}). A diferença de "
                f"{format_brl(abs(total - node.child_sum))} indica item ou resumo faltando "
                "ou valor digitado errado."
            ),
        )


def parse_sped_file(
    path: Path,
    layout: SpedLayout,
    sink: Sink,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> SpedParseStats:
    """Lê o arquivo linha a linha, entrega lotes ao `sink` e devolve estatísticas/alertas."""
    if path.stat().st_size > MAX_SPED_FILE_BYTES:
        raise ValueError("Arquivo SPED maior que o limite de 4 GB.")

    stats = SpedParseStats(encoding=_detect_encoding(path))
    stack: list[_OpenNode] = []
    batch: list[LineRow] = []
    finished = False
    unmapped_seen: set[str] = set()

    with path.open("r", encoding=stats.encoding, errors="replace", newline="") as fh:
        for linha, raw_line in enumerate(fh, start=1):
            line = raw_line.rstrip("\r\n")
            if finished:
                # Conteúdo após o 9999 (ex.: assinatura digital) não faz parte da escrituração
                break
            if not line.strip():
                _alert(stats, linha, "", "LINHA_VAZIA", "warning", "Linha em branco",
                       "O leiaute não permite linhas vazias; o PVA da Receita rejeita o arquivo.")
                continue
            if not (line.startswith("|") and line.endswith("|")) or len(line) < 6:
                _alert(stats, linha, "", "LINHA_MALFORMADA", "error", "Linha fora do padrão",
                       "Toda linha deve começar e terminar com '|' (ex.: |C100|0|1|...|).")
                continue

            parts = line[1:-1].split("|")
            reg = parts[0].strip().upper()
            raw_fields = parts[1:]
            register = layout.register(reg)
            nivel = register.nivel if register else fallback_level(reg)
            bloco = reg[:1]
            stats.total_linhas = linha

            # Fecha os nós que não podem ser pais desta linha
            while stack and stack[-1].nivel >= nivel:
                _close_node(stack.pop(), stats)
            parent = stack[-1] if stack else None

            # Campos nomeados só quando alguma validação precisa deles (desempenho)
            needs_values = (
                reg in SUM_CHECKS
                or reg in VALUE_REGS
                or (reg.endswith("990") and register is not None)
                or (parent is not None and parent.reg in SUM_CHECKS)
            )
            values = field_values(register, raw_fields) if needs_values else {}
            if register is None:
                if reg not in unmapped_seen:
                    unmapped_seen.add(reg)
                    _alert(stats, linha, reg, "REGISTRO_NAO_MAPEADO", "info",
                           "Registro não descrito no leiaute do Fiscow",
                           f"O registro {reg} foi posicionado na árvore pelo padrão do bloco. "
                           "Seus campos aparecem numerados.")
            elif register.pais and (parent is None or parent.reg not in register.pais):
                esperado = " ou ".join(register.pais)
                _alert(stats, linha, reg, "REGISTRO_ORFAO", "error",
                       f"{reg} sem o registro pai {esperado}",
                       f"Este {register.nome.lower()} deveria estar logo abaixo de um {esperado}, "
                       "mas não está ligado a nenhum. No PVA isso é erro de estrutura.")

            # Soma dos resumos (ex.: C190) no documento pai (ex.: C100)
            if parent is not None and parent.reg in SUM_CHECKS:
                child_reg, child_field, _ = SUM_CHECKS[parent.reg]
                if reg == child_reg:
                    parent.child_sum += parse_decimal(values.get(child_field, "")) or Decimal("0")
                    parent.child_count += 1

            stats.reg_counts[reg] += 1
            stats.block_lines[bloco] += 1
            if reg.endswith("001") and len(reg) == 4:
                stats.block_open_line.setdefault(bloco, linha)
            if "IND_OPER" in values and reg in SUM_CHECKS:
                stats.oper_counts[(reg, values["IND_OPER"].strip())] += 1

            if reg == "0000":
                stats.header = {k: v.strip() for k, v in values.items()}
            elif reg.endswith("990") and reg != "9990" and register is not None:
                declared = int(parse_decimal(raw_fields[0] if raw_fields else "") or 0)
                if declared != stats.block_lines[bloco]:
                    _alert(stats, linha, reg, "CONTAGEM_BLOCO_DIVERGENTE", "error",
                           f"Total de linhas do bloco {bloco} não confere",
                           f"O encerramento declara {declared} linha(s), mas o bloco tem "
                           f"{stats.block_lines[bloco]}.")
            elif reg == "9990":
                # QTD_LIN_9 inclui o 9999, que ainda vem depois desta linha
                declared = int(parse_decimal(raw_fields[0] if raw_fields else "") or 0)
                if declared != stats.block_lines[bloco] + 1:
                    _alert(stats, linha, reg, "CONTAGEM_BLOCO_DIVERGENTE", "error",
                           "Total de linhas do bloco 9 não confere",
                           f"O encerramento declara {declared} linha(s), mas o bloco tem "
                           f"{stats.block_lines[bloco] + 1} (incluindo o 9999).")
            elif reg == "9900":
                declared_reg = values.get("REG_BLC", "").strip().upper()
                qtd = int(parse_decimal(values.get("QTD_REG_BLC", "")) or 0)
                stats.declared_9900[declared_reg] = (qtd, linha)
            elif reg == "9999":
                declared_total = int(parse_decimal(values.get("QTD_LIN", "")) or 0)
                if declared_total != linha:
                    _alert(stats, linha, reg, "TOTAL_LINHAS_DIVERGENTE", "error",
                           "Total de linhas do arquivo não confere",
                           f"O registro 9999 declara {declared_total} linhas, mas o arquivo "
                           f"tem {linha}.")
                finished = True

            batch.append(
                {
                    "linha": linha,
                    "reg": reg,
                    "nivel": nivel,
                    "linha_pai": parent.linha if parent else None,
                    "bloco": bloco,
                    "raw": line,
                    "mapeado": register is not None,
                }
            )
            stack.append(_OpenNode(linha=linha, reg=reg, nivel=nivel, values=values))
            if len(batch) >= batch_size:
                sink(batch)
                batch = []

    while stack:
        _close_node(stack.pop(), stats)
    if batch:
        sink(batch)

    _check_9900(stats)
    if not finished:
        _alert(stats, stats.total_linhas, "", "SEM_ENCERRAMENTO", "error",
               "Arquivo sem o registro 9999",
               "O arquivo termina sem o registro de encerramento; pode estar incompleto.")
    return stats


def _check_9900(stats: SpedParseStats) -> None:
    if not stats.declared_9900:
        return
    for reg, (declared, linha) in sorted(stats.declared_9900.items()):
        actual = stats.reg_counts.get(reg, 0)
        if declared != actual:
            stats.add_alert(
                SpedAlert(
                    linha=linha,
                    reg="9900",
                    codigo="CONTAGEM_9900_DIVERGENTE",
                    severidade="error",
                    titulo=f"Contagem do registro {reg} não confere",
                    explicacao=(
                        f"O registro 9900 declara {declared} linha(s) de {reg}, mas o arquivo "
                        f"tem {actual}."
                    ),
                )
            )
    for reg, actual in sorted(stats.reg_counts.items()):
        if reg not in stats.declared_9900:
            stats.add_alert(
                SpedAlert(
                    linha=stats.total_linhas,
                    reg=reg,
                    codigo="REGISTRO_SEM_9900",
                    severidade="warning",
                    titulo=f"Registro {reg} sem contagem no bloco 9",
                    explicacao=(
                        f"Existem {actual} linha(s) de {reg}, mas nenhum 9900 declara essa "
                        "quantidade."
                    ),
                )
            )
