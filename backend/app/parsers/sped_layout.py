"""Carregamento do leiaute SPED declarativo e formatação didática de valores (Spec 0002)."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from pathlib import Path

import yaml

from app.config import LAYOUTS_DIR
from app.domain.guias import DOC_NAMES, SPED_NAMES
from app.domain.privacy import mask_cpf
from app.domain.sped import SpedBlockLayout, SpedFieldLayout, SpedLayout, SpedRegisterLayout

_TEMPLATE_RE = re.compile(r"\{([A-Z0-9_]+)\}")


_ENUM_RE = re.compile(
    r"(?:^|[;:.]\s*)([0-9A-Z]{1,3})\s*[-–]\s*([^;]{2,90}?)(?=;|$|\s[0-9A-Z]{1,3}\s*[-–]\s)"
)


def _load_curated(layout_id: str, base_dir: Path | None) -> SpedLayout:
    if not re.fullmatch(r"[a-z0-9_]+", layout_id):
        raise ValueError("Identificador de leiaute inválido.")
    path = (base_dir or LAYOUTS_DIR) / f"{layout_id}.yaml"
    if not path.is_file():
        raise FileNotFoundError(f"Leiaute '{layout_id}' não encontrado.")
    with path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    return SpedLayout.model_validate(raw)


def _field_kind(nome: str, tipo: str | None, decimais: int | None, descricao: str = "") -> str:
    if nome.startswith(("DT_", "DATA_")) or nome in {"DT", "DATA"}:
        return "data"
    if tipo == "N" and nome.startswith("ALIQ") and "reais" in descricao.lower():
        return "decimal"
    if tipo == "N" and nome.startswith("ALIQ"):
        return "percentual"
    if tipo == "N" and decimais == 2 and nome.startswith(("VL", "VAL", "SLD", "VR_")):
        return "dinheiro"
    if tipo == "N" and decimais is not None and decimais > 0:
        return "decimal"
    if nome.startswith(("QTD_LIN", "QTD_REG")):
        return "inteiro"
    return "texto"


def _enum_values(descricao: str) -> dict[str, str]:
    """Códigos listados na descrição do campo ("0 - Entrada; 1 - Saída"); vale a última lista."""
    found: dict[str, str] = {}
    marker = descricao.rfind("passará a ser")
    text = descricao[marker:] if marker >= 0 else descricao
    for code, meaning in _ENUM_RE.findall(text):
        found[code] = meaning.strip(" .;")
    return found if len(found) >= 2 else {}


def _short_title(descricao: str, nome: str) -> str:
    first = re.split(r"[:;]|\s[0-9A-Z]{1,3}\s*[-–]\s", descricao, maxsplit=1)[0].strip(" .")
    return first[:90] if first else nome


def _sentence_case(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if text.isupper():
        text = text.capitalize()
    return text


@lru_cache(maxsize=4)
def load_layout(layout_id: str = "efd_icms_ipi", base_dir: Path | None = None) -> SpedLayout:
    """Leiaute de leitura: catálogo do Guia Prático + textos didáticos do leiaute curado.

    Registros, níveis e campos vêm do Guia (todos os registros do SPED). O leiaute curado
    (`layouts/<id>.yaml`) sobrepõe nome, descrição, rótulo, pais e — quando define campos —
    os campos com suas explicações verificadas.
    """
    from app.rules.guias import load_guia  # import tardio: evita ciclo de importação

    try:
        curated = _load_curated(layout_id, base_dir)
    except FileNotFoundError:
        # Sem leiaute curado (ECD, ECF): tudo vem do catálogo do manual oficial
        guia = load_guia(layout_id)
        curated = SpedLayout(
            layout_id=layout_id,
            nome=SPED_NAMES.get(layout_id, layout_id),
            versao="catálogo",
            fonte=f"{DOC_NAMES.get(layout_id, 'Manual oficial')} — Portal SPED",
            blocos={c: SpedBlockLayout(nome=n) for c, n in guia.blocos.items()},
            registros=[],
        )
    try:
        guia = load_guia(layout_id)
    except (FileNotFoundError, ValueError):
        return curated

    valores = dict(curated.valores)
    registers: dict[str, SpedRegisterLayout] = {}
    for reg in guia.registros:
        campos: list[SpedFieldLayout] = []
        for campo in reg.campos:
            if campo.nome == "REG":
                continue
            enum = _enum_values(campo.descricao)
            key = f"{reg.codigo}.{campo.nome}"
            if enum:
                valores[key] = enum
            campos.append(
                SpedFieldLayout(
                    nome=campo.nome,
                    titulo=_short_title(campo.descricao, campo.nome),
                    explicacao=re.sub(r"\s+", " ", campo.descricao)[:400],
                    tipo=_field_kind(campo.nome, campo.tipo, campo.decimais, campo.descricao),
                    valores=key if enum else None,
                    pessoal=campo.nome in {"CPF", "CPF_PART"},
                )
            )
        registers[reg.codigo] = SpedRegisterLayout(
            codigo=reg.codigo,
            nivel=reg.nivel if reg.nivel is not None else fallback_level(reg.codigo),
            nome=_sentence_case(reg.titulo)[:140],
            descricao=_sentence_case(reg.descricao)[:600],
            campos=campos,
        )

    for cur in curated.registros:
        base = registers.get(cur.codigo)
        if base is None:
            registers[cur.codigo] = cur
            continue
        registers[cur.codigo] = base.model_copy(
            update={
                "nivel": cur.nivel,
                "nome": cur.nome,
                "descricao": cur.descricao or base.descricao,
                "rotulo": cur.rotulo or base.rotulo,
                "pais": cur.pais or base.pais,
                "campos": cur.campos or base.campos,
            }
        )

    ordered = sorted(registers.values(), key=lambda r: r.codigo)
    return curated.model_copy(
        update={
            "versao": f"{curated.versao} + Guia {guia.versao_guia}",
            "fonte": f"{curated.fonte}; catálogo extraído do Guia Prático {guia.versao_guia}",
            "valores": valores,
            "registros": ordered,
        }
    )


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
