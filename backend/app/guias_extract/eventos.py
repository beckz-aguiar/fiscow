"""Escriturações em XML por evento: e-Financeira e EFD-Reinf (formato "eventos").

* e-Financeira (Anexo II — Leiautes Gerais): cada evento tem uma tabela
  ``# Campo Pai Ele Tipo Ocor Tam Dec Descrição e Regras de Validação``. Cada linha vira um campo
  (``Ele`` G = grupo, E = elemento, A = atributo), com o grupo pai e as regras ``REGRA_*``.
* EFD-Reinf (Manual de Orientação do Usuário): cada evento ``R-xxxx`` tem "Conceito do evento",
  "Quem está obrigado", "Prazo de envio" e orientações. Os campos citados entre chaves
  (``{vlrRetencao}``) são listados com a frase em que aparecem.

Esses leiautes não têm regras executáveis no Fiscow: são catálogos de consulta.
"""

from __future__ import annotations

import re
from typing import Any

from app.guias_extract.pdf import squash

# ---------------------------------------------------------------- e-Financeira
EFIN_TITLE_RE = re.compile(
    r"^Leiaute\s*(?:–|-)?\s*(?:do\s+)?(?:evento\s+(?:de\s+)?)?(.+?)\s*-?\s*versão\s+([\d.]+)", re.I
)
EFIN_TABLE_RE = re.compile(r"^(#|Seq)\s+Campo\s+Pai\s+Ele", re.I)
EFIN_ROW_RE = re.compile(
    r"^(\d{1,3})\*?\s+([A-Za-z][\w]*)\s+(?:([A-Za-z][\w]*)\s+)?(G|E|A|CG)\s+(C|N|D|T|-)\s+"
    r"(\d-[\dN]+)\s+([\d-]+)\s+([\d-]+)\s*(.*)$"
)
RULE_NAME_RE = re.compile(r"REGRA_[A-Z0-9_]+")


_ROW_HEAD_RE = re.compile(r"^(\d{1,3}\*?)(?:\s+([A-Za-z]\w*))?$")


def _rejoin_rows(lines: list[str]) -> list[str]:
    """Remonta linhas quebradas pelo PDF: "1" / "evtAberturaeFinanc" / "eira" / "G - 1-1 - -"."""
    out: list[str] = []
    i = 0
    while i < len(lines):
        head = _ROW_HEAD_RE.match(lines[i])
        if head and not EFIN_ROW_RE.match(lines[i]):
            # Sem nome na linha do número: os fragmentos seguintes são o nome; com nome, são o pai
            fragmento = ""
            j = i + 1
            while j < len(lines) and j <= i + 4 and re.fullmatch(r"[A-Za-z]\w*", lines[j]):
                fragmento += lines[j]
                j += 1
            if j < len(lines):
                partes = [head.group(1), head.group(2) or "", fragmento, lines[j]]
                candidate = " ".join(p for p in partes if p)
                if EFIN_ROW_RE.match(candidate):
                    out.append(candidate)
                    i = j + 1
                    continue
        out.append(lines[i])
        i += 1
    return out


def extract_efin(lines: list[str]) -> list[dict[str, Any]]:
    lines = _rejoin_rows(lines)
    eventos: dict[str, dict[str, Any]] = {}
    current: dict[str, Any] | None = None
    field: dict[str, Any] | None = None
    in_table = False
    titulo = ""
    for line in lines:
        t = EFIN_TITLE_RE.match(line)
        if t and not EFIN_TABLE_RE.match(line):
            titulo = squash(t.group(1)).rstrip(" -")
            titulo = titulo[:1].upper() + titulo[1:]
            in_table = False
            current = None
            field = None
            continue
        if EFIN_TABLE_RE.match(line):
            # O cabeçalho da tabela se repete a cada página: só o título abre um evento novo
            in_table = True
            continue
        if not in_table:
            continue
        row = EFIN_ROW_RE.match(line)
        if row:
            pos = int(row.group(1))
            nome, pai, ele = row.group(2), row.group(3) or "", row.group(4)
            if current is None and pos == 1:
                current = {
                    "codigo": nome,
                    "titulo": titulo or nome,
                    "descricao": "",
                    "validacao_registro": "",
                    "nivel": None,
                    "ocorrencia": "",
                    "campos": [],
                    "regras": [],
                }
                eventos[nome] = current
            if current is None:
                continue
            ocor = row.group(6)
            field = {
                "posicao": len(current["campos"]) + 1,
                "nome": nome,
                "grupo": pai,
                "descricao": row.group(9),
                "tipo": {"G": "Grupo", "CG": "Grupo", "A": "Atributo"}.get(ele, row.group(5)),
                "tamanho": None if row.group(7) == "-" else row.group(7),
                "decimais": None if row.group(8) == "-" else int(row.group(8)),
                "obrig_entrada": "O" if ocor.startswith("1") else "OC",
                "obrig_saida": ocor,
                "regras_texto": "",
            }
            current["campos"].append(field)
            continue
        if field is not None:
            field["descricao"] = f"{field['descricao']} {line}"
    for evento in eventos.values():
        for campo in evento["campos"]:
            texto = squash(re.sub(r"(REGRA_[A-Z0-9_]*_)\s+([A-Z0-9])", r"\1\2", campo["descricao"]))
            corte = re.search(r"Regras? de valida[çc][ãa]o:?", texto, re.I)
            campo["descricao"] = (texto[: corte.start()] if corte else texto).strip()[:1200]
            campo["regras_texto"] = "; ".join(dict.fromkeys(RULE_NAME_RE.findall(texto)))
        raiz = evento["campos"][0] if evento["campos"] else None
        if raiz is not None:
            evento["descricao"] = raiz["descricao"]
            evento["validacao_registro"] = raiz["regras_texto"]
    return [e for e in eventos.values() if len(e["campos"]) > 1]


# ---------------------------------------------------------------- EFD-Reinf
REINF_HEAD_RE = re.compile(r"^\d+(?:\.\d+)*\.?\s+(R-\d{4})\s*[–-]\s*(.+?)\s*$")
REINF_TOC_RE = re.compile(r"\.{5,}\s*\d+\s*$")
CAMPO_RE = re.compile(r"\{([a-zA-Z][\w]*)\}")
SECOES = ("Conceito do evento", "Quem está obrigado", "Prazo de envio", "Pré-requisito")


def extract_reinf(lines: list[str]) -> list[dict[str, Any]]:
    # Números de página soltos no meio do texto ("... das 38 contribuições")
    lines = [ln for ln in lines if not re.fullmatch(r"\d{1,3}", ln.strip())]
    heads = [
        (i, m.group(1), m.group(2))
        for i, line in enumerate(lines)
        if (m := REINF_HEAD_RE.match(line)) and not REINF_TOC_RE.search(line)
    ]
    eventos: dict[str, dict[str, Any]] = {}
    for n, (start, code, title) in enumerate(heads):
        end = heads[n + 1][0] if n + 1 < len(heads) else len(lines)
        texto = squash(" ".join(lines[start + 1 : end]))
        if "Conceito do evento" not in texto:
            continue
        partes: dict[str, str] = {}
        for idx, sec in enumerate(SECOES):
            seguintes = "|".join(SECOES[idx + 1 :]) or "$^"
            fim = rf"(?=(?:{seguintes}):|Informações adicionais|$)"
            m = re.search(rf"{sec}:\s*(.+?){fim}", texto)
            if m:
                partes[sec] = m.group(1).strip()
        campos: list[dict[str, Any]] = []
        for nome in dict.fromkeys(CAMPO_RE.findall(texto)):
            frase = next(
                (s.strip() for s in re.split(r"(?<=[.;])\s+", texto) if f"{{{nome}}}" in s), ""
            )
            campos.append(
                {
                    "posicao": len(campos) + 1,
                    "nome": nome,
                    "descricao": frase[:600],
                    "tipo": None,
                    "tamanho": None,
                    "decimais": None,
                    "obrig_entrada": None,
                    "obrig_saida": None,
                    "regras_texto": "",
                }
            )
        orientacoes = texto.split("Informações adicionais:", 1)
        eventos[code] = {
            "codigo": code,
            "titulo": title.strip(" .")[:140],
            "descricao": _capitalize(partes.get("Conceito do evento", ""))[:1500],
            "validacao_registro": " ".join(
                f"{sec}: {partes[sec]}" for sec in SECOES[1:] if sec in partes
            )[:2000],
            "nivel": None,
            "ocorrencia": "",
            "orientacoes": orientacoes[1].strip()[:6000] if len(orientacoes) > 1 else "",
            "campos": campos,
            "regras": [],
        }
    return list(eventos.values())


def _capitalize(text: str) -> str:
    return text[:1].upper() + text[1:] if text else text
