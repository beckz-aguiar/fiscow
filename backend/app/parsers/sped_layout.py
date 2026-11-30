"""Carregamento do leiaute SPED declarativo e formatação didática de valores (Spec 0002)."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from pathlib import Path

import yaml

from app.config import LAYOUTS_DIR
from app.domain.privacy import mask_cpf
from app.domain.sped import SpedFieldLayout, SpedLayout, SpedRegisterLayout

_TEMPLATE_RE = re.compile(r"\{([A-Z0-9_]+)\}")


@lru_cache(maxsize=4)
def load_layout(layout_id: str = "efd_icms_ipi", base_dir: Path | None = None) -> SpedLayout:
    """Lê e valida o leiaute YAML (com `yaml.safe_load` + Pydantic)."""
    if not re.fullmatch(r"[a-z0-9_]+", layout_id):
        raise ValueError("Identificador de leiaute inválido.")
    path = (base_dir or LAYOUTS_DIR) / f"{layout_id}.yaml"
    if not path.is_file():
        raise FileNotFoundError(f"Leiaute '{layout_id}' não encontrado.")
    with path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    return SpedLayout.model_validate(raw)


def fallback_level(reg: str) -> int:
    """Nível para registros fora do leiaute: aberturas/encerramentos de bloco são nível 1."""
    if reg in {"0000", "9999"}:
        return 0
    if reg.endswith("001") or reg.endswith("990"):
        return 1
    return 2


def parse_decimal(raw: str) -> Decimal | None:
    """Converte número no formato SPED (vírgula decimal, sem milhar) em Decimal."""
    text = raw.strip()
    if not text:
        return None
    try:
        return Decimal(text.replace(".", "").replace(",", ".")) if "," in text else Decimal(text)
    except InvalidOperation:
        return None


def format_brl(value: Decimal) -> str:
    quantized = value.quantize(Decimal("0.01"))
    sign = "-" if quantized < 0 else ""
    integer, _, cents = f"{abs(quantized):.2f}".partition(".")
    groups = f"{int(integer):,}".replace(",", ".")
    return f"{sign}R$ {groups},{cents}"


def format_number(value: Decimal, max_decimals: int = 6) -> str:
    text = f"{value:.{max_decimals}f}".rstrip("0").rstrip(".")
    integer, _, frac = text.partition(".")
    sign = "-" if integer.startswith("-") else ""
    integer = integer.lstrip("-")
    groups = f"{int(integer or '0'):,}".replace(",", ".")
    return f"{sign}{groups}{',' + frac if frac else ''}"


def format_date(raw: str) -> str:
    text = raw.strip()
    if len(text) == 8 and text.isdigit():
        return f"{text[0:2]}/{text[2:4]}/{text[4:8]}"
    return text


def meaning_of(field: SpedFieldLayout, raw: str, layout: SpedLayout) -> str:
    if not field.valores:
        return ""
    return layout.valores.get(field.valores, {}).get(raw.strip(), "")


def format_field(
    field: SpedFieldLayout,
    raw: str,
    layout: SpedLayout,
    reveal_personal: bool = False,
) -> str:
    """Valor pronto para leitura humana (R$, datas, percentuais, códigos traduzidos)."""
    if field.pessoal and not reveal_personal:
        return str(mask_cpf(raw) or "")
    text = raw.strip()
    if not text:
        return ""
    meaning = meaning_of(field, text, layout)
    if meaning:
        return meaning
    if field.tipo == "data":
        return format_date(text)
    if field.tipo in {"dinheiro", "decimal", "percentual", "inteiro"}:
        number = parse_decimal(text)
        if number is None:
            return text
        if field.tipo == "dinheiro":
            return format_brl(number)
        if field.tipo == "percentual":
            return f"{format_number(number, 4)}%"
        return format_number(number)
    return text


def field_values(register: SpedRegisterLayout | None, raw_fields: list[str]) -> dict[str, str]:
    """Associa os valores brutos (sem o REG) aos nomes de campo do leiaute."""
    values: dict[str, str] = {}
    campos = register.campos if register else []
    for idx, raw in enumerate(raw_fields):
        name = campos[idx].nome if idx < len(campos) else f"CAMPO_{idx + 2:02d}"
        values[name] = raw
    return values


def render_label(
    register: SpedRegisterLayout | None,
    raw_fields: list[str],
    layout: SpedLayout,
) -> str:
    """Rótulo legível do registro a partir do template `rotulo` do leiaute."""
    if register is None:
        return "Registro não descrito no leiaute"
    if not register.rotulo:
        return register.nome
    values = field_values(register, raw_fields)
    by_name = {field.nome: field for field in register.campos}

    def _sub(match: re.Match[str]) -> str:
        name = match.group(1)
        field = by_name.get(name)
        raw = values.get(name, "")
        if field is None:
            return raw
        return format_field(field, raw, layout) or "—"

    return _TEMPLATE_RE.sub(_sub, register.rotulo).strip()
