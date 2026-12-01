"""Conciliação XML × SPED (Spec 0019, H3).

Cruza as notas fiscais (XML) com a escrituração (C100 e C170 da EFD ICMS/IPI e da
EFD-Contribuições) pela chave da NF-e. Função pura sobre os arquivos do lote: determinística, local
e sem alterar nada. O resultado é guardado na própria execução do Raio-X.

Situações de cada nota, por escrituração:
``confere`` · ``valores_diferentes`` · ``situacao_diferente`` · ``so_no_xml`` · ``so_no_sped``.
Notas fora do período das escriturações não viram "só no XML": ficam em ``fora_do_periodo``.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb
import polars as pl

from app.engine.raiox.lote import SpedNoLote, conteudo_do_lote, raiz, sha256
from app.engine.sped_explorer import SpedExplorer, open_sped_file
from app.parsers.nfe_xml import parse_nfe_directory

TOLERANCIA = Decimal("0.01")
ZERO = Decimal("0")
MONEY = pl.Decimal(18, 2)

#: (campo do C100, coluna do XML, rótulo) — nota inteira
CAMPOS_NOTA: tuple[tuple[str, str, str], ...] = (
    ("VL_DOC", "v_nf", "Total do documento"),
    ("VL_MERC", "v_prod", "Mercadorias"),
    ("VL_DESC", "v_desc", "Desconto"),
    ("VL_ICMS", "v_icms", "ICMS"),
    ("VL_ICMS_ST", "v_icms_st", "ICMS-ST"),
    ("VL_IPI", "v_ipi", "IPI"),
    ("VL_PIS", "v_pis", "PIS"),
    ("VL_COFINS", "v_cofins", "COFINS"),
)
#: (campo do C170, coluna do XML, rótulo) — item a item
CAMPOS_ITEM: tuple[tuple[str, str, str], ...] = (
    ("VL_ITEM", "v_prod", "Valor do item"),
    ("VL_DESC", "v_desc", "Desconto"),
    ("VL_ICMS", "v_icms", "ICMS"),
    ("VL_ICMS_ST", "v_icms_st", "ICMS-ST"),
    ("VL_IPI", "v_ipi", "IPI"),
    ("VL_PIS", "v_pis", "PIS"),
    ("VL_COFINS", "v_cofins", "COFINS"),
)
_CANCELADA_SPED = {"02", "03"}  # COD_SIT: cancelado e cancelado extemporâneo
_DENEGADA_SPED = {"04", "05"}  # denegado e numeração inutilizada

NOTAS_SCHEMA: dict[str, Any] = {
    "tipo": pl.String(),
    "chave_nfe": pl.String(),
    "numero_nf": pl.Int64(),
    "data_emissao": pl.String(),
    "operacao": pl.String(),
    "participante": pl.String(),
    "situacao": pl.String(),
    "situacao_xml": pl.String(),
    "situacao_sped": pl.String(),
    "arquivo_sped": pl.String(),
    "campos_diferentes": pl.String(),
    "comparacao_json": pl.String(),
    "itens_diferentes": pl.Int64(),
    "v_nf_xml": MONEY,
    "v_doc_sped": MONEY,
}


@dataclass
class ResultadoConciliacao:
    notas: pl.DataFrame
    itens: pl.DataFrame
    meta: dict[str, Any] = field(default_factory=dict)


def _d(v: Any) -> Decimal | None:
    if v is None:
        return None
    return v if isinstance(v, Decimal) else Decimal(str(v))


def _igual(xml: Decimal | None, sped: Decimal | None) -> bool:
    """Campo ausente no XML confere com R$ 0,00 escriturado (o SPED exige 0,00 sem valor)."""
    a = xml if xml is not None else ZERO
    b = sped if sped is not None else ZERO
    return abs(a - b) <= TOLERANCIA


def _notas_xml(pasta: Path) -> tuple[pl.DataFrame, pl.DataFrame]:
    """(notas, itens) do XML. Soma só o que existe: uma coluna toda vazia segue vazia."""
    out = parse_nfe_directory(pasta)
    itens = out.approved_df
    if itens.height == 0:
        return itens, itens

    def soma(col: str) -> pl.Expr:
        return pl.when(pl.col(col).is_not_null().any()).then(pl.col(col).sum()).alias(col)

    notas = itens.group_by("chave_nfe", maintain_order=True).agg(
        pl.col("numero_nf").first(),
        pl.col("data_emissao").first(),
        pl.col("cnpj_emit").first(),
        pl.col("razao_emit").first(),
        pl.col("cnpj_dest").first(),
        pl.col("razao_dest").first(),
        pl.col("status_nfe").first(),
        pl.col("tp_nf").first(),
        pl.col("v_nf_cabecalho").first().alias("v_nf"),
        *[
            soma(c)
            for c in ("v_prod", "v_desc", "v_icms", "v_icms_st", "v_ipi", "v_pis", "v_cofins")
        ],
    )
    return notas, itens


def _tabela_sped(path: Path, reg: str) -> pl.DataFrame:
    """Registro de um SPED com as linhas com alerta incluídas (alerta não apaga a escrituração)."""
    resumo = open_sped_file(path)
    aprov, excl = SpedExplorer(resumo.sped_id).register_table(reg)
    excl = excl.drop([c for c in ("motivo_exclusao", "regra_id") if c in excl.columns])
    return pl.concat([aprov, excl], how="diagonal_relaxed").sort("linha")


def _situacao_sped(cod_sit: str | None) -> str:
    if cod_sit in _CANCELADA_SPED:
        return "CANCELADA"
    if cod_sit in _DENEGADA_SPED:
        return "DENEGADA"
    return "AUTORIZADA"


def _operacao(tp_nf: str | None, cnpj_emit: str | None, empresa: str) -> str:
    if raiz(cnpj_emit) == raiz(empresa):
        return "Saída" if tp_nf != "0" else "Entrada (emissão própria)"
    return "Entrada"


def conciliar(pasta: Path, cnpj_empresa: str) -> ResultadoConciliacao:
    """Concilia as notas do lote com cada escrituração SPED da empresa enviada no lote."""
    conteudo = conteudo_do_lote(pasta)
    speds = [s for s in conteudo.speds if raiz(s.cnpj) == raiz(cnpj_empresa)]
    notas_xml, itens_xml = _notas_xml(pasta)
    linhas: list[dict[str, Any]] = []
    linhas_itens: list[dict[str, Any]] = []
    meta: dict[str, Any] = {
        "empresa": cnpj_empresa,
        "arquivos": [],
        "periodos": {},
        "fora_do_periodo": {},
        "documentos_sem_chave": {},
    }
    for tipo in ("efd_icms_ipi", "efd_contribuicoes"):
        do_tipo = sorted(
            (s for s in speds if s.tipo == tipo), key=lambda s: (s.competencia, s.arquivo)
        )
        if not do_tipo:
            continue
        vigentes = _vigentes(do_tipo)
        c100 = pl.concat(
            [_tabela_sped(pasta / s.arquivo, "C100") for s in vigentes], how="diagonal_relaxed"
        )
        c170 = pl.concat(
            [_tabela_sped(pasta / s.arquivo, "C170") for s in vigentes], how="diagonal_relaxed"
        )
        nomes_part: dict[str, str] = {}
        for arq_v in vigentes:
            for r in _tabela_sped(pasta / arq_v.arquivo, "0150").iter_rows(named=True):
                nomes_part.setdefault(str(r.get("COD_PART") or ""), str(r.get("NOME") or ""))
        for arq in do_tipo:
            meta["arquivos"].append(
                {
                    **arq.model_dump(),
                    "sha256": sha256(pasta / arq.arquivo),
                    "vigente": arq in vigentes,
                }
            )
        inicio = min(s.dt_ini for s in vigentes)
        fim = max(s.dt_fin for s in vigentes)
        meta["periodos"][tipo] = {"inicio": inicio, "fim": fim}
        com_chave = c100.filter(pl.col("CHV_NFE").fill_null("").str.len_chars() == 44)
        meta["documentos_sem_chave"][tipo] = c100.height - com_chave.height
        por_chave = {
            r["CHV_NFE"]: r
            for r in com_chave.unique("CHV_NFE", keep="first", maintain_order=True).iter_rows(
                named=True
            )
        }
        itens_sped = (
            c170.filter(pl.col("c100_CHV_NFE").fill_null("").str.len_chars() == 44)
            if c170.height
            else c170
        )
        fora = 0
        vistas: set[str] = set()
        for x in notas_xml.iter_rows(named=True) if notas_xml.height else []:
            chave = x["chave_nfe"]
            da_empresa = raiz(cnpj_empresa) in (raiz(x["cnpj_emit"]), raiz(x["cnpj_dest"]))
            if not da_empresa:
                continue
            s = por_chave.get(chave)
            if s is None:
                data = str(x["data_emissao"] or "")[:10]
                if not (inicio <= data <= fim):
                    fora += 1
                    continue
                linhas.append(_linha(tipo, x, None, "so_no_xml", [], {}, 0, cnpj_empresa))
                continue
            vistas.add(chave)
            sit_xml = str(x["status_nfe"])
            sit_sped = _situacao_sped(s.get("COD_SIT"))
            comparacao: dict[str, dict[str, str | None]] = {}
            diferentes: list[str] = []
            if (sit_xml == "CANCELADA") != (sit_sped == "CANCELADA"):
                situacao = "situacao_diferente"
            else:
                if sit_sped == "AUTORIZADA":
                    for campo, col, rotulo in CAMPOS_NOTA:
                        vx, vs = _d(x.get(col)), _d(s.get(campo))
                        comparacao[rotulo] = {"xml": _txt(vx), "sped": _txt(vs)}
                        if not _igual(vx, vs):
                            diferentes.append(rotulo)
                n_itens, itens_comp = _comparar_itens(
                    tipo, chave, itens_xml, itens_sped, sit_sped == "AUTORIZADA"
                )
                linhas_itens += itens_comp
                situacao = "valores_diferentes" if diferentes or n_itens else "confere"
                linhas.append(
                    _linha(tipo, x, s, situacao, diferentes, comparacao, n_itens, cnpj_empresa)
                )
                continue
            linhas.append(_linha(tipo, x, s, situacao, diferentes, comparacao, 0, cnpj_empresa))
        for chave, s in por_chave.items():
            if chave not in vistas:
                nome = nomes_part.get(str(s.get("COD_PART") or ""), "")
                linhas.append(
                    _linha(
                        tipo, None, {**s, "_NOME_PART": nome}, "so_no_sped", [], {}, 0, cnpj_empresa
                    )
                )
        meta["fora_do_periodo"][tipo] = fora
    notas = pl.DataFrame(linhas, schema=NOTAS_SCHEMA).sort(
        "tipo", "situacao", "data_emissao", "numero_nf", "chave_nfe", nulls_last=True
    )
    itens = pl.DataFrame(linhas_itens, schema=ITENS_SCHEMA).sort("tipo", "chave_nfe", "n_item")
    meta["contagens"] = {
        tipo: notas.filter(pl.col("tipo") == tipo)["situacao"]
        .value_counts()
        .sort("situacao")
        .to_dicts()
        for tipo in meta["periodos"]
    }
    return ResultadoConciliacao(notas=notas, itens=itens, meta=meta)


ITENS_SCHEMA: dict[str, Any] = {
    "tipo": pl.String(),
    "chave_nfe": pl.String(),
    "n_item": pl.Int64(),
    "descricao": pl.String(),
    "situacao": pl.String(),  # confere | valores_diferentes | so_no_xml | so_no_sped
    "campos_diferentes": pl.String(),
    "comparacao_json": pl.String(),
}


def _vigentes(speds: list[SpedNoLote]) -> list[SpedNoLote]:
    """Um arquivo por estabelecimento e competência: a retificadora vale sobre a original."""
    escolhidos: dict[tuple[str, str], SpedNoLote] = {}
    for s in sorted(speds, key=lambda s: (s.retificadora, s.arquivo)):
        escolhidos[(s.cnpj, s.competencia)] = s
    return sorted(escolhidos.values(), key=lambda s: (s.competencia, s.cnpj, s.arquivo))


def _txt(v: Decimal | None) -> str | None:
    return None if v is None else f"{v:.2f}"


def _linha(
    tipo: str,
    x: dict[str, Any] | None,
    s: dict[str, Any] | None,
    situacao: str,
    diferentes: list[str],
    comparacao: dict[str, Any],
    n_itens: int,
    empresa: str,
) -> dict[str, Any]:
    if x is not None:
        propria = raiz(x["cnpj_emit"]) == raiz(empresa)
        participante = (
            (x["razao_dest"] or x["cnpj_dest"]) if propria else (x["razao_emit"] or x["cnpj_emit"])
        )
        operacao = _operacao(x.get("tp_nf"), x["cnpj_emit"], empresa)
        numero, data, chave = x["numero_nf"], str(x["data_emissao"] or "")[:10], x["chave_nfe"]
    else:
        assert s is not None
        participante = s.get("_NOME_PART") or s.get("COD_PART") or ""
        operacao = "Saída" if s.get("IND_OPER") == "1" else "Entrada"
        numero = int(s["NUM_DOC"]) if str(s.get("NUM_DOC") or "").isdigit() else None
        data, chave = str(s.get("DT_DOC") or "")[:10], s["CHV_NFE"]
    return {
        "tipo": tipo,
        "chave_nfe": chave,
        "numero_nf": numero,
        "data_emissao": data,
        "operacao": operacao,
        "participante": participante,
        "situacao": situacao,
        "situacao_xml": str(x["status_nfe"]) if x is not None else None,
        "situacao_sped": _situacao_sped(s.get("COD_SIT")) if s is not None else None,
        "arquivo_sped": s.get("arquivo") if s is not None else None,
        "campos_diferentes": ", ".join(diferentes),
        "comparacao_json": json.dumps(comparacao, ensure_ascii=False),
        "itens_diferentes": n_itens,
        "v_nf_xml": _d(x.get("v_nf")) if x is not None else None,
        "v_doc_sped": _d(s.get("VL_DOC")) if s is not None else None,
    }


def _comparar_itens(
    tipo: str, chave: str, itens_xml: pl.DataFrame, itens_sped: pl.DataFrame, comparar: bool
) -> tuple[int, list[dict[str, Any]]]:
    """Item a item, quando o SPED tem C170 da nota. Devolve (itens com diferença, linhas)."""
    if not comparar or itens_sped.height == 0:
        return 0, []
    sped = itens_sped.filter(pl.col("c100_CHV_NFE") == chave)
    if sped.height == 0:
        return 0, []  # o SPED não detalha os itens desta nota (ex.: saída própria só com C190)
    xml = itens_xml.filter(pl.col("chave_nfe") == chave)
    por_n_xml = {int(r["n_item"]): r for r in xml.iter_rows(named=True)}
    por_n_sped = {
        int(r["NUM_ITEM"]): r
        for r in sped.iter_rows(named=True)
        if str(r.get("NUM_ITEM") or "").isdigit()
    }
    saida: list[dict[str, Any]] = []
    diferentes = 0
    for n in sorted(set(por_n_xml) | set(por_n_sped)):
        rx, rs = por_n_xml.get(n), por_n_sped.get(n)
        descricao = (
            (rx or {}).get("x_prod")
            or (rs or {}).get("DESCR_COMPL")
            or (rs or {}).get("COD_ITEM")
            or ""
        )
        if rx is None or rs is None:
            diferentes += 1
            saida.append(
                {
                    "tipo": tipo,
                    "chave_nfe": chave,
                    "n_item": n,
                    "descricao": descricao,
                    "situacao": "so_no_sped" if rx is None else "so_no_xml",
                    "campos_diferentes": "",
                    "comparacao_json": "{}",
                }
            )
            continue
        comp: dict[str, dict[str, str | None]] = {}
        dif: list[str] = []
        for campo, col, rotulo in CAMPOS_ITEM:
            vx, vs = _d(rx.get(col)), _d(rs.get(campo))
            comp[rotulo] = {"xml": _txt(vx), "sped": _txt(vs)}
            if not _igual(vx, vs):
                dif.append(rotulo)
        diferentes += bool(dif)
        saida.append(
            {
                "tipo": tipo,
                "chave_nfe": chave,
                "n_item": n,
                "descricao": descricao,
                "situacao": "valores_diferentes" if dif else "confere",
                "campos_diferentes": ", ".join(dif),
                "comparacao_json": json.dumps(comp, ensure_ascii=False),
            }
        )
    return diferentes, saida


# --------------------------------------------------------------------------- guardar e ler


def guardar(db_path: Path, res: ResultadoConciliacao) -> None:
    """Grava a conciliação no DuckDB da execução (some junto com a análise)."""
    with duckdb.connect(str(db_path)) as conn:
        for nome, df in (("conciliacao_notas", res.notas), ("conciliacao_itens", res.itens)):
            conn.execute(f"DROP TABLE IF EXISTS {nome}")
            conn.register("_df", df.to_arrow())
            conn.execute(f"CREATE TABLE {nome} AS SELECT * FROM _df")
            conn.unregister("_df")
        conn.execute("DROP TABLE IF EXISTS conciliacao_meta")
        conn.execute("CREATE TABLE conciliacao_meta (meta_json VARCHAR)")
        conn.execute(
            "INSERT INTO conciliacao_meta VALUES (?)",
            [json.dumps(res.meta, ensure_ascii=False, sort_keys=True, default=str)],
        )


def ler(db_path: Path) -> ResultadoConciliacao | None:
    # Mesma configuração das outras conexões da execução (o DuckDB recusa configurações diferentes
    # para o mesmo arquivo no mesmo processo)
    with duckdb.connect(str(db_path)) as conn:
        existe = conn.execute(
            "SELECT count(*) FROM information_schema.tables WHERE table_name = 'conciliacao_meta'"
        ).fetchall()
        if not existe or not existe[0][0]:
            return None
        notas = pl.from_arrow(conn.sql("SELECT * FROM conciliacao_notas").to_arrow_table())
        itens = pl.from_arrow(conn.sql("SELECT * FROM conciliacao_itens").to_arrow_table())
        meta = conn.execute("SELECT meta_json FROM conciliacao_meta").fetchall()
    assert isinstance(notas, pl.DataFrame) and isinstance(itens, pl.DataFrame)
    return ResultadoConciliacao(
        notas=notas.cast(NOTAS_SCHEMA),  # type: ignore[arg-type]
        itens=itens.cast(ITENS_SCHEMA),  # type: ignore[arg-type]
        meta=json.loads(meta[0][0]),
    )
