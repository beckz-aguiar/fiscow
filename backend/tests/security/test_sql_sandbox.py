"""Regressão de segurança: SQL de usuário confinado (Spec 0001, H1, CS-001)."""

from __future__ import annotations

from pathlib import Path

import duckdb
import polars as pl
import pytest

from app.engine.datalake import execute_lake_sql, validate_readonly_sql
from app.engine.sql_sandbox import (
    SandboxTimeoutError,
    SandboxViolationError,
    open_sandboxed_connection,
    query_rows,
    query_to_polars,
)

INPUT = {"input": pl.DataFrame({"cfop": ["5102", "6102"], "v_icms": [18.0, 12.0]}).to_arrow()}


def _target_file(tmp_path: Path) -> Path:
    secret = tmp_path / "segredo.txt"
    secret.write_text("conteudo-confidencial", encoding="utf-8")
    return secret


# Vetores que passam pelo validador textual e precisam ser barrados pelo runtime.
RUNTIME_VECTORS = [
    "SELECT content FROM read_text('{path}')",
    "SELECT * FROM read_csv('{path}')",
    "SELECT * FROM read_csv_auto('{path}')",
    "SELECT * FROM read_json('{path}')",
    "SELECT * FROM read_parquet('{path}')",
    "SELECT * FROM read_blob('{path}')",
    "SELECT * FROM glob('{dir}/*')",
    "SELECT * FROM '{path}'",
    "WITH x AS (SELECT content FROM read_text('{path}')) SELECT * FROM x",
    "SELECT * FROM input WHERE cfop IN (SELECT content FROM read_text('{path}'))",
    "SELECT * FROM read_text('{dir}/../{name}')",
    "SELECT * FROM read_csv('https://example.com/x.csv')",
]

# Vetores que o validador textual já recusa (mensagem amigável antes do runtime).
VALIDATOR_VECTORS = [
    "COPY input TO 'x.csv'",
    "ATTACH 'x.db' AS other",
    "INSTALL httpfs",
    "LOAD httpfs",
    "SET enable_external_access = true",
    "PRAGMA database_list",
    "CREATE TABLE t AS SELECT 1",
    "SELECT 1; DROP TABLE input",
    "SELECT 1 /* */ ; SET threads = 1",
]


@pytest.mark.parametrize("template", RUNTIME_VECTORS)
def test_runtime_blocks_file_and_network_access(tmp_path: Path, template: str) -> None:
    secret = _target_file(tmp_path)
    sql = template.format(
        path=secret.as_posix(), dir=tmp_path.as_posix(), name=secret.name
    )
    with pytest.raises(ValueError) as exc_info:
        query_to_polars(validate_readonly_sql(sql), INPUT)
    assert "conteudo-confidencial" not in str(exc_info.value)


@pytest.mark.parametrize("sql", VALIDATOR_VECTORS)
def test_validator_rejects_write_and_config_statements(sql: str) -> None:
    with pytest.raises(ValueError):
        validate_readonly_sql(sql)


@pytest.mark.parametrize(
    "statement",
    [
        "SET enable_external_access = true",
        "SET lock_configuration = false",
        "SET autoload_known_extensions = true",
        "RESET enable_external_access",
    ],
)
def test_locked_configuration_cannot_be_changed(statement: str) -> None:
    # Mesmo que algo passe pelo validador textual, a conexão travada recusa a mudança.
    conn = open_sandboxed_connection(INPUT)
    try:
        with pytest.raises(duckdb.Error):
            conn.execute(statement)
        assert conn.execute("SELECT current_setting('enable_external_access')").fetchall() == [
            (False,)
        ]
    finally:
        conn.close()


def test_file_access_message_is_friendly(tmp_path: Path) -> None:
    secret = _target_file(tmp_path)
    with pytest.raises(SandboxViolationError, match="fora da análise"):
        query_to_polars(f"SELECT content FROM read_text('{secret.as_posix()}')", INPUT)


def test_legitimate_query_still_works() -> None:
    df = query_to_polars(
        "SELECT cfop, SUM(v_icms) AS total FROM input GROUP BY 1 ORDER BY 1", INPUT
    )
    assert df.to_dicts() == [{"cfop": "5102", "total": 18.0}, {"cfop": "6102", "total": 12.0}]


def test_long_query_is_interrupted() -> None:
    with pytest.raises(SandboxTimeoutError):
        query_rows(
            "SELECT COUNT(*) FROM range(100000000000) a",
            INPUT,
            limit=1,
            timeout_seconds=0.3,
        )


def test_lake_query_cannot_escape_lake(tmp_path: Path) -> None:
    lake = tmp_path / "lake"
    (lake / "tables").mkdir(parents=True)
    pl.DataFrame({"a": [1, 2]}).write_parquet(lake / "tables" / "vendas.parquet")
    secret = _target_file(tmp_path)

    ok = execute_lake_sql("SELECT SUM(a) AS s FROM vendas", lake_dir=str(lake))
    assert ok.rows == [{"s": 3}]

    with pytest.raises(ValueError):
        execute_lake_sql(f"SELECT * FROM read_text('{secret.as_posix()}')", lake_dir=str(lake))
    with pytest.raises(ValueError):
        execute_lake_sql(
            f"SELECT * FROM read_parquet('{(lake / 'tables').as_posix()}/*.parquet')",
            lake_dir=str(lake),
        )
