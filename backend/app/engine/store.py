"""Persistência analítica local em DuckDB para saídas intermediárias e Trilha de Exclusões."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Literal

import duckdb
import polars as pl

from app.domain.models import (
    AuditInspectionPage,
    GraphDefinition,
    NodeExecutionSummary,
)
from app.engine.privacy import to_display_row

SAFE_IDENT_RE = re.compile(r"[^a-zA-Z0-9_]")


def _sanitize_table_name(node_id: str, kind: Literal["approved", "excluded"]) -> str:
    safe_id = SAFE_IDENT_RE.sub("_", node_id)
    return f"node_{safe_id}__{kind}"


class DuckDBAuditStore:
    """Gerencia o banco DuckDB de uma execução (sessão) do Fiscow."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = str(db_path)
        self.conn = duckdb.connect(self.db_path)
        self._init_metadata_tables()

    def _init_metadata_tables(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_run_meta (
                run_id VARCHAR PRIMARY KEY,
                executed_at VARCHAR NOT NULL,
                graph_json VARCHAR NOT NULL,
                execution_order_json VARCHAR NOT NULL
            )
            """
        )
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_rule_pack (
                node_id VARCHAR PRIMARY KEY,
                pack_id VARCHAR NOT NULL,
                versao VARCHAR NOT NULL,
                sha256 VARCHAR NOT NULL,
                pack_json VARCHAR NOT NULL
            )
            """
        )
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_run_manifest (
                run_id VARCHAR PRIMARY KEY,
                manifest_json VARCHAR NOT NULL
            )
            """
        )
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_node_summary (
                node_id VARCHAR PRIMARY KEY,
                node_type VARCHAR NOT NULL,
                label VARCHAR NOT NULL,
                input_count BIGINT NOT NULL,
                approved_count BIGINT NOT NULL,
                excluded_count BIGINT NOT NULL,
                duration_ms DOUBLE NOT NULL,
                summary_json VARCHAR NOT NULL
            )
            """
        )

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> DuckDBAuditStore:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def save_run_metadata(
        self,
        run_id: str,
        executed_at: str,
        graph: GraphDefinition,
        execution_order: list[str],
    ) -> None:
        self.conn.execute(
            """
            INSERT OR REPLACE INTO audit_run_meta
                (run_id, executed_at, graph_json, execution_order_json)
            VALUES (?, ?, ?, ?)
            """,
            [
                run_id,
                executed_at,
                graph.model_dump_json(),
                json.dumps(execution_order),
            ],
        )

    def save_manifest(self, run_id: str, manifest_json: str) -> None:
        """Manifesto de execução (Spec 0016): mora no mesmo banco da execução."""
        self.conn.execute(
            "INSERT OR REPLACE INTO audit_run_manifest (run_id, manifest_json) VALUES (?, ?)",
            [run_id, manifest_json],
        )

    def save_rule_pack_snapshot(
        self, node_id: str, pack_id: str, versao: str, sha256: str, pack_json: str
    ) -> None:
        """Cópia do pacote aplicado por uma etapa: a regra na versão do cálculo (Spec 0017)."""
        self.conn.execute(
            "INSERT OR REPLACE INTO audit_rule_pack VALUES (?, ?, ?, ?, ?)",
            [node_id, pack_id, versao, sha256, pack_json],
        )

    def load_rule_pack_snapshots(self) -> list[tuple[str, str, str, str, str]]:
        """(node_id, pack_id, versao, sha256, pack_json) de cada pacote aplicado na execução."""
        rows = self.conn.execute(
            "SELECT node_id, pack_id, versao, sha256, pack_json "
            "FROM audit_rule_pack ORDER BY node_id"
        ).fetchall()
        return [(str(a), str(b), str(c), str(d), str(e)) for a, b, c, d, e in rows]

    def load_manifest_json(self) -> str | None:
        row = self.conn.execute("SELECT manifest_json FROM audit_run_manifest LIMIT 1").fetchone()
        return str(row[0]) if row else None

    def save_node_summary(self, summary: NodeExecutionSummary) -> None:
        self.conn.execute(
            """
            INSERT OR REPLACE INTO audit_node_summary
                (node_id, node_type, label, input_count, approved_count,
                 excluded_count, duration_ms, summary_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                summary.node_id,
                summary.node_type,
                summary.label,
                summary.input_count,
                summary.approved_count,
                summary.excluded_count,
                summary.duration_ms,
                summary.model_dump_json(),
            ],
        )

    def save_node_tables(
        self,
        node_id: str,
        approved_df: pl.DataFrame,
        excluded_df: pl.DataFrame,
    ) -> None:
        """Persiste as tabelas de aprovados e excluídos via Apache Arrow (zero-copy)."""
        for kind, df in (("approved", approved_df), ("excluded", excluded_df)):
            table_name = _sanitize_table_name(node_id, kind)  # type: ignore[arg-type]
            arrow_table = df.to_arrow()
            tmp_view = f"_tmp_{table_name}"
            self.conn.register(tmp_view, arrow_table)
            try:
                self.conn.execute(
                    f'CREATE OR REPLACE TABLE "{table_name}" AS SELECT * FROM "{tmp_view}"'
                )
            finally:
                self.conn.unregister(tmp_view)

    def read_node_table(
        self,
        node_id: str,
        kind: Literal["approved", "excluded"] = "approved",
    ) -> pl.DataFrame:
        table_name = _sanitize_table_name(node_id, kind)
        df: pl.DataFrame = self.conn.sql(f'SELECT * FROM "{table_name}"').pl()
        return df

    def query_sql_to_polars(self, sql: str) -> pl.DataFrame:
        df: pl.DataFrame = self.conn.sql(sql).pl()
        return df

    def inspect_node(
        self,
        run_id: str,
        node_id: str,
        kind: Literal["approved", "excluded"] = "approved",
        limit: int = 100,
        offset: int = 0,
        reveal_personal: bool = False,
    ) -> AuditInspectionPage:
        """Consulta paginada direta no DuckDB para o painel Inspector do frontend."""
        table_name = _sanitize_table_name(node_id, kind)
        exists = self.conn.execute(
            "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = ?",
            [table_name],
        ).fetchone()
        if not exists or int(exists[0]) == 0:
            raise KeyError(f"Tabela de auditoria não encontrada para o nó '{node_id}' ({kind}).")

        total_row = self.conn.execute(f'SELECT COUNT(*) FROM "{table_name}"').fetchone()
        total = int(total_row[0]) if total_row else 0

        cursor = self.conn.execute(
            f'SELECT * FROM "{table_name}" LIMIT ? OFFSET ?',
            [limit, offset],
        )
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        raw_rows = cursor.fetchall()
        rows: list[dict[str, Any]] = [
            to_display_row(columns, row, reveal_personal=reveal_personal) for row in raw_rows
        ]

        return AuditInspectionPage(
            run_id=run_id,
            node_id=node_id,
            kind=kind,
            total=total,
            limit=limit,
            offset=offset,
            columns=columns,
            rows=rows,
        )

    def load_run_state(
        self,
    ) -> tuple[str, str, GraphDefinition, list[str], dict[str, NodeExecutionSummary]]:
        """Recarrega metadados completos de uma sessão persistida em disco."""
        meta_row = self.conn.execute(
            "SELECT run_id, executed_at, graph_json, execution_order_json "
            "FROM audit_run_meta LIMIT 1"
        ).fetchone()
        if meta_row is None:
            raise KeyError("Metadados de execução não encontrados no banco DuckDB.")

        run_id = str(meta_row[0])
        executed_at = str(meta_row[1])
        graph = GraphDefinition.model_validate_json(str(meta_row[2]))
        execution_order: list[str] = json.loads(str(meta_row[3]))

        summary_rows = self.conn.execute("SELECT summary_json FROM audit_node_summary").fetchall()
        summaries: dict[str, NodeExecutionSummary] = {}
        for row in summary_rows:
            summary = NodeExecutionSummary.model_validate_json(str(row[0]))
            summaries[summary.node_id] = summary

        return (run_id, executed_at, graph, execution_order, summaries)
