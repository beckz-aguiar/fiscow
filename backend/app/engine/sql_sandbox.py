"""Execução confinada de SQL escrito pelo usuário (Spec 0001, H1 · Constituição Art. III §2).

A conexão DuckDB usada para SQL de usuário:

* é sempre em memória e descartável;
* recebe os dados apenas como tabelas Arrow/datasets registrados pelo backend, de modo que
  o DuckDB nunca precisa tocar o sistema de arquivos;
* desliga acesso externo (arquivos, rede), autoload/autoinstall de extensões e então
  **trava a configuração** antes de executar qualquer SQL do usuário;
* tem limite de memória, threads e tempo de execução.

`validate_readonly_sql` (regex) continua existindo como camada de UX (mensagens claras),
mas a barreira de segurança é imposta pelo próprio runtime do DuckDB.
"""

from __future__ import annotations

import threading
from collections.abc import Mapping
from typing import Any, TypeAlias

import duckdb
import polars as pl

#: Tabela Arrow em memória ou dataset Arrow (leitura lazy feita pelo PyArrow, não pelo DuckDB).
SandboxTable: TypeAlias = Any  # pa.Table | pa_ds.Dataset (pyarrow não publica tipos)

DEFAULT_TIMEOUT_SECONDS = 30.0
DEFAULT_MEMORY_LIMIT = "2GB"
DEFAULT_THREADS = 4

FILE_ACCESS_MESSAGE = (
    "Esta consulta tenta acessar arquivos, rede ou configurações fora da análise. "
    "Por segurança, o Fiscow só permite consultar as tabelas da análise e do Data Lake."
)
TIMEOUT_MESSAGE = (
    "A consulta excedeu o tempo limite de {seconds:.0f} s e foi interrompida. "
    "Tente filtrar ou agregar os dados antes."
)


class SandboxViolationError(ValueError):
    """Consulta bloqueada pelo sandbox (acesso a arquivo, rede ou configuração)."""


class SandboxTimeoutError(ValueError):
    """Consulta interrompida por exceder o tempo limite."""


def open_sandboxed_connection(
    tables: Mapping[str, SandboxTable],
    memory_limit: str = DEFAULT_MEMORY_LIMIT,
    threads: int = DEFAULT_THREADS,
) -> duckdb.DuckDBPyConnection:
    """Cria conexão em memória com as tabelas registradas e a configuração travada."""
    conn = duckdb.connect(":memory:")
    try:
        for name, table in tables.items():
            conn.register(name, table)
        conn.execute(f"SET memory_limit = '{memory_limit}'")
        conn.execute(f"SET threads = {int(threads)}")
        conn.execute("SET autoinstall_known_extensions = false")
        conn.execute("SET autoload_known_extensions = false")
        conn.execute("SET enable_external_access = false")
        conn.execute("SET lock_configuration = true")
    except Exception:
        conn.close()
        raise
    return conn


def _run_with_timeout(
    conn: duckdb.DuckDBPyConnection,
    sql: str,
    params: list[Any] | None,
    timeout_seconds: float,
) -> duckdb.DuckDBPyConnection:
    timer = threading.Timer(timeout_seconds, conn.interrupt)
    timer.daemon = True
    timer.start()
    try:
        return conn.execute(sql, params or [])
    except duckdb.InterruptException as exc:
        raise SandboxTimeoutError(TIMEOUT_MESSAGE.format(seconds=timeout_seconds)) from exc
    except (duckdb.PermissionException, duckdb.InvalidInputException) as exc:
        message = str(exc)
        if "Permission" in message or "configuration" in message.lower():
            raise SandboxViolationError(FILE_ACCESS_MESSAGE) from exc
        raise ValueError(message) from exc
    except duckdb.Error as exc:
        if "extension" in str(exc).lower():
            raise SandboxViolationError(FILE_ACCESS_MESSAGE) from exc
        raise ValueError(f"Erro na consulta SQL: {exc}") from exc
    finally:
        timer.cancel()


def query_to_polars(
    sql: str,
    tables: Mapping[str, SandboxTable],
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> pl.DataFrame:
    """Executa SQL de usuário no sandbox e devolve o resultado completo como DataFrame."""
    conn = open_sandboxed_connection(tables)
    try:
        cursor = _run_with_timeout(conn, sql, None, timeout_seconds)
        result = pl.from_arrow(cursor.to_arrow_table())
        if not isinstance(result, pl.DataFrame):
            raise ValueError("A consulta SQL deve retornar uma tabela.")
        return result
    finally:
        conn.close()


def query_rows(
    sql: str,
    tables: Mapping[str, SandboxTable],
    limit: int,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> tuple[list[str], list[tuple[Any, ...]]]:
    """Executa SQL de usuário no sandbox limitando a quantidade de linhas retornadas."""
    conn = open_sandboxed_connection(tables)
    try:
        wrapped = f"SELECT * FROM ({sql}) AS _fiscow_q LIMIT ?"
        cursor = _run_with_timeout(conn, wrapped, [int(limit)], timeout_seconds)
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        return columns, cursor.fetchall()
    finally:
        conn.close()
