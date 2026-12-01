"""Regras puras de privacidade (LGPD) — Constituição Art. II §3 · Spec 0001 H4.

Sem I/O e sem dependências de engine: apenas funções determinísticas de mascaramento.
"""

from __future__ import annotations

import re

#: Colunas que contêm documento de pessoa física (CPF) em qualquer tabela do Fiscow.
PERSONAL_DOCUMENT_COLUMNS: frozenset[str] = frozenset(
    {"cpf_emit", "cpf_dest", "cpf_participante", "CPF", "cpf"}
)

_DIGITS_RE = re.compile(r"\D")


def only_digits(value: str) -> str:
    return _DIGITS_RE.sub("", value)


def mask_cpf(value: object) -> object:
    """Mascara um CPF no padrão `***.456.789-**`, preservando apenas os dígitos centrais.

    Valores vazios/nulos são devolvidos como estão; valores que não têm 11 dígitos são
    totalmente ocultados (`***`) para nunca vazar um identificador parcial inesperado.
    """
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return text
    digits = only_digits(text)
    if len(digits) != 11:
        return "***"
    return f"***.{digits[3:6]}.{digits[6:9]}-**"


def mask_document_in_text(text: str, document: str) -> str:
    """Substitui ocorrências de um CPF dentro de um texto livre pela versão mascarada."""
    digits = only_digits(document)
    if len(digits) != 11:
        return text
    masked = str(mask_cpf(digits))
    return text.replace(document, masked).replace(digits, masked)
