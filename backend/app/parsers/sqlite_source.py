"""Entrada de dados por banco de dados: SQLite (Spec 0008, H8).

Usa o ``sqlite3`` da biblioteca padrão do Python (nenhuma dependência nova). Outros bancos
(SQL Server, PostgreSQL...) dependem de decisão técnica sobre driver e autenticação.

Garantias:
* o arquivo é aberto **somente leitura** (``mode=ro``), sem alterar o banco do usuário;
* a assinatura ``SQLite format 3`` é conferida antes de abrir;
* só tabelas e views que existem no ``sqlite_master`` podem ser lidas, com o nome entre aspas;
  não há SQL livre do usuário;
* a leitura é determinística: tabelas na ordem do ``rowid``; views ordenadas por todas as colunas.
"""

from __future__ import annotations

import hashlib
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

import polars as pl
from pydantic import BaseModel

SQLITE_MAGIC = b"SQLite format 3\x00"
MAX_ROWS = 5_000_000


class SqliteColumn(BaseModel):
    nome: str
    tipo: str


class SqliteTable(BaseModel):
    nome: str
    tipo: str  # "table" ou "view"
    linhas: int
    colunas: list[SqliteColumn]


class SqliteInspectResponse(BaseModel):
    arquivo: str
    tabelas: list[SqliteTable]


def _check_file(path: Path) -> Path:
    resolved = path.expanduser().resolve()
    if not resolved.is_file():
        raise FileNotFoundError("Arquivo de banco de dados não encontrado.")
    with resolved.open("rb") as fh:
        if fh.read(16) != SQLITE_MAGIC:
            raise ValueError("O arquivo escolhido não é um banco SQLite.")
    return resolved


def _connect(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)


def _quote(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def inspect_sqlite(path: Path) -> SqliteInspectResponse:
    """Tabelas e views do banco, com colunas e quantidade de linhas."""
    db = _check_file(path)
    tabelas: list[SqliteTable] = []
    with closing(_connect(db)) as conn:
        objetos = conn.execute(
            "SELECT name, type FROM sqlite_master WHERE type IN ('table', 'view') "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        for nome, tipo in objetos:
            colunas = [
                SqliteColumn(nome=str(c[1]), tipo=str(c[2] or "—"))
                for c in conn.execute(f"PRAGMA table_info({_quote(nome)})").fetchall()
            ]
            linhas = int(conn.execute(f"SELECT COUNT(*) FROM {_quote(nome)}").fetchone()[0])
            tabelas.append(
                SqliteTable(nome=str(nome), tipo=str(tipo), linhas=linhas, colunas=colunas)
            )
    return SqliteInspectResponse(arquivo=db.name, tabelas=tabelas)


def read_sqlite_table(path: Path, table: str) -> tuple[pl.DataFrame, dict[str, Any]]:
    """Lê uma tabela/view inteira para o fluxo. Devolve o DataFrame e as métricas da origem."""
    db = _check_file(path)
    with closing(_connect(db)) as conn:
        found = conn.execute(
            "SELECT type FROM sqlite_master WHERE type IN ('table', 'view') AND name = ?", (table,)
        ).fetchone()
        if found is None:
            raise ValueError(f"A tabela '{table}' não existe neste banco.")
        tipo = str(found[0])
        total = int(conn.execute(f"SELECT COUNT(*) FROM {_quote(table)}").fetchone()[0])
        if total > MAX_ROWS:
            raise ValueError(
                f"A tabela tem {total:,} linhas; o limite desta versão é {MAX_ROWS:,}.".replace(
                    ",", "."
                )
            )
        cur = conn.execute(f"PRAGMA table_info({_quote(table)})")
        colunas = [str(c[1]) for c in cur.fetchall()]
        has_rowid = tipo == "table"
        if has_rowid:
            try:
                conn.execute(f"SELECT rowid FROM {_quote(table)} LIMIT 1").fetchone()
            except sqlite3.OperationalError:  # tabela WITHOUT ROWID
                has_rowid = False
        order = " ORDER BY rowid" if has_rowid else ""
        rows = conn.execute(f"SELECT * FROM {_quote(table)}{order}").fetchall()
    try:
        df = pl.DataFrame(rows, schema=colunas, orient="row", infer_schema_length=None)
    except (pl.exceptions.PolarsError, TypeError, ValueError):
        # SQLite aceita tipos misturados numa coluna: nesse caso tudo vira texto
        df = pl.DataFrame(
            [[None if v is None else str(v) for v in row] for row in rows],
            schema={c: pl.String for c in colunas},
            orient="row",
        )
    if not has_rowid and df.width:
        df = df.sort(df.columns, nulls_last=True)
    metrics = {
        "banco": db.name,
        "tabela": table,
        "linhas": df.height,
        "colunas": df.width,
        "sha256": hashlib.sha256(db.read_bytes()).hexdigest(),
    }
    return df, metrics
