"""Parser determinístico de XMLs de NF-e para Polars + Check-up nativo de Data Quality Fiscal."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import polars as pl
from defusedxml import DefusedXmlException
from defusedxml import ElementTree as SafeET

from app.domain.models import DataQualityIssue, DataQualityReport
from app.domain.privacy import mask_cpf

#: Tamanho máximo de um XML de NF-e aceito na ingestão (arquivos reais raramente passam de 2 MB).
MAX_XML_FILE_BYTES = 25 * 1024 * 1024

#: Valores monetários usam decimal de precisão fixa (Constituição Art. I §5).
MONEY = pl.Decimal(precision=18, scale=2)
_CENT = Decimal("0.01")

NFE_SCHEMA: dict[str, pl.DataType] = {
    "arquivo": pl.String(),
    "chave_nfe": pl.String(),
    "numero_nf": pl.Int64(),
    "serie": pl.String(),
    "data_emissao": pl.String(),
    "uf_emit": pl.String(),
    "cnpj_emit": pl.String(),
    "cpf_emit": pl.String(),
    "razao_emit": pl.String(),
    "uf_dest": pl.String(),
    "cnpj_dest": pl.String(),
    "cpf_dest": pl.String(),
    "razao_dest": pl.String(),
    "status_nfe": pl.String(),
    "c_stat": pl.String(),
    "n_item": pl.Int64(),
    "c_prod": pl.String(),
    "x_prod": pl.String(),
    "ncm": pl.String(),
    "cfop": pl.String(),
    "cst_icms": pl.String(),
    "v_prod": MONEY,
    "v_bc_icms": MONEY,
    "p_icms": pl.Float64(),
    "v_icms": MONEY,
    "v_prod_cabecalho": MONEY,
    "v_nf_cabecalho": MONEY,
}

EXCLUDED_NFE_SCHEMA: dict[str, pl.DataType] = {
    **NFE_SCHEMA,
    "motivo_exclusao": pl.String(),
    "regra_id": pl.String(),
}


@dataclass(frozen=True)
class NFeIngestionOutput:
    """Resultado completo da ingestão determinística de um lote de XMLs de NF-e."""

    approved_df: pl.DataFrame
    excluded_df: pl.DataFrame
    data_quality: DataQualityReport
    total_input_rows: int


def _local_name(tag: str) -> str:
    """Remove o prefixo de namespace XML `{uri}tag` retornando apenas `tag`."""
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def _find_child(element: ET.Element | None, name: str) -> ET.Element | None:
    if element is None:
        return None
    for child in element:
        if _local_name(child.tag) == name:
            return child
    return None


def _find_descendant(element: ET.Element | None, name: str) -> ET.Element | None:
    if element is None:
        return None
    for node in element.iter():
        if _local_name(node.tag) == name:
            return node
    return None


def _find_children(element: ET.Element | None, name: str) -> list[ET.Element]:
    if element is None:
        return []
    return [child for child in element if _local_name(child.tag) == name]


def _text(element: ET.Element | None, child_name: str, default: str = "") -> str:
    child = _find_child(element, child_name)
    if child is None or child.text is None:
        return default
    return child.text.strip()


def _to_money(value: str) -> Decimal:
    """Converte texto monetário do XML em Decimal exato com 2 casas (sem passar por float)."""
    if not value:
        return Decimal("0.00")
    try:
        return Decimal(value.strip().replace(",", ".")).quantize(_CENT)
    except (InvalidOperation, ValueError):
        return Decimal("0.00")


def _to_int(value: str) -> int:
    if not value:
        return 0
    try:
        return int(value)
    except ValueError:
        return 0


def _classify_status(c_stat: str) -> str:
    if c_stat in {"101", "135", "151"}:
        return "CANCELADA"
    if c_stat in {"110", "301", "302"}:
        return "DENEGADA"
    if c_stat in {"100", "150", ""}:
        return "AUTORIZADA"
    return f"STATUS_{c_stat}"


def _optional_money(value: str) -> Decimal | None:
    """Valor monetário opcional: tag ausente ou inválida fica vazia (nunca vira zero)."""
    if not value.strip():
        return None
    try:
        return Decimal(value.strip().replace(",", ".")).quantize(_CENT)
    except (InvalidOperation, ValueError):
        return None


def _optional_float(value: str) -> float | None:
    if not value.strip():
        return None
    try:
        return round(float(value.strip().replace(",", ".")), 4)
    except ValueError:
        return None


def _extract_icms_fields(
    imposto_el: ET.Element | None,
) -> tuple[str, Decimal | None, float | None, Decimal | None]:
    """Extrai CST/CSOSN, base de cálculo, alíquota e valor de ICMS independente do grupo ICMSxx.

    Tags ausentes (ex.: item isento, sem vBC) ficam vazias: a conferência de impostos marca o
    item como "Dados insuficientes" em vez de tratar o vazio como zero (Spec 0015).
    """
    icms_el = _find_child(imposto_el, "ICMS")
    if icms_el is None or len(icms_el) == 0:
        return ("", None, None, None)

    icms_group = icms_el[0]
    cst = _text(icms_group, "CST") or _text(icms_group, "CSOSN")
    v_bc = _optional_money(_text(icms_group, "vBC"))
    p_icms = _optional_float(_text(icms_group, "pICMS"))
    v_icms = _optional_money(_text(icms_group, "vICMS"))
    return (cst, v_bc, p_icms, v_icms)


def parse_single_nfe_xml(xml_path: Path) -> list[dict[str, Any]]:
    """Extrai todos os itens de um arquivo XML de NF-e em dicionários planos."""
    if xml_path.stat().st_size > MAX_XML_FILE_BYTES:
        raise ValueError(
            f"Arquivo maior que o limite de {MAX_XML_FILE_BYTES // (1024 * 1024)} MB para NF-e."
        )
    # defusedxml bloqueia DTD, entidades externas e expansão de entidades ("billion laughs")
    tree = SafeET.parse(xml_path, forbid_dtd=True)
    root = tree.getroot()

    inf_nfe = _find_descendant(root, "infNFe")
    if inf_nfe is None:
        raise ValueError(f"Arquivo '{xml_path.name}' não contém tag <infNFe>.")

    raw_id = inf_nfe.attrib.get("Id", "")
    chave_nfe = raw_id[3:] if raw_id.startswith("NFe") else raw_id
    inf_prot = _find_descendant(root, "infProt")
    if not chave_nfe and inf_prot is not None:
        chave_nfe = _text(inf_prot, "chNFe")

    c_stat = _text(inf_prot, "cStat", default="100") if inf_prot is not None else "100"
    status_nfe = _classify_status(c_stat)

    ide = _find_child(inf_nfe, "ide")
    emit = _find_child(inf_nfe, "emit")
    ender_emit = _find_child(emit, "enderEmit")
    dest = _find_child(inf_nfe, "dest")
    ender_dest = _find_child(dest, "enderDest")
    total = _find_child(inf_nfe, "total")
    icms_tot = _find_child(total, "ICMSTot")

    numero_nf = _to_int(_text(ide, "nNF"))
    serie = _text(ide, "serie", default="1")
    dh_emi = _text(ide, "dhEmi") or _text(ide, "dEmi")
    data_emissao = dh_emi[:10] if len(dh_emi) >= 10 else dh_emi

    uf_emit = _text(ender_emit, "UF").upper()
    # CPF (pessoa física) é dado pessoal e fica em coluna própria, nunca misturado ao CNPJ
    cnpj_emit = _text(emit, "CNPJ")
    cpf_emit = _text(emit, "CPF")
    razao_emit = _text(emit, "xNome")

    uf_dest = _text(ender_dest, "UF").upper()
    cnpj_dest = _text(dest, "CNPJ")
    cpf_dest = _text(dest, "CPF")
    razao_dest = _text(dest, "xNome")

    v_prod_cabecalho = _to_money(_text(icms_tot, "vProd"))
    v_nf_cabecalho = _to_money(_text(icms_tot, "vNF"))

    rows: list[dict[str, Any]] = []
    for det in _find_children(inf_nfe, "det"):
        n_item = _to_int(det.attrib.get("nItem", "0"))
        prod = _find_child(det, "prod")
        imposto = _find_child(det, "imposto")
        cst_icms, v_bc_icms, p_icms, v_icms = _extract_icms_fields(imposto)

        rows.append(
            {
                "arquivo": xml_path.name,
                "chave_nfe": chave_nfe,
                "numero_nf": numero_nf,
                "serie": serie,
                "data_emissao": data_emissao,
                "uf_emit": uf_emit,
                "cnpj_emit": cnpj_emit,
                "cpf_emit": cpf_emit,
                "razao_emit": razao_emit,
                "uf_dest": uf_dest,
                "cnpj_dest": cnpj_dest,
                "cpf_dest": cpf_dest,
                "razao_dest": razao_dest,
                "status_nfe": status_nfe,
                "c_stat": c_stat,
                "n_item": n_item,
                "c_prod": _text(prod, "cProd"),
                "x_prod": _text(prod, "xProd"),
                "ncm": _text(prod, "NCM"),
                "cfop": _text(prod, "CFOP"),
                "cst_icms": cst_icms,
                "v_prod": _to_money(_text(prod, "vProd")),
                "v_bc_icms": v_bc_icms,
                "p_icms": p_icms,
                "v_icms": v_icms,
                "v_prod_cabecalho": v_prod_cabecalho,
                "v_nf_cabecalho": v_nf_cabecalho,
            }
        )

    return rows


def parse_nfe_directory(directory: Path) -> NFeIngestionOutput:
    """Lê todos os XMLs de um diretório em Polars e executa Data Quality Fiscal nativo."""
    if not directory.exists() or not directory.is_dir():
        raise FileNotFoundError(f"Diretório de XMLs não encontrado: {directory}")

    xml_files = sorted(directory.glob("*.xml"), key=lambda p: p.name.lower())
    issues: list[DataQualityIssue] = []
    all_rows: list[dict[str, Any]] = []

    for xml_path in xml_files:
        try:
            file_rows = parse_single_nfe_xml(xml_path)
            all_rows.extend(file_rows)
        except DefusedXmlException:
            issues.append(
                DataQualityIssue(
                    severidade="error",
                    codigo="XML_UNSAFE",
                    titulo="XML inválido ou inseguro",
                    descricao=(
                        f"O arquivo '{xml_path.name}' contém construções XML não permitidas "
                        "(DTD ou entidades) e foi ignorado por segurança. NF-e legítimas "
                        "não usam esses recursos."
                    ),
                    arquivo=xml_path.name,
                )
            )
        except Exception as exc:  # noqa: BLE001
            issues.append(
                DataQualityIssue(
                    severidade="error",
                    codigo="XML_PARSE_ERROR",
                    titulo="Erro ao interpretar arquivo XML",
                    descricao=f"Não foi possível ler '{xml_path.name}': {exc}",
                    arquivo=xml_path.name,
                )
            )

    if not all_rows:
        empty_approved = pl.DataFrame(schema=NFE_SCHEMA)
        empty_excluded = pl.DataFrame(schema=EXCLUDED_NFE_SCHEMA)
        report = DataQualityReport(
            arquivos_lidos=len(xml_files),
            notas_unicas=0,
            itens_lidos=0,
            total_erros=sum(1 for item in issues if item.severidade == "error"),
            total_alertas=sum(1 for item in issues if item.severidade == "warning"),
            issues=issues,
        )
        return NFeIngestionOutput(
            approved_df=empty_approved,
            excluded_df=empty_excluded,
            data_quality=report,
            total_input_rows=0,
        )

    raw_df = pl.DataFrame(all_rows, schema=NFE_SCHEMA).sort(["arquivo", "chave_nfe", "n_item"])

    # 1. Detecção de duplicidade de chave NF-e em arquivos distintos
    first_file_per_key = (
        raw_df.group_by("chave_nfe")
        .agg(
            pl.col("arquivo").sort().first().alias("_primeiro_arquivo"),
            pl.col("arquivo").n_unique().alias("_qtd_arquivos"),
        )
        .sort("chave_nfe")
    )

    joined_df = raw_df.join(first_file_per_key, on="chave_nfe", how="left")
    duplicate_mask = pl.col("arquivo") != pl.col("_primeiro_arquivo")

    duplicates_df = joined_df.filter(duplicate_mask)
    if duplicates_df.height > 0:
        dup_summary = (
            duplicates_df.select(["chave_nfe", "arquivo", "_primeiro_arquivo"])
            .unique()
            .sort(["chave_nfe", "arquivo"])
        )
        for row in dup_summary.iter_rows(named=True):
            issues.append(
                DataQualityIssue(
                    severidade="error",
                    codigo="DUPLICATE_CHAVE_NFE",
                    titulo="Duplicidade de chave NF-e detectada",
                    descricao=(
                        f"O arquivo '{row['arquivo']}' repete a chave {row['chave_nfe']}, "
                        f"já ingerida em '{row['_primeiro_arquivo']}'. Os itens duplicados "
                        "foram movidos para a Trilha de Exclusões para evitar soma em dobro."
                    ),
                    chave_nfe=row["chave_nfe"],
                    arquivo=row["arquivo"],
                    detalhes={"arquivo_original": row["_primeiro_arquivo"]},
                )
            )

        excluded_df = (
            duplicates_df.with_columns(
                pl.format(
                    "Duplicidade de chave NF-e detectada na ingestão (repete o arquivo '{}')",
                    pl.col("_primeiro_arquivo"),
                ).alias("motivo_exclusao"),
                pl.lit("DQ_DUPLICATE_CHAVE_NFE").alias("regra_id"),
            )
            .drop(["_primeiro_arquivo", "_qtd_arquivos"])
            .sort(["chave_nfe", "n_item", "arquivo"])
        )
    else:
        excluded_df = pl.DataFrame(schema=EXCLUDED_NFE_SCHEMA)

    approved_df = (
        joined_df.filter(~duplicate_mask)
        .drop(["_primeiro_arquivo", "_qtd_arquivos"])
        .sort(["chave_nfe", "n_item"])
    )

    # 2. Check-up de notas canceladas ou denegadas
    non_authorized = (
        approved_df.filter(pl.col("status_nfe").is_in(["CANCELADA", "DENEGADA"]))
        .select(["chave_nfe", "arquivo", "numero_nf", "status_nfe", "c_stat"])
        .unique()
        .sort("chave_nfe")
    )
    for row in non_authorized.iter_rows(named=True):
        issues.append(
            DataQualityIssue(
                severidade="error",
                codigo="CANCELLED_OR_DENIED_NFE",
                titulo=f"NF-e {row['status_nfe'].lower()} identificada na entrada",
                descricao=(
                    f"A NF-e nº {row['numero_nf']} ({row['arquivo']}) possui status "
                    f"{row['status_nfe']} (cStat={row['c_stat']}). Recomenda-se excluí-la "
                    "no nó de Filtro Auditável antes da apuração."
                ),
                chave_nfe=row["chave_nfe"],
                arquivo=row["arquivo"],
                detalhes={"status_nfe": row["status_nfe"], "c_stat": row["c_stat"]},
            )
        )

    # 3. Check-up de divergência entre soma dos itens (vProd) e total do cabeçalho
    header_check = (
        approved_df.group_by(["chave_nfe", "arquivo", "numero_nf", "v_prod_cabecalho"])
        .agg(pl.col("v_prod").sum().alias("soma_itens_v_prod"))
        .with_columns(
            (pl.col("v_prod_cabecalho") - pl.col("soma_itens_v_prod"))
            .abs()
            .alias("diferenca_abs")
        )
        .filter(pl.col("diferenca_abs") > pl.lit(Decimal("0.02"), dtype=MONEY))
        .sort("chave_nfe")
    )
    for row in header_check.iter_rows(named=True):
        issues.append(
            DataQualityIssue(
                severidade="error",
                codigo="HEADER_ITEMS_MISMATCH",
                titulo="Divergência entre cabeçalho e soma dos itens",
                descricao=(
                    f"Na NF-e nº {row['numero_nf']} ({row['arquivo']}), o total vProd do "
                    f"cabeçalho (R$ {row['v_prod_cabecalho']:.2f}) difere da soma dos itens "
                    f"(R$ {row['soma_itens_v_prod']:.2f}) em R$ {row['diferenca_abs']:.2f}."
                ),
                chave_nfe=row["chave_nfe"],
                arquivo=row["arquivo"],
                detalhes={
                    "v_prod_cabecalho": float(row["v_prod_cabecalho"]),
                    "soma_itens_v_prod": float(row["soma_itens_v_prod"]),
                    "diferenca_abs": float(row["diferenca_abs"]),
                },
            )
        )

    # 4. Check-up de lacunas de numeração por emitente e série
    seq_df = (
        approved_df.select(
            pl.when(pl.col("cnpj_emit") != "")
            .then(pl.col("cnpj_emit"))
            .otherwise(pl.col("cpf_emit"))
            .alias("doc_emit"),
            "serie",
            "numero_nf",
        )
        .unique()
        .sort(["doc_emit", "serie", "numero_nf"])
    )
    grouped_nums: dict[tuple[str, str], list[int]] = {}
    for row in seq_df.iter_rows(named=True):
        doc = str(row["doc_emit"] or "")
        doc_label = str(mask_cpf(doc)) if len(doc) == 11 else doc
        key = (doc_label, str(row["serie"]))
        grouped_nums.setdefault(key, []).append(int(row["numero_nf"]))

    for (cnpj_emit, serie), nums in sorted(grouped_nums.items()):
        if len(nums) < 2:
            continue
        missing: list[int] = []
        for idx in range(len(nums) - 1):
            curr_num, next_num = nums[idx], nums[idx + 1]
            if next_num - curr_num > 1:
                missing.extend(range(curr_num + 1, next_num))
        if missing:
            missing_preview = ", ".join(str(n) for n in missing[:10])
            issues.append(
                DataQualityIssue(
                    severidade="warning",
                    codigo="SEQUENCE_GAP",
                    titulo="Lacuna na sequência numérica de NF-e",
                    descricao=(
                        f"Para o emitente {cnpj_emit} (série {serie}), há salto de numeração "
                        f"sem os números: {missing_preview}. Verifique inutilização ou "
                        "XMLs faltantes no lote."
                    ),
                    detalhes={
                        "cnpj_emit": cnpj_emit,
                        "serie": serie,
                        "numeros_faltantes": missing,
                    },
                )
            )

    notas_unicas = int(approved_df.select(pl.col("chave_nfe").n_unique()).item())
    report = DataQualityReport(
        arquivos_lidos=len(xml_files),
        notas_unicas=notas_unicas,
        itens_lidos=raw_df.height,
        total_erros=sum(1 for item in issues if item.severidade == "error"),
        total_alertas=sum(1 for item in issues if item.severidade == "warning"),
        issues=issues,
    )

    return NFeIngestionOutput(
        approved_df=approved_df,
        excluded_df=excluded_df,
        data_quality=report,
        total_input_rows=raw_df.height,
    )
