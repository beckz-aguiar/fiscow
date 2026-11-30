"""Leitura do texto do PDF, página a página, com progresso e limpeza de cabeçalhos/rodapés."""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

from pypdf import PdfReader

#: Cabeçalhos e rodapés repetidos nos documentos oficiais (não fazem parte das tabelas)
PAGE_NOISE_RE = re.compile(
    r"^(Guia Prático .*Versão|Atualização:|\s*Página \d+ de \d+|<<<PAGINA \d+>>>"
    r"|Anexo ao Ato Declaratório Executivo|RFB/Subsecretaria|EFD-Reinf - Manual de orientação)",
    re.I,
)


def read_pages(pdf: Path, progress: Callable[[int, int], None] | None = None) -> list[str]:
    reader = PdfReader(str(pdf))
    total = len(reader.pages)
    pages: list[str] = []
    for idx, page in enumerate(reader.pages, start=1):
        pages.append(page.extract_text() or "")
        if progress is not None:
            progress(idx, total)
    return pages


def clean_lines(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or PAGE_NOISE_RE.match(line):
            continue
        lines.append(line)
    return lines


def read_lines(pdf: Path, progress: Callable[[int, int], None] | None = None) -> list[str]:
    return clean_lines("\n".join(read_pages(pdf, progress)))


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


#: Siglas que continuam em maiúsculas quando um título "TODO EM MAIÚSCULAS" é normalizado
SIGLAS = {
    "IRPJ", "CSLL", "ICMS", "IPI", "PIS", "COFINS", "PASEP", "CNPJ", "CPF", "ECD", "ECF", "EFD",
    "DEREX", "SCP", "TEF", "SAF", "LALUR", "LACS", "CPRB", "ISS", "ISSQN", "IRRF", "INSS", "DRE",
    "DLPA", "DMPL", "DFC", "DVA", "SPED", "NIRE", "CIAP", "DIPJ", "RTT", "FCONT", "PJ", "PF", "UF",
    "CFOP", "CST", "NCM", "IOF", "CNAE", "II", "III", "IV", "VI", "VII", "SA", "RFB", "NF", "CT",
}


def titulo_legivel(text: str) -> str:
    """ "CÁLCULO DO IRPJ - BLOCO N" -> "Cálculo do IRPJ - bloco N" (mantém siglas)."""
    text = squash(text).rstrip(" .")
    letras = [c for c in text if c.isalpha()]
    if not letras or sum(c.isupper() for c in letras) / len(letras) < 0.8:
        return text
    words: list[str] = []
    for w in text.split(" "):
        core = re.sub(r"[^\wÀ-ÿ/-]", "", w)
        depois_de_bloco = bool(words) and words[-1].lower() in {"bloco", "blocos"}
        if (
            core in SIGLAS
            or re.fullmatch(r"[0-9A-Z]\d{3}|\d+", core)
            or (depois_de_bloco and re.fullmatch(r"[0-9A-Z]", core))
        ):
            words.append(w)
        else:
            words.append(w.lower())
    out = " ".join(words)
    return out[:1].upper() + out[1:]
