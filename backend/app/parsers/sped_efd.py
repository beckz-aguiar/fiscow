"""Parser determinístico e em streaming de arquivos SPED (EFD ICMS/IPI e EFD-Contribuições).

O pai de cada linha é a linha anterior mais próxima com nível hierárquico menor (Guia Prático,
seção de registros). O algoritmo usa uma pilha de níveis: O(n) em tempo e memória proporcional à
profundidade da árvore, não ao tamanho do arquivo.

As validações são **declarativas e editáveis** (Spec 0004): o parser recebe a lista de regras
efetivas (extraídas do Guia + curadas pelo Fiscow + edições do usuário) e executa as ativas.
O parser não conhece banco de dados: entrega as linhas em lotes a um `sink`.
"""

from __future__ import annotations

import codecs
import re
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

from app.domain.guias import GuiaRegra, SpedKind
from app.domain.sped import AlertSeverity, SpedAlert, SpedLayout
from app.parsers.sped_layout import fallback_level, format_brl, parse_decimal

LineRow = dict[str, Any]
Sink = Callable[[list[LineRow]], None]

DEFAULT_BATCH_SIZE = 50_000
MAX_SPED_FILE_BYTES = 4 * 1024 * 1024 * 1024
#: Alertas guardados por regra; acima disso apenas a contagem (arquivo muito problemático).
MAX_ALERTS_PER_CODE = 1000
_DATE_RE = re.compile(r"^\d{8}$")
_STRUCTURAL = {
    "pai_obrigatorio",
    "contagem_9900",
    "contagem_bloco",
    "total_linhas",
    "linha_malformada",
}
_LINE_RULES = {"valores_validos", "maior_que_zero", "ate_fim_periodo", "referencia"}


def detect_sped_kind(path: Path) -> SpedKind:
    """Tipo de escrituração pelo registro 0000.

    ECD e ECF trazem o identificador no 2º campo ("LECD" / "LECF"); a EFD ICMS/IPI tem DT_INI no
    4º campo e a EFD-Contribuições, no 7º.
    """
    with path.open("rb") as fh:
        first = fh.readline().decode("latin-1", errors="replace").strip()
    parts = first.strip("|").split("|")
    if len(parts) >= 2 and parts[0] == "0000" and parts[1] in {"LECD", "LECF"}:
        return "ecd" if parts[1] == "LECD" else "ecf"
    if len(parts) >= 4 and parts[0] == "0000" and _DATE_RE.match(parts[3] or ""):
        return "efd_icms_ipi"
    if len(parts) >= 7 and parts[0] == "0000" and _DATE_RE.match(parts[6] or ""):
        return "efd_contribuicoes"
    return "efd_icms_ipi"


@dataclass
class _SumCheck:
    rule: GuiaRegra
    parent_idx: int
    child_reg: str
    child_idx: int
    cod_sit_idx: int | None


@dataclass
class _OpenNode:
    linha: int
    reg: str
    nivel: int
    raw_fields: list[str]
    sums: dict[str, Decimal] = field(default_factory=dict)
    seen_children: set[str] = field(default_factory=set)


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
    sped: SpedKind = "efd_icms_ipi"

    def add_alert(self, alert: SpedAlert) -> None:
        self.alert_totals[alert.codigo] += 1
        if self.alert_totals[alert.codigo] <= MAX_ALERTS_PER_CODE:
            self.alerts.append(alert)


def _field_index(layout: SpedLayout, reg: str, campo: str) -> int | None:
    register = layout.register(reg)
    if register is None:
        return None
    names = [c.nome for c in register.campos]
    return names.index(campo) if campo in names else None


class _RuleSet:
    """Regras ativas indexadas por registro para execução rápida linha a linha."""

    def __init__(self, rules: Iterable[GuiaRegra], layout: SpedLayout) -> None:
        active = [r for r in rules if r.ativa]
        self.structural: dict[str, GuiaRegra] = {r.tipo: r for r in active if r.tipo in _STRUCTURAL}
        self.line: dict[str, list[tuple[GuiaRegra, int]]] = {}
        self.sums: dict[str, list[_SumCheck]] = {}
        self.ref_sources: dict[str, list[tuple[str, int]]] = {}
        for rule in active:
            idx = _field_index(layout, rule.registro, rule.campo)
            if idx is None:
                continue
            if rule.tipo in _LINE_RULES:
                if rule.tipo == "referencia":
                    ref_idx = _field_index(layout, rule.registro_ref, rule.campo_ref)
                    if ref_idx is None:
                        continue
                    sources = self.ref_sources.setdefault(rule.registro_ref, [])
                    if (rule.campo_ref, ref_idx) not in sources:
                        sources.append((rule.campo_ref, ref_idx))
                self.line.setdefault(rule.registro, []).append((rule, idx))
            elif rule.tipo == "soma_filhos":
                child_idx = _field_index(layout, rule.filho, rule.campo_filho)
                if child_idx is None:
                    continue
                self.sums.setdefault(rule.registro, []).append(
                    _SumCheck(
                        rule=rule,
                        parent_idx=idx,
                        child_reg=rule.filho,
                        child_idx=child_idx,
                        cod_sit_idx=_field_index(layout, rule.registro, "COD_SIT"),
                    )
                )
        self.children_by_parent: dict[str, set[str]] = {
            parent: {c.child_reg for c in checks} for parent, checks in self.sums.items()
        }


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


def _ymd(ddmmaaaa: str) -> str:
    return ddmmaaaa[4:8] + ddmmaaaa[2:4] + ddmmaaaa[0:2]


def _field(raw_fields: list[str], idx: int | None) -> str:
    return raw_fields[idx].strip() if idx is not None and idx < len(raw_fields) else ""


def _close_node(node: _OpenNode, rules: _RuleSet, stats: SpedParseStats) -> None:
    for check in rules.sums.get(node.reg, []):
        rule = check.rule
        if check.child_reg not in node.seen_children:
            continue
        if (
            rule.ignorar_cod_sit
            and _field(node.raw_fields, check.cod_sit_idx) in rule.ignorar_cod_sit
        ):
            continue
        raw = _field(node.raw_fields, check.parent_idx)
        if not raw:
            continue
        total = parse_decimal(raw) or Decimal("0")
        soma = node.sums.get(rule.id, Decimal("0"))
        if abs(total - soma) > Decimal(str(rule.tolerancia)):
            _alert(
                stats,
                node.linha,
                node.reg,
                rule.id,
                rule.severidade,
                rule.titulo,
                f"A soma de {rule.campo_filho} dos {check.child_reg} ({format_brl(soma)}) é "
                f"diferente de {rule.campo} do {node.reg} ({format_brl(total)}). "
                f"Diferença: {format_brl(abs(total - soma))}.",
            )


def _check_line(
    reg: str,
    linha: int,
    raw_fields: list[str],
    rules: _RuleSet,
    stats: SpedParseStats,
    ref_values: dict[tuple[str, str], set[str]],
) -> None:
    for rule, idx in rules.line.get(reg, ()):
        value = _field(raw_fields, idx)
        if not value:
            continue
        detalhe = ""
        if rule.tipo == "valores_validos" and value not in rule.valores:
            detalhe = f"Valor '{value}' em {rule.campo}; o Guia aceita: {', '.join(rule.valores)}."
        elif rule.tipo == "maior_que_zero":
            number = parse_decimal(value)
            if number is not None and number <= 0:
                detalhe = f"{rule.campo} = {value}; deveria ser maior que zero."
        elif rule.tipo == "ate_fim_periodo":
            fim = stats.header.get("DT_FIN", "")
            if _DATE_RE.match(value) and _DATE_RE.match(fim) and _ymd(value) > _ymd(fim):
                data = f"{value[:2]}/{value[2:4]}/{value[4:]}"
                detalhe = f"{rule.campo} ({data}) é posterior ao fim do período."
        elif rule.tipo == "referencia":
            known = ref_values.get((rule.registro_ref, rule.campo_ref))
            if known is not None and value not in known:
                detalhe = (
                    f"O código '{value}' em {rule.campo} não está cadastrado em nenhum "
                    f"{rule.registro_ref}."
                )
        if detalhe:
            _alert(stats, linha, reg, rule.id, rule.severidade, rule.titulo, detalhe)


def _check_closings(
    reg: str, linha: int, raw_fields: list[str], rules: _RuleSet, stats: SpedParseStats
) -> bool:
    """Encerramentos de bloco/arquivo e contagens do bloco 9. Devolve True no 9999."""
    bloco = reg[:1]
    block_rule = rules.structural.get("contagem_bloco")
    first = raw_fields[0] if raw_fields else ""
    if reg.endswith("990") and len(reg) == 4 and block_rule:
        # QTD_LIN_9 inclui o 9999, que ainda vem depois do 9990
        expected = stats.block_lines[bloco] + (1 if reg == "9990" else 0)
        declared = int(parse_decimal(first) or 0)
        if declared != expected:
            _alert(
                stats,
                linha,
                reg,
                "CONTAGEM_BLOCO_DIVERGENTE",
                block_rule.severidade,
                f"Total de linhas do bloco {bloco} não confere",
                f"O encerramento declara {declared} linha(s), mas o bloco tem {expected}.",
            )
    elif reg == "9900" and len(raw_fields) >= 2:
        stats.declared_9900[raw_fields[0].strip().upper()] = (
            int(parse_decimal(raw_fields[1]) or 0),
            linha,
        )
    elif reg == "9999":
        total_rule = rules.structural.get("total_linhas")
        declared_total = int(parse_decimal(first) or 0)
        if total_rule and declared_total != linha:
            _alert(
                stats,
                linha,
                reg,
                "TOTAL_LINHAS_DIVERGENTE",
                total_rule.severidade,
                "Total de linhas do arquivo não confere",
                f"O registro 9999 declara {declared_total} linhas, mas o arquivo tem {linha}.",
            )
        return True
    return False


def parse_sped_file(
    path: Path,
    layout: SpedLayout,
    sink: Sink,
    rules: Iterable[GuiaRegra] = (),
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> SpedParseStats:
    """Lê o arquivo linha a linha, aplica as regras ativas e entrega lotes ao `sink`."""
    if path.stat().st_size > MAX_SPED_FILE_BYTES:
        raise ValueError("Arquivo SPED maior que o limite de 4 GB.")

    ruleset = _RuleSet(rules, layout)
    stats = SpedParseStats(encoding=_detect_encoding(path), sped=detect_sped_kind(path))
    stack: list[_OpenNode] = []
    batch: list[LineRow] = []
    finished = False
    unmapped_seen: set[str] = set()
    ref_values: dict[tuple[str, str], set[str]] = {}
    malformed = ruleset.structural.get("linha_malformada")
    orphan_rule = ruleset.structural.get("pai_obrigatorio")
    header_register = layout.register("0000")
    header_names = [c.nome for c in header_register.campos] if header_register else []

    with path.open("r", encoding=stats.encoding, errors="replace", newline="") as fh:
        for linha, raw_line in enumerate(fh, start=1):
            line = raw_line.rstrip("\r\n")
            if finished:
                # Conteúdo após o 9999 (ex.: assinatura digital) não faz parte da escrituração
                break
            if not line.strip():
                if malformed:
                    _alert(
                        stats,
                        linha,
                        "",
                        "LINHA_VAZIA",
                        malformed.severidade,
                        "Linha em branco",
                        "O leiaute não permite linhas vazias; o PVA da Receita rejeita o arquivo.",
                    )
                continue
            if not (line.startswith("|") and line.endswith("|")) or len(line) < 6:
                if malformed:
                    _alert(
                        stats,
                        linha,
                        "",
                        "LINHA_MALFORMADA",
                        malformed.severidade,
                        "Linha fora do padrão",
                        "Toda linha deve começar e terminar com '|' (ex.: |C100|0|1|...|).",
                    )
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
                _close_node(stack.pop(), ruleset, stats)
            parent = stack[-1] if stack else None

            if register is None:
                if reg not in unmapped_seen:
                    unmapped_seen.add(reg)
                    _alert(
                        stats,
                        linha,
                        reg,
                        "REGISTRO_NAO_MAPEADO",
                        "info",
                        "Registro não descrito no leiaute do Fiscow",
                        f"O registro {reg} foi posicionado na árvore pelo padrão do bloco. "
                        "Seus campos aparecem numerados.",
                    )
            elif (
                orphan_rule
                and register.pais
                and (parent is None or parent.reg not in register.pais)
            ):
                esperado = " ou ".join(register.pais)
                _alert(
                    stats,
                    linha,
                    reg,
                    "REGISTRO_ORFAO",
                    orphan_rule.severidade,
                    f"{reg} sem o registro pai {esperado}",
                    f"Este {register.nome.lower()} deveria estar logo abaixo de um {esperado}, "
                    "mas não está ligado a nenhum. No PVA isso é erro de estrutura.",
                )

            # Somas dos filhos (ex.: C190) acumuladas no documento pai (ex.: C100)
            if parent is not None and reg in ruleset.children_by_parent.get(parent.reg, ()):
                parent.seen_children.add(reg)
                for check in ruleset.sums[parent.reg]:
                    if check.child_reg == reg:
                        amount = parse_decimal(_field(raw_fields, check.child_idx)) or Decimal("0")
                        parent.sums[check.rule.id] = (
                            parent.sums.get(check.rule.id, Decimal("0")) + amount
                        )

            stats.reg_counts[reg] += 1
            stats.block_lines[bloco] += 1
            if reg.endswith("001") and len(reg) == 4:
                stats.block_open_line.setdefault(bloco, linha)
            if reg in {"C100", "D100", "A100"} and raw_fields:
                stats.oper_counts[(reg, raw_fields[0].strip())] += 1
            if reg == "0000":
                stats.header = {name: _field(raw_fields, i) for i, name in enumerate(header_names)}

            finished = _check_closings(reg, linha, raw_fields, ruleset, stats)

            # Regras de campo do Guia (valores válidos, referências a cadastros, datas...)
            if register is not None:
                _check_line(reg, linha, raw_fields, ruleset, stats, ref_values)
            for ref_campo, ref_idx in ruleset.ref_sources.get(reg, ()):
                ref_values.setdefault((reg, ref_campo), set()).add(_field(raw_fields, ref_idx))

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
            stack.append(_OpenNode(linha=linha, reg=reg, nivel=nivel, raw_fields=raw_fields))
            if len(batch) >= batch_size:
                sink(batch)
                batch = []

    while stack:
        _close_node(stack.pop(), ruleset, stats)
    if batch:
        sink(batch)

    if "contagem_9900" in ruleset.structural:
        _check_9900(stats, ruleset.structural["contagem_9900"])
    total_rule = ruleset.structural.get("total_linhas")
    if not finished and total_rule:
        _alert(
            stats,
            stats.total_linhas,
            "",
            "SEM_ENCERRAMENTO",
            total_rule.severidade,
            "Arquivo sem o registro 9999",
            "O arquivo termina sem o registro de encerramento; pode estar incompleto.",
        )
    return stats


def _check_9900(stats: SpedParseStats, rule: GuiaRegra) -> None:
    if not stats.declared_9900:
        return
    for reg, (declared, linha) in sorted(stats.declared_9900.items()):
        actual = stats.reg_counts.get(reg, 0)
        if declared != actual:
            _alert(
                stats,
                linha,
                "9900",
                "CONTAGEM_9900_DIVERGENTE",
                rule.severidade,
                f"Contagem do registro {reg} não confere",
                f"O registro 9900 declara {declared} linha(s) de {reg}, "
                f"mas o arquivo tem {actual}.",
            )
    for reg, actual in sorted(stats.reg_counts.items()):
        if reg not in stats.declared_9900:
            _alert(
                stats,
                stats.total_linhas,
                reg,
                "REGISTRO_SEM_9900",
                "warning",
                f"Registro {reg} sem contagem no bloco 9",
                f"Existem {actual} linha(s) de {reg}, mas nenhum 9900 declara essa quantidade.",
            )
