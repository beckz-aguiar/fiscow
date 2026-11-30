"""Ferramentas Selecionar colunas, Ordenar, Ranking, Limpeza e Agregação (Spec 0009).

Cada ferramenta tem ``validate_*`` (mensagens claras, usadas pelo painel e pela execução) e
``apply_*`` (expressões vetorizadas do Polars). Nenhuma regra fiscal mora aqui.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import polars as pl

from app.engine.tools import TIPOS, cast_checked

# =========================================================================== Selecionar colunas


def validate_select(config: dict[str, Any], schema: dict[str, pl.DataType]) -> list[str]:
    erros: list[str] = []
    colunas = config.get("colunas") or []
    if not colunas:
        return ["Escolha as colunas (a lista está vazia)."]
    saida: set[str] = set()
    mantidas = 0
    for c in colunas:
        nome = str(c.get("nome") or "")
        if nome not in schema:
            erros.append(f"A coluna '{nome}' não existe mais nos dados de entrada.")
            continue
        if not c.get("manter", True):
            continue
        mantidas += 1
        final = str(c.get("renomear") or "").strip() or nome
        if final in saida:
            erros.append(f"Duas colunas ficariam com o mesmo nome: '{final}'.")
        saida.add(final)
        tipo = c.get("tipo")
        if tipo and tipo not in TIPOS:
            erros.append(f"Coluna '{nome}': tipo '{tipo}' desconhecido.")
    if mantidas == 0 and not config.get("manter_novas", True):
        erros.append("Mantenha pelo menos uma coluna.")
    return erros


def apply_select(df: pl.DataFrame, config: dict[str, Any]) -> pl.DataFrame:
    """Mantém, ordena, renomeia e converte colunas. Colunas que surgirem depois (não listadas)
    entram no fim se ``manter_novas`` estiver ligado (padrão)."""
    colunas = config.get("colunas") or []
    listadas = {str(c["nome"]) for c in colunas}
    for c in colunas:
        if c.get("manter", True) and c.get("tipo"):
            df = cast_checked(df, str(c["nome"]), str(c["tipo"]))
    exprs: list[pl.Expr] = []
    for c in colunas:
        if not c.get("manter", True):
            continue
        nome = str(c["nome"])
        final = str(c.get("renomear") or "").strip() or nome
        exprs.append(pl.col(nome).alias(final))
    if config.get("manter_novas", True):
        exprs += [pl.col(n) for n in df.columns if n not in listadas]
    return df.select(exprs)


# =========================================================================== Ordenar


def validate_sort(config: dict[str, Any], schema: dict[str, pl.DataType]) -> list[str]:
    criterios = config.get("ordenacao") or []
    if not criterios:
        return ["Escolha pelo menos uma coluna para ordenar."]
    erros = []
    vistas: set[str] = set()
    for i, c in enumerate(criterios, start=1):
        nome = str(c.get("coluna") or "")
        if nome not in schema:
            erros.append(
                f"Critério {i}: a coluna '{nome or '(vazia)'}' não existe nos dados de entrada."
            )
        elif nome in vistas:
            erros.append(f"Critério {i}: a coluna '{nome}' já foi usada.")
        vistas.add(nome)
        if c.get("direcao", "asc") not in {"asc", "desc"}:
            erros.append(f"Critério {i}: direção deve ser crescente ou decrescente.")
    return erros


def apply_sort(df: pl.DataFrame, config: dict[str, Any]) -> pl.DataFrame:
    criterios = config["ordenacao"]
    return df.sort(
        [str(c["coluna"]) for c in criterios],
        descending=[c.get("direcao", "asc") == "desc" for c in criterios],
        nulls_last=True,
        maintain_order=True,  # empates mantêm a ordem de chegada: resultado reproduzível
    )


# =========================================================================== Ranking

EMPATES = {
    "competicao": "min",  # 1, 2, 2, 4
    "densa": "dense",  # 1, 2, 2, 3
    "sequencial": "ordinal",  # 1, 2, 3, 4 (ordem de chegada desempata)
}


def validate_rank(config: dict[str, Any], schema: dict[str, pl.DataType]) -> list[str]:
    erros = []
    coluna = str(config.get("coluna") or "")
    if coluna not in schema:
        detalhe = f" ('{coluna}' não existe)" if coluna else ""
        erros.append(f"Escolha a coluna de classificação{detalhe}.")
    elif not (schema[coluna].is_numeric() or schema[coluna] in (pl.Date, pl.Utf8)):
        erros.append(f"A coluna '{coluna}' não pode ser classificada.")
    nome = str(config.get("nome_coluna") or "").strip()
    if not nome:
        erros.append("Informe o nome da coluna de posição.")
    elif nome in schema:
        erros.append(f"Já existe uma coluna chamada '{nome}'; escolha outro nome.")
    for g in config.get("grupos") or []:
        if g not in schema:
            erros.append(f"A coluna de grupo '{g}' não existe nos dados de entrada.")
    if config.get("empate", "competicao") not in EMPATES:
        erros.append("Escolha como tratar empates.")
    if config.get("direcao", "desc") not in {"asc", "desc"}:
        erros.append("A direção deve ser crescente ou decrescente.")
    return erros


def apply_rank(df: pl.DataFrame, config: dict[str, Any]) -> pl.DataFrame:
    rank = pl.col(str(config["coluna"])).rank(
        method=EMPATES[config.get("empate", "competicao")],  # type: ignore[arg-type]
        descending=config.get("direcao", "desc") == "desc",
    )
    grupos = [str(g) for g in config.get("grupos") or []]
    if grupos:
        rank = rank.over(grupos)
    return df.with_columns(rank.cast(pl.Int64).alias(str(config["nome_coluna"]).strip()))


# =========================================================================== Limpeza

OPERACOES_LIMPEZA = {
    "aparar_espacos": "Remover espaços no início, no fim e repetidos",
    "caixa": "Padronizar maiúsculas/minúsculas",
    "substituir": "Substituir valores",
    "vazio_para_nulo": "Tratar texto vazio como valor ausente",
    "preencher_ausentes": "Preencher valores ausentes",
    "remover_linhas_vazias": "Remover linhas totalmente vazias",
    "remover_duplicadas": "Remover linhas duplicadas",
}
_PRECISA_COLUNAS = {
    "aparar_espacos",
    "caixa",
    "substituir",
    "vazio_para_nulo",
    "preencher_ausentes",
}


def _colunas_da_op(op: dict[str, Any], schema: dict[str, pl.DataType]) -> list[str]:
    cols = [str(c) for c in op.get("colunas") or []]
    return cols or list(schema)


def validate_cleaning(config: dict[str, Any], schema: dict[str, pl.DataType]) -> list[str]:
    ops = config.get("operacoes") or []
    if not ops:
        return ["Adicione pelo menos um tratamento (nada é feito automaticamente)."]
    erros = []
    for i, op in enumerate(ops, start=1):
        tipo = op.get("tipo")
        if tipo not in OPERACOES_LIMPEZA:
            erros.append(f"Tratamento {i}: tipo desconhecido.")
            continue
        rotulo = f"Tratamento {i} ({OPERACOES_LIMPEZA[tipo].lower()})"
        cols = [str(c) for c in op.get("colunas") or []]
        faltando = [c for c in cols if c not in schema]
        if faltando:
            erros.append(f"{rotulo}: coluna(s) inexistente(s): {', '.join(faltando)}.")
        if tipo in _PRECISA_COLUNAS and not cols:
            erros.append(f"{rotulo}: escolha em quais colunas aplicar.")
        if tipo in {"aparar_espacos", "caixa", "vazio_para_nulo"}:
            nao_texto = [c for c in cols if c in schema and schema[c] != pl.Utf8]
            if nao_texto:
                erros.append(
                    f"{rotulo}: só vale para colunas de texto ({', '.join(nao_texto)} não são)."
                )
        if tipo == "caixa" and op.get("modo") not in {"maiusculas", "minusculas", "titulo"}:
            erros.append(f"{rotulo}: escolha maiúsculas, minúsculas ou só a primeira letra.")
        if tipo == "substituir" and not str(op.get("de") or ""):
            erros.append(f"{rotulo}: informe o valor a substituir.")
        if tipo == "preencher_ausentes" and op.get("valor") in (None, ""):
            erros.append(f"{rotulo}: informe o valor que entra no lugar dos ausentes.")
    return erros


def apply_cleaning(df: pl.DataFrame, config: dict[str, Any]) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Aplica os tratamentos na ordem configurada. Linhas removidas vão para os excluídos, com motivo."""
    excluidas: list[pl.DataFrame] = []
    for op in config.get("operacoes") or []:
        tipo = op["tipo"]
        schema = dict(df.schema)
        cols = _colunas_da_op(op, schema)
        if tipo == "aparar_espacos":
            df = df.with_columns(
                pl.col(c).str.strip_chars().str.replace_all(r"\s{2,}", " ") for c in cols
            )
        elif tipo == "caixa":
            modo = op["modo"]
            fn: Callable[[pl.Expr], pl.Expr] = {
                "maiusculas": lambda e: e.str.to_uppercase(),
                "minusculas": lambda e: e.str.to_lowercase(),
                "titulo": lambda e: e.str.to_titlecase(),
            }[modo]
            df = df.with_columns(fn(pl.col(c)) for c in cols)
        elif tipo == "substituir":
            de, para = str(op["de"]), str(op.get("para") or "")
            exato = op.get("modo", "exato") == "exato"
            exprs = []
            for c in cols:
                texto = pl.col(c).cast(pl.Utf8)
                novo = (
                    pl.when(texto == de).then(pl.lit(para)).otherwise(texto)
                    if exato
                    else texto.str.replace_all(de, para, literal=True)
                )
                exprs.append(novo.alias(c))
            df = df.with_columns(exprs)
            # mantém o tipo original quando a coluna não era texto
            for c in cols:
                if schema[c] != pl.Utf8:
                    df = df.with_columns(pl.col(c).cast(schema[c], strict=False))
        elif tipo == "vazio_para_nulo":
            df = df.with_columns(
                pl.when(pl.col(c).str.strip_chars() == "").then(None).otherwise(pl.col(c)).alias(c)
                for c in cols
            )
        elif tipo == "preencher_ausentes":
            valor = op["valor"]
            exprs = []
            for c in cols:
                lit = (
                    pl.lit(valor).cast(schema[c], strict=False)
                    if schema[c] != pl.Utf8
                    else pl.lit(str(valor))
                )
                exprs.append(pl.col(c).fill_null(lit))
            df = df.with_columns(exprs)
        elif tipo == "remover_linhas_vazias":
            vazio = pl.all_horizontal(
                pl.col(c).is_null() | (pl.col(c).cast(pl.Utf8).str.strip_chars() == "")
                for c in df.columns
            )
            excluidas.append(
                df.filter(vazio).with_columns(
                    pl.lit("Linha totalmente vazia").alias("motivo_exclusao")
                )
            )
            df = df.filter(~vazio)
        elif tipo == "remover_duplicadas":
            chave = [str(c) for c in op.get("colunas") or []] or df.columns
            duplicada = df.select(pl.struct(chave).is_first_distinct().not_()).to_series()
            motivo = (
                "Linha duplicada (mesmos valores em todas as colunas); a primeira foi mantida"
                if not op.get("colunas")
                else f"Linha duplicada em {', '.join(chave)}; a primeira foi mantida"
            )
            excluidas.append(
                df.filter(duplicada).with_columns(pl.lit(motivo).alias("motivo_exclusao"))
            )
            df = df.filter(~duplicada)
    if excluidas:
        excl = pl.concat(excluidas, how="diagonal_relaxed")
    else:
        excl = df.head(0).with_columns(pl.lit("").alias("motivo_exclusao"))
    return df, excl


# =========================================================================== Agregação

OPERACOES_AGREGACAO = {
    "soma": "Soma",
    "contagem": "Contagem",
    "contagem_distinta": "Contagem de valores distintos",
    "media": "Média",
    "minimo": "Mínimo",
    "maximo": "Máximo",
}
_NUMERICAS = {"soma", "media"}


def validate_aggregations(config: dict[str, Any], schema: dict[str, pl.DataType]) -> list[str]:
    erros = []
    grupos = config.get("group_by") or []
    for g in grupos if isinstance(grupos, list) else [grupos]:
        if g not in schema:
            erros.append(f"A coluna de agrupamento '{g}' não existe nos dados de entrada.")
    aggs = config.get("agregacoes")
    if aggs is None:
        return erros  # modo clássico: soma automática das colunas de valor
    if not aggs:
        erros.append("Adicione pelo menos um cálculo.")
    nomes: set[str] = set(grupos if isinstance(grupos, list) else [grupos])
    for i, a in enumerate(aggs, start=1):
        col = str(a.get("coluna") or "")
        op = a.get("operacao")
        nome = str(a.get("nome") or "").strip()
        if op not in OPERACOES_AGREGACAO:
            erros.append(f"Cálculo {i}: escolha a operação.")
            continue
        if op != "contagem" and col not in schema:
            detalhe = f" ('{col}' não existe)" if col else ""
            erros.append(f"Cálculo {i}: escolha a coluna{detalhe}.")
        elif op in _NUMERICAS and not schema[col].is_numeric():
            erros.append(
                f"Cálculo {i}: {OPERACOES_AGREGACAO[op].lower()} só vale para colunas numéricas ('{col}' não é)."
            )
        if not nome:
            erros.append(f"Cálculo {i}: informe o nome da coluna de resultado.")
        elif nome in nomes:
            erros.append(f"Cálculo {i}: o nome '{nome}' já está em uso.")
        nomes.add(nome)
    return erros


def aggregation_exprs(config: dict[str, Any]) -> list[pl.Expr]:
    exprs = []
    for a in config["agregacoes"]:
        col, op, nome = str(a.get("coluna") or ""), a["operacao"], str(a["nome"]).strip()
        if op == "contagem":
            expr = pl.len() if not col else pl.col(col).count()
        elif op == "contagem_distinta":
            expr = pl.col(col).n_unique()
        elif op == "soma":
            expr = pl.col(col).sum()
        elif op == "media":
            expr = pl.col(col).cast(pl.Float64).mean()
        elif op == "minimo":
            expr = pl.col(col).min()
        else:
            expr = pl.col(col).max()
        exprs.append(expr.alias(nome))
    return exprs
