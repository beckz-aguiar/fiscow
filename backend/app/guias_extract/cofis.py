"""Manuais de Orientação do Leiaute da ECD e da ECF (formato "cofis").

Estrutura de cada registro no manual::

    REGISTRO K155: DETALHES DOS SALDOS CONTÁBEIS ...
    Regras de Validação do Registro: REGRA_A; REGRA_B        (ou uma [REGRA_X] por linha)
    Nível Hierárquico – 3 Ocorrência – 0:N
    Nº Campo Descrição Tipo Tamanho Decimal Valores Válidos Obrigatório [Regras ...]
    1 REG Texto Fixo Contendo a Identificação do Registro (K155). C 4 - [K155] Sim
    ...
    REGRA_NATUREZA_PERMITIDA_PATRIMONIAL: Verifica se ...

Regras executáveis reconhecidas: ``valores_validos`` (coluna "Valores Válidos"). As regras
nomeadas ``REGRA_*`` ficam como texto de consulta, com a descrição oficial quando o manual a traz.
"""

from __future__ import annotations

import re
from typing import Any

from app.guias_extract.pdf import squash, titulo_legivel

CODE = r"([0-9A-Z]\d{3}|\d{4})"
REG_HEADER_RE = re.compile(rf"^REGISTRO {CODE}\s*[:–-]\s*(.+)$")
REG_TITLE_RE = re.compile(rf"^Registro {CODE}\s*[:–-]\s*(.+)$")
TABLE_HEADER_RE = re.compile(r"^N[º°o]\s+Campo\s+Descri", re.I)
NIVEL_RE = re.compile(r"N[íi]vel\s+Hier[áa]rquico\s*[–-]\s*(\d)", re.I)
OCORR_RE = re.compile(r"Ocorr[êe]ncia\s*[–-]\s*([0-9N]:[0-9N])", re.I)
ROW_START_RE = re.compile(r"^(\d{1,3})\s+([A-Z][A-Z0-9_]{1,40})\b\s*(.*)$")
ROW_TAIL_RE = re.compile(
    r"\s(C|N|NS)\s+(\d{1,3}\*?|-)\s+(\d{1,2}|-)\s+(.*?)\s*\b(Sim|Não|Facultativo)\b\s*(.*)$"
)
RULE_NAME_RE = re.compile(r"REGRA_[A-Z0-9_]+")
RULE_DESC_RE = re.compile(r"^\[?(REGRA_[A-Z0-9_]+)\]?\s*:\s*(.+)$")
END_TABLE_RE = re.compile(
    r"^(I+\s*-\s*Regras|Regras de Valida|Observa|Exemplo|REGISTRO |Registro [0-9A-Z]\d{3})", re.I
)


def _join_rule_names(text: str) -> str:
    """Une nomes de regra quebrados pelo PDF ("REGRA_ANO_ALT_MAIOR_ ANO_FIN")."""
    text = re.sub(r"(REGRA_[A-Z0-9_]*_)\s+([A-Z0-9])", r"\1\2", text)
    return re.sub(r"(REGRA_[A-Z0-9_]*[A-Z0-9])\s+(_[A-Z0-9])", r"\1\2", text)


def _valores(raw: str) -> list[str]:
    raw = raw.strip()
    if not raw or raw == "-":
        return []
    lista = re.search(r"\[([^\]]+)\]", raw)
    if lista:
        parts = re.split(r"[;,]", lista.group(1))
    elif re.fullmatch(r"[\"“”']?[0-9A-Z]{1,6}[\"“”']?", raw):
        parts = [raw]
    else:
        return []
    valores = [p.strip().strip("“”\"' ") for p in parts]
    return [v for v in valores if v]


def _parse_row(pos: int, nome: str, text: str) -> dict[str, Any]:
    text = squash(_join_rule_names(text))
    tail = ROW_TAIL_RE.search(" " + text)
    campo: dict[str, Any] = {"posicao": pos, "nome": nome, "regras_texto": ""}
    if tail is None:
        campo.update({"descricao": text, "tipo": None, "tamanho": None, "decimais": None})
        campo.update({"obrig_entrada": None, "obrig_saida": None, "_valores": []})
        return campo
    descricao = text[: max(tail.start() - 1, 0)].strip()
    obrig = "O" if tail.group(5) == "Sim" else "OC"
    regras = RULE_NAME_RE.findall(tail.group(6))
    campo.update(
        {
            "descricao": descricao,
            "tipo": tail.group(1),
            "tamanho": tail.group(2),
            "decimais": None if tail.group(3) == "-" else int(tail.group(3)),
            "obrig_entrada": obrig,
            "obrig_saida": obrig,
            "regras_texto": "; ".join(dict.fromkeys(regras)),
            "_valores": _valores(tail.group(4)),
        }
    )
    return campo


def _parse_table(lines: list[str]) -> tuple[list[dict[str, Any]], int]:
    fields: list[dict[str, Any]] = []
    current: tuple[int, str, list[str]] | None = None
    consumed = 0
    for line in lines:
        consumed += 1
        # Nome quebrado depois do "_" ("COD_HASH_ SUB")
        line = re.sub(r"^(\d{1,3}\s+[A-Z][A-Z0-9_]*_)\s+([A-Z][A-Z0-9_]*)\b", r"\1\2", line)
        # ... ou continuado na linha seguinte ("COD_HASH_" / "SUB")
        if (
            current is not None
            and current[1].endswith("_")
            and not "".join(current[2]).strip()
            and re.fullmatch(r"[A-Z0-9_]{1,20}", line)
        ):
            current = (current[0], current[1] + line, current[2])
            continue
        start = ROW_START_RE.match(line)
        expected = len(fields) + (1 if current is None else 2)
        if start and int(start.group(1)) == expected:
            if current is not None:
                fields.append(_parse_row(current[0], current[1], " ".join(current[2])))
            current = (int(start.group(1)), start.group(2), [start.group(3)])
            continue
        if (
            current is not None
            and END_TABLE_RE.match(line)
            and not RULE_NAME_RE.match(line)
            # "Observação:" dentro da descrição de um campo não encerra a tabela: só encerra
            # depois que a linha atual já tem tipo, tamanho e obrigatoriedade
            and ROW_TAIL_RE.search(" " + squash(" ".join(current[2])))
        ):
            break
        if current is not None:
            current[2].append(line)
    if current is not None:
        fields.append(_parse_row(current[0], current[1], " ".join(current[2])))
    return fields, consumed


def _rule_descriptions(lines: list[str]) -> dict[str, str]:
    """ "REGRA_X: Verifica se ..." (pode continuar nas linhas seguintes)."""
    found: dict[str, list[str]] = {}
    current: str | None = None
    for raw in lines:
        line = _join_rule_names(raw)
        m = RULE_DESC_RE.match(line)
        if m:
            current = m.group(1)
            found.setdefault(current, []).append(m.group(2))
        elif current and not END_TABLE_RE.match(line):
            found[current].append(line)
        else:
            current = None
    return {k: squash(" ".join(v))[:600] for k, v in found.items()}


BLOCO_RE = re.compile(r"^Bloco ([0-9A-Z])\s*:\s*(.+?)\s*$")


def extract_blocks(lines: list[str]) -> dict[str, str]:
    """Nomes oficiais dos blocos ("Bloco M: Livro Eletrônico ..."), ignorando o sumário."""
    blocos: dict[str, str] = {}
    for line in lines:
        m = BLOCO_RE.match(line)
        if m and not re.search(r"\.{5,}", line):
            blocos.setdefault(m.group(1), squash(m.group(2)))
    return dict(sorted(blocos.items()))


def extract_registers(lines: list[str]) -> list[dict[str, Any]]:
    headers = [
        (i, m.group(1), m.group(2))
        for i, ln in enumerate(lines)
        if (m := REG_HEADER_RE.match(ln))
    ]
    by_code: dict[str, dict[str, Any]] = {}
    for n, (start, code, title) in enumerate(headers):
        end = headers[n + 1][0] if n + 1 < len(headers) else len(lines)
        body = lines[start + 1 : end]
        table_idx = next((i for i, b in enumerate(body) if TABLE_HEADER_RE.match(b)), None)
        if table_idx is None:
            continue
        intro = body[:table_idx]
        intro_text = squash(_join_rule_names(" ".join(intro)))
        nivel = NIVEL_RE.search(intro_text)
        ocorr = OCORR_RE.search(intro_text)
        regras_registro = list(dict.fromkeys(RULE_NAME_RE.findall(intro_text)))
        fields, consumed = _parse_table(body[table_idx + 1 :])
        if not fields:
            continue
        descricoes = _rule_descriptions(body[table_idx + 1 + consumed :])
        # Texto introdutório: o parágrafo "Registro X: ..." que antecede o cabeçalho da tabela
        descricao = ""
        for back in range(start - 1, max(start - 120, -1), -1):
            t = REG_TITLE_RE.match(lines[back])
            if t and t.group(1) == code:
                descricao = squash(" ".join(lines[back + 1 : start]))
                break
            if REG_HEADER_RE.match(lines[back]):
                break
        regras: list[dict[str, Any]] = []
        for campo in fields:
            valores = campo.pop("_valores")
            nomes = [r for r in campo["regras_texto"].split("; ") if r]
            if nomes:
                campo["regras_texto"] = " ".join(
                    f"{r}: {descricoes[r]}" if r in descricoes else r for r in nomes
                )
            if valores and campo["nome"] != "REG" and all(len(v) <= 6 for v in valores):
                regras.append(
                    {
                        "id": f"{code}.{campo['nome']}.valores_validos",
                        "tipo": "valores_validos",
                        "registro": code,
                        "campo": campo["nome"],
                        "valores": valores,
                    }
                )
        validacao = " ".join(
            f"{r}: {descricoes[r]}" if r in descricoes else r for r in regras_registro
        )
        by_code[code] = {
            "codigo": code,
            "titulo": titulo_legivel(title),
            "descricao": descricao[:1500],
            "validacao_registro": validacao[:3000],
            "nivel": int(nivel.group(1)) if nivel else None,
            "ocorrencia": ocorr.group(1) if ocorr else "",
            "campos": fields,
            "regras": regras,
        }
    return list(by_code.values())
