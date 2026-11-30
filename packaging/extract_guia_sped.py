"""Extrai dos Guias Práticos oficiais do SPED (PDF) o catálogo de registros, campos e regras.

Fonte: Portal SPED (sped.rfb.gov.br) — Guia Prático EFD ICMS/IPI e Guia Prático EFD-Contribuições.
O resultado é um JSON versionado em `rules_packs/guias/` que alimenta:
  * a aba "Guias SPED" (consulta didática dos registros, campos e regras);
  * o leiaute de leitura dos arquivos (níveis, campos e tipos);
  * as regras de validação executáveis (padrões reconhecidos no texto do Guia).

Uso (requer `pip install pypdf`; ferramenta de manutenção, fora do app):
    python packaging/extract_guia_sped.py <guia.pdf> <efd_icms_ipi|efd_contribuicoes> <versao> <saida.json>

Regras executáveis reconhecidas (o restante fica como texto de consulta):
  * valores_validos   "Valores válidos: [0, 1]"                 (última lista do campo)
  * soma_filhos       "a soma dos valores do campo X dos registros ... (C190) deve ser igual ..."
  * referencia        "o valor informado deve existir no campo X do registro 0150"
  * maior_que_zero    "o valor informado no campo deve ser maior que “0” (zero)"
  * ate_fim_periodo   "... menor ou igual ao valor do campo DT_FIN do registro 0000"
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pypdf import PdfReader

PAGE_NOISE_RE = re.compile(
    r"^(Guia Prático .*Versão|Atualização:|\s*Página \d+ de \d+|<<<PAGINA \d+>>>)", re.I
)
# Cabeçalho: "REGISTRO C100: ..." (ICMS/IPI) ou "Registro C100: ..." (Contribuições).
# Sem re.I: frases em prosa ("registro G125 – esse registro...") não são cabeçalhos.
REG_HEADER_RE = re.compile(r"^(?:REGISTRO|Registro) ([0-9A-Z]\d{3}|\d{4})\s*[:–-]\s*(.+)$")
TABLE_HEADER_RE = re.compile(r"^N[º°o]\s+Campo\s+Descri", re.I)
TYPE_TAIL_RE = re.compile(
    r"\s(C|N)\s+(\d{1,3}\*?|-)\s+(?:(-|\d{1,2})\s+)?(O|OC|N|S|O\(\*\))(?:\s+(O|OC|N|S|O\(\*\)))?\s*$"
)
FIELD_START_RE = re.compile(r"^(\d{2,3})\s+([A-Z][A-Z0-9_]{1,30})\b\s*(.*)$")
NIVEL_RE = re.compile(r"N[íi]vel hier[áa]rquico\s*[–-]\s*(\d)", re.I)
OCORR_RE = re.compile(r"Ocorr[êe]ncia\s*[–-]\s*(.+)", re.I)
FIELD_RULE_START_RE = re.compile(r"^Campo\s+(\d{2,3})\s*\(([A-Z][A-Z0-9_]*)\)\s*[-–:]?\s*(.*)$")
VALORES_RE = re.compile(r"Valor(?:es)? [Vv]álidos?\s*:\s*\[([^\]]+)\]")
SOMA_RE = re.compile(
    r"soma dos valores do campo ([A-Z][A-Z0-9_]+) dos registros[^()]*\((\w{4})\)[^.]*?deve ser igual ao valor informado neste campo",
    re.I,
)
REF_RE = re.compile(
    r"deve existir no campo ([A-Z][A-Z0-9_]+) do registro (\w{4})", re.I
)
MAIOR_ZERO_RE = re.compile(r"(?:valor informado no campo )?deve ser maior que .{0,3}0.{0,3} ?\(zero\)", re.I)
ATE_FIM_RE = re.compile(r"menor ou igual ao valor do campo DT_FIN do registro 0000", re.I)


def clean_lines(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or PAGE_NOISE_RE.match(line):
            continue
        lines.append(line)
    return lines


def pdf_text(path: Path) -> str:
    reader = PdfReader(str(path))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def split_registers(lines: list[str]) -> list[tuple[str, str, list[str]]]:
    """Fatia o texto em seções por registro, ignorando ocorrências de sumário (sem tabela)."""
    starts = [(i, m.group(1), m.group(2)) for i, line in enumerate(lines) if (m := REG_HEADER_RE.match(line))]
    sections: list[tuple[str, str, list[str]]] = []
    for idx, (start, code, title) in enumerate(starts):
        end = starts[idx + 1][0] if idx + 1 < len(starts) else len(lines)
        body = lines[start + 1 : end]
        if not any(TABLE_HEADER_RE.match(b) for b in body):
            continue
        sections.append((code, title, body))
    # Mantém a última seção completa de cada código (o sumário vem antes)
    by_code: dict[str, tuple[str, str, list[str]]] = {}
    for sec in sections:
        by_code[sec[0]] = sec
    return list(by_code.values())


def parse_fields(table_lines: list[str]) -> list[dict[str, Any]]:
    fields: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    buffer: list[str] = []
    name_may_continue = False
    for line in table_lines:
        # Nome de campo longo quebrado em duas linhas no PDF (ex.: "NUM_REC_ANTERI" + "OR")
        if name_may_continue and current is not None and re.fullmatch(r"[A-Z0-9_]{1,12}", line):
            current["nome"] += line
            name_may_continue = False
            continue
        name_may_continue = False
        start = FIELD_START_RE.match(line)
        if (
            start
            and current is not None
            and not current.get("_closed")
            and int(start.group(1)) == current["posicao"] + 1
        ):
            # Campo anterior sem linha de tipo reconhecível: guarda só nome e descrição
            current.update({"descricao": re.sub(r"\s+", " ", " ".join(buffer)).strip(),
                            "tipo": None, "tamanho": None, "decimais": None,
                            "obrig_entrada": None, "obrig_saida": None, "_closed": True})
            fields.append(current)
        if start and (current is None or current.get("_closed")) and int(start.group(1)) == len(fields) + 1:
            current = {"posicao": int(start.group(1)), "nome": start.group(2)}
            buffer = [start.group(3)]
            name_may_continue = not start.group(3).strip()
        elif current is not None and not current.get("_closed"):
            buffer.append(line)
        else:
            continue
        joined = " ".join(b for b in buffer if b).strip()
        tail = TYPE_TAIL_RE.search(" " + joined)
        if tail and current is not None:
            descricao = joined[: tail.start()].strip() if tail.start() > 0 else ""
            current.update(
                {
                    "descricao": re.sub(r"\s+", " ", descricao),
                    "tipo": tail.group(1),
                    "tamanho": tail.group(2),
                    "decimais": None if tail.group(3) in (None, "-") else int(tail.group(3)),
                    "obrig_entrada": tail.group(4),
                    "obrig_saida": tail.group(5) or tail.group(4),
                    "_closed": True,
                }
            )
            fields.append(current)
    for f in fields:
        f.pop("_closed", None)
    return fields


def parse_field_rules(lines: list[str]) -> dict[str, str]:
    rules: dict[str, list[str]] = {}
    current: str | None = None
    for line in lines:
        m = FIELD_RULE_START_RE.match(line)
        if m:
            current = m.group(2)
            rules.setdefault(current, []).append(m.group(3))
        elif current:
            rules[current].append(line)
    return {k: re.sub(r"\s+", " ", " ".join(v)).strip() for k, v in rules.items()}


def executable_rules(reg: str, field: str, text: str) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    listas = VALORES_RE.findall(text)
    if listas:
        valores = [v.strip().strip("“”\"'") for v in listas[-1].split(",") if v.strip()]
        if valores and all(len(v) <= 6 for v in valores):
            found.append({"tipo": "valores_validos", "valores": valores})
    for campo_filho, filho in SOMA_RE.findall(text):
        found.append({"tipo": "soma_filhos", "filho": filho.upper(), "campo_filho": campo_filho})
    for campo_ref, reg_ref in REF_RE.findall(text):
        found.append({"tipo": "referencia", "registro_ref": reg_ref.upper(), "campo_ref": campo_ref})
    if MAIOR_ZERO_RE.search(text):
        found.append({"tipo": "maior_que_zero"})
    if ATE_FIM_RE.search(text):
        found.append({"tipo": "ate_fim_periodo"})
    for idx, rule in enumerate(found):
        rule["id"] = f"{reg}.{field}.{rule['tipo']}" + (f".{idx}" if rule["tipo"] in {"soma_filhos", "referencia"} else "")
        rule["registro"] = reg
        rule["campo"] = field
    return found


def extract(pdf: Path, sped: str, versao: str) -> dict[str, Any]:
    lines = clean_lines(pdf_text(pdf))
    registros: list[dict[str, Any]] = []
    for code, title, body in split_registers(lines):
        table_idx = next(i for i, b in enumerate(body) if TABLE_HEADER_RE.match(b))
        intro = body[:table_idx]
        val_idx = next((i for i, b in enumerate(intro) if b.lower().startswith("validação do registro")), None)
        descricao = " ".join(intro[: val_idx if val_idx is not None else len(intro)])
        validacao = " ".join(intro[val_idx:]) if val_idx is not None else ""
        after = body[table_idx + 1 :]
        obs_idx = next((i for i, b in enumerate(after) if b.lower().startswith("observaç") or NIVEL_RE.search(b)), len(after))
        fields = parse_fields(after[:obs_idx])
        rest = after[obs_idx:]
        nivel_m = next((NIVEL_RE.search(b) for b in rest if NIVEL_RE.search(b)), None)
        ocorr_m = next((OCORR_RE.search(b) for b in rest if OCORR_RE.search(b)), None)
        field_rules = parse_field_rules(rest)
        regras: list[dict[str, Any]] = []
        for f in fields:
            texto = field_rules.get(f["nome"], "")
            f["regras_texto"] = texto
            regras.extend(executable_rules(code, f["nome"], texto))
        registros.append(
            {
                "codigo": code,
                "titulo": re.sub(r"\s+", " ", title).strip(),
                "descricao": re.sub(r"\s+", " ", descricao).strip(),
                "validacao_registro": re.sub(r"\s+", " ", validacao).strip(),
                "nivel": int(nivel_m.group(1)) if nivel_m else None,
                "ocorrencia": ocorr_m.group(1).strip() if ocorr_m else "",
                "campos": fields,
                "regras": regras,
            }
        )
    registros.sort(key=lambda r: r["codigo"])
    return {
        "sped": sped,
        "fonte": "Portal SPED — sped.rfb.gov.br",
        "documento": pdf.name,
        "versao_guia": versao,
        "sha256_pdf": hashlib.sha256(pdf.read_bytes()).hexdigest(),
        "extraido_em": datetime.now(UTC).strftime("%Y-%m-%d"),
        "registros": registros,
    }


def main() -> None:
    pdf, sped, versao, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4])
    data = extract(pdf, sped, versao)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    regs = data["registros"]
    print(
        f"{out.name}: {len(regs)} registros, {sum(len(r['campos']) for r in regs)} campos, "
        f"{sum(len(r['regras']) for r in regs)} regras executáveis, "
        f"{sum(1 for r in regs if r['nivel'] is None)} sem nível"
    )


if __name__ == "__main__":
    main()
