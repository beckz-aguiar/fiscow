"""Raio-X sobre uma execução gravada: fatias (com cache), filtros, itens e regra na versão usada.

As fatias de uma execução são montadas uma vez e guardadas no banco da própria execução
(``raiox_fatias``), então somem junto com ela na retenção ou em "Apagar dados desta análise".
"""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import polars as pl
from pydantic import BaseModel

from app.domain.models import LegalRule, LegalRulePack
from app.engine.manifest import canonical_sha256
from app.engine.raiox.fatias import FATIAS_SCHEMA, Conferencia, componente_do_campo, montar_fatias
from app.engine.store import DuckDBAuditStore
from app.rules.loader import load_rule_pack

CAMPOS_FILTRO = ("operacao", "c_prod", "ncm", "chave_nfe", "cliente", "uf_dest", "item")


class SemNotasError(ValueError):
    """A execução não tem uma entrada de notas fiscais (XML) para o Raio-X."""


def _sem_conferencia(regime: str | None) -> dict[str, str]:
    if regime == "nao_sei":
        return {"pis": "aguardando_regime", "cofins": "aguardando_regime"}
    if regime == "simples":
        return {"pis": "recolhido_das", "cofins": "recolhido_das"}
    return {}


def _tabela_existe(store: DuckDBAuditStore, nome: str) -> bool:
    rows = store.conn.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_name = ?", [nome]
    ).fetchall()  # fetchall: não deixa resultado pendente na conexão do DuckDB
    return bool(rows and rows[0][0])


#: Campos do C170 (e do C100 pai) → colunas no formato das notas (Spec 0017, T-019b)
_SPED_PARA_NFE = {
    "VL_ITEM": "v_prod",
    "VL_DESC": "v_desc",
    "VL_ICMS": "v_icms",
    "VL_ICMS_ST": "v_icms_st",
    "VL_IPI": "v_ipi",
    "VL_PIS": "v_pis",
    "VL_COFINS": "v_cofins",
}


def _texto(df: pl.DataFrame, col: str) -> pl.Expr:
    return pl.col(col).cast(pl.String) if col in df.columns else pl.lit(None, dtype=pl.String)


def itens_do_sped(df: pl.DataFrame) -> pl.DataFrame:
    """Registro C170 no formato das notas, com ``linha`` para ligar às conferências.

    Frete, seguro e outras despesas só existem no C100 (documento) e não entram; o total do
    documento também não, então não há fatia "não explicado" para o SPED.
    """
    # Sem chave (ex.: modelo 01), o documento é identificado pela linha do C100 (e pelo arquivo,
    # quando há mais de um SPED na análise)
    varios = "arquivo" in df.columns and df["arquivo"].n_unique() > 1
    sem_chave = (
        pl.format("Linha {} ({})", _texto(df, "linha_pai"), _texto(df, "arquivo"))
        if varios
        else pl.format("Linha {}", _texto(df, "linha_pai"))
    )
    chave = pl.coalesce(
        pl.when(_texto(df, "c100_CHV_NFE").str.len_chars() > 0).then(_texto(df, "c100_CHV_NFE")),
        sem_chave,
    )
    cod_sit = _texto(df, "c100_COD_SIT")
    out = df.select(
        chave.alias("chave_nfe"),
        pl.col("NUM_ITEM").cast(pl.Int64, strict=False).fill_null(pl.col("linha")).alias("n_item")
        if "NUM_ITEM" in df.columns
        else pl.col("linha").cast(pl.Int64).alias("n_item"),
        _texto(df, "c100_NUM_DOC").cast(pl.Int64, strict=False).alias("numero_nf"),
        _texto(df, "c100_DT_DOC").alias("data_emissao"),
        _texto(df, "CFOP").alias("cfop"),
        _texto(df, "COD_ITEM").alias("c_prod"),
        pl.coalesce(_texto(df, "DESCR_COMPL"), _texto(df, "COD_ITEM")).alias("x_prod"),
        _texto(df, "c100_COD_PART").alias("cnpj_dest"),
        pl.when(cod_sit.is_in(["02", "03"]))
        .then(pl.lit("CANCELADA"))
        .when(cod_sit == "04")
        .then(pl.lit("DENEGADA"))
        .otherwise(pl.lit("AUTORIZADA"))
        .alias("status_nfe"),
        *[
            (pl.col(campo) if campo in df.columns else pl.lit(None))
            .cast(pl.Decimal(18, 2), strict=False)
            .alias(nfe)
            for campo, nfe in _SPED_PARA_NFE.items()
        ],
        pl.col("linha").cast(pl.Int64).alias("linha"),
        _texto(df, "arquivo").alias("arquivo"),
    )
    return out


def _ligar_por_linha(conf: pl.DataFrame, mapa: pl.DataFrame) -> pl.DataFrame:
    """Dá às linhas de uma conferência sobre o SPED a mesma chave (nota, item) das fatias.

    Com vários arquivos SPED a mesma linha se repete: a ligação é por (arquivo, linha).
    """
    if "linha" not in conf.columns:
        return conf
    chaves = (
        ["arquivo", "linha"]
        if "arquivo" in conf.columns and "arquivo" in mapa.columns
        else ["linha"]
    )
    base = conf.drop([c for c in ("chave_nfe", "n_item") if c in conf.columns])
    base = base.with_columns(pl.col("linha").cast(pl.Int64))
    if "arquivo" in base.columns:
        base = base.with_columns(pl.col("arquivo").cast(pl.String))
    return base.join(mapa.select(*chaves, "chave_nfe", "n_item"), on=chaves, how="left")


def fatias_da_execucao(db_path: Path) -> tuple[pl.DataFrame, dict[str, Any]]:
    """Fatias de valor da execução (montadas na primeira consulta e guardadas)."""
    with DuckDBAuditStore(db_path) as store:
        return fatias_do_store(store)


def fatias_do_store(store: DuckDBAuditStore) -> tuple[pl.DataFrame, dict[str, Any]]:
    """Como ``fatias_da_execucao``, com a conexão já aberta (ex.: o Dossiê, durante a execução)."""
    if _tabela_existe(store, "raiox_fatias"):
        df = store.conn.sql("SELECT * FROM raiox_fatias ORDER BY ordem").pl().drop("ordem")
        rows = store.conn.execute("SELECT resumo_json FROM raiox_meta").fetchall()
        resumo = json.loads(str(rows[0][0])) if rows else {}
        return df.cast(FATIAS_SCHEMA), resumo

    _, _, graph, ordem, _ = store.load_run_state()
    by_id = {n.id: n for n in graph.nodes}
    entrada = next((n for n in ordem if by_id[n].type in {"ingest_nfe_xml", "ingest_sped"}), None)
    if entrada is None or (
        by_id[entrada].type == "ingest_sped"
        and str(by_id[entrada].config.get("registro", "C170")).upper() != "C170"
    ):
        raise SemNotasError(
            "A visão Dinheiro funciona com notas fiscais (XML) ou com os itens do SPED "
            "(registro C170). Este fluxo não tem uma dessas entradas."
        )
    # As conferências leem da etapa que as alimenta (a entrada ou "Unir tabelas" com vários SPED)
    primeira_conf = next((n for n in ordem if by_id[n].type == "legal_rule_apply"), None)
    fonte_id = next(
        (e.source for e in graph.edges if primeira_conf and e.target == primeira_conf), entrada
    )
    itens = store.read_node_table(fonte_id, kind="approved")
    fonte_sped: str | None = None
    mapa: pl.DataFrame | None = None
    if by_id[entrada].type == "ingest_sped":
        resumos = store.load_run_state()[4]
        fonte_sped = str(resumos[entrada].metrics.get("sped_kind") or "efd_icms_ipi")
        itens = itens_do_sped(itens)
        mapa = itens.select("arquivo", "linha", "chave_nfe", "n_item")
    snapshots = {nid: pj for nid, _p, _v, _s, pj in store.load_rule_pack_snapshots()}
    conferencias: list[Conferencia] = []
    for nid in ordem:
        node = by_id[nid]
        if node.type != "legal_rule_apply":
            continue
        pack = (
            LegalRulePack.model_validate_json(snapshots[nid])
            if nid in snapshots
            else load_rule_pack(str(node.config.get("rule_pack", "exemplo_revisao_icms")))
        )
        comp = componente_do_campo(pack.campo_valor)
        if comp is None:
            continue
        conferencias.append(
            Conferencia(
                node_id=nid,
                pack_id=pack.pack_id,
                componente=comp.id,
                approved=_ligado(store.read_node_table(nid, kind="approved"), mapa),
                excluded=_ligado(store.read_node_table(nid, kind="excluded"), mapa),
            )
        )
    regime = graph.raiox.regime if graph.raiox else None
    df, resumo = montar_fatias(itens, conferencias, _sem_conferencia(regime))
    resumo["fonte_sped"] = fonte_sped

    resumo_json = json.dumps(resumo, default=str, sort_keys=True)
    store.conn.register("_fatias", df.with_row_index("ordem").to_arrow())
    store.conn.execute("CREATE TABLE raiox_fatias AS SELECT * FROM _fatias")
    store.conn.unregister("_fatias")
    store.conn.execute("CREATE TABLE raiox_meta (resumo_json VARCHAR)")
    store.conn.execute("INSERT INTO raiox_meta VALUES (?)", [resumo_json])
    return df, json.loads(resumo_json)


def _ligado(conf: pl.DataFrame, mapa: pl.DataFrame | None) -> pl.DataFrame:
    return _ligar_por_linha(conf, mapa) if mapa is not None else conf


def parse_filtros(texto: str | None) -> list[tuple[str, str]]:
    """``campo:valor,campo:valor`` → [(campo, valor)]; só campos conhecidos."""
    filtros: list[tuple[str, str]] = []
    for parte in (texto or "").split(","):
        if not parte.strip():
            continue
        campo, _, valor = parte.partition(":")
        if campo not in CAMPOS_FILTRO:
            raise ValueError(f"Filtro desconhecido: '{campo}'.")
        filtros.append((campo, valor))
    return filtros


def aplicar_filtros(df: pl.DataFrame, filtros: list[tuple[str, str]]) -> pl.DataFrame:
    for campo, valor in filtros:
        if campo == "item":
            chave, _, n = valor.partition("#")
            df = df.filter((pl.col("chave_nfe") == chave) & (pl.col("n_item") == int(n or 0)))
        elif valor == "":
            df = df.filter(pl.col(campo).is_null() | (pl.col(campo) == ""))
        else:
            df = df.filter(pl.col(campo) == valor)
    return df


def filtrar_por_no(df: pl.DataFrame, no_id: str) -> pl.DataFrame:
    """Fatias que passam por um nó do Sankey (para a tabela abaixo do gráfico)."""
    prefixo, _, chave = no_id.partition(":")
    if prefixo == "c":
        return df.filter(pl.col("coluna1") == chave)
    if prefixo == "t":
        return df.filter(pl.col("coluna2") == no_id)
    if prefixo == "s":
        return df.filter(pl.col("situacao") == chave)
    return df


class ItemDinheiro(BaseModel):
    chave_nfe: str
    numero_nf: int | None
    n_item: int
    produto: str
    cfop: str | None
    operacao: str
    valor_declarado: Decimal
    valor_esperado: Decimal
    situacoes: list[str]
    regras: list[str]


class ItensDinheiro(BaseModel):
    total: int
    itens: list[ItemDinheiro]


def itens_do_no(df: pl.DataFrame, no_id: str, limite: int = 500) -> ItensDinheiro:
    sel = filtrar_por_no(df, no_id).filter(~pl.col("coluna1").str.starts_with("info:"))
    if sel.height == 0:
        return ItensDinheiro(total=0, itens=[])
    agrupado = (
        sel.group_by("chave_nfe", "n_item")
        .agg(
            pl.col("numero_nf").first(),
            pl.col("x_prod").first(),
            pl.col("c_prod").first(),
            pl.col("cfop").first(),
            pl.col("operacao").first(),
            pl.col("valor_declarado").sum(),
            pl.col("valor_esperado").sum(),
            pl.col("situacao").drop_nulls().unique().sort(),
            pl.col("regra_id").drop_nulls().unique().sort(),
        )
        .sort("chave_nfe", "n_item")
    )
    itens = [
        ItemDinheiro(
            chave_nfe=r["chave_nfe"],
            numero_nf=r["numero_nf"],
            n_item=r["n_item"],
            produto=(
                f"{r['x_prod']} ({r['c_prod']})" if r["c_prod"] else "Valores da nota (sem item)"
            ),
            cfop=r["cfop"],
            operacao=r["operacao"],
            valor_declarado=r["valor_declarado"],
            valor_esperado=r["valor_esperado"],
            situacoes=list(r["situacao"]),
            regras=list(r["regra_id"]),
        )
        for r in agrupado.head(limite).iter_rows(named=True)
    ]
    return ItensDinheiro(total=agrupado.height, itens=itens)


class RegraNaExecucao(BaseModel):
    """A regra como estava no cálculo (cópia gravada na execução) e se ela mudou depois."""

    node_id: str
    pack_id: str
    pack_nome: str
    versao: str
    aplica_em: str
    regra: LegalRule
    sha256_execucao: str
    mudou_depois: bool


def regra_da_execucao(db_path: Path, pack_id: str, rule_id: str) -> RegraNaExecucao:
    with DuckDBAuditStore(db_path) as store:
        snaps = store.load_rule_pack_snapshots()
    for node_id, pid, _versao, sha, pack_json in snaps:
        if pid != pack_id:
            continue
        pack = LegalRulePack.model_validate_json(pack_json)
        regra = next((r for r in pack.regras if r.rule_id == rule_id), None)
        if regra is None:
            continue
        try:
            atual = load_rule_pack(pack_id)
            sha_atual = canonical_sha256(
                atual.model_dump(mode="json", exclude={"origem", "editado_em"})
            )
            mudou = sha_atual != sha
        except (FileNotFoundError, ValueError):
            mudou = True
        return RegraNaExecucao(
            node_id=node_id,
            pack_id=pack.pack_id,
            pack_nome=pack.nome,
            versao=pack.versao,
            aplica_em=pack.aplica_em,
            regra=regra,
            sha256_execucao=sha,
            mudou_depois=mudou,
        )
    raise KeyError(f"A regra {rule_id} do pacote {pack_id} não foi usada nesta análise.")
