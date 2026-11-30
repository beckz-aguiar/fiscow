"""Explorador SPED: persiste a árvore em DuckDB e responde à interface (Spec 0002).

Cada arquivo aberto vira um banco `runs/sped/<sped_id>.duckdb`, identificado pelo hash do
conteúdo. Reabrir o mesmo arquivo reaproveita o banco (determinístico e instantâneo).
Todas as consultas são paginadas: a interface nunca recebe o arquivo inteiro.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterator
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb
import polars as pl

from app.config import ensure_runs_dir
from app.domain.privacy import mask_cpf
from app.domain.sped import (
    SpedAlert,
    SpedBlockSummary,
    SpedFieldValue,
    SpedFileSummary,
    SpedLayout,
    SpedRecordDetail,
    SpedRegisterCount,
    SpedSearchHit,
    SpedSearchResult,
    SpedTreeNode,
    SpedTreePage,
)
from app.parsers.sped_efd import LineRow, SpedParseStats, detect_sped_kind, parse_sped_file
from app.parsers.sped_layout import (
    format_date,
    format_field,
    load_layout,
    parse_decimal,
    render_label,
)
from app.rules.guias import effective_rules, guia_fingerprint, rules_fingerprint

SCHEMA_VERSION = "5"
SAFE_SPED_ID_RE = re.compile(r"^sped_[a-f0-9]{16}$")

# Plural amigável dos registros mais comuns para o "Mapa do arquivo"
PLURALS: dict[str, tuple[str, str]] = {
    "0150": ("participante (cliente/fornecedor)", "participantes (clientes e fornecedores)"),
    "0190": ("unidade de medida", "unidades de medida"),
    "0200": ("produto cadastrado", "produtos cadastrados"),
    "C100": ("nota fiscal", "notas fiscais"),
    "C170": ("item de nota", "itens de nota"),
    "C190": ("resumo por CST/CFOP", "resumos por CST/CFOP"),
    "C500": ("conta de energia/água/gás", "contas de energia/água/gás"),
    "D100": ("conhecimento de transporte", "conhecimentos de transporte"),
    "D190": ("resumo de CT-e", "resumos de CT-e"),
    "E110": ("apuração de ICMS", "apurações de ICMS"),
    "E116": ("guia de ICMS a recolher", "guias de ICMS a recolher"),
    "H010": ("item no inventário", "itens no inventário"),
    "9900": ("contagem de registro", "contagens de registros"),
    "1010": ("questionário de obrigatoriedade", "questionários de obrigatoriedade"),
}


def sped_db_dir() -> Path:
    target = ensure_runs_dir() / "sped"
    target.mkdir(parents=True, exist_ok=True)
    return target


def _db_path(sped_id: str, base_dir: Path | None = None) -> Path:
    if not SAFE_SPED_ID_RE.match(sped_id):
        raise ValueError("Identificador de arquivo SPED inválido.")
    return (base_dir or sped_db_dir()) / f"{sped_id}.duckdb"


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _fmt_int(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def _count_phrase(reg: str, nome: str, qtd: int) -> str:
    singular, plural = PLURALS.get(reg, (nome.lower(), f"registros de {nome.lower()}"))
    return f"{_fmt_int(qtd)} {singular if qtd == 1 else plural}"


def _join_phrases(parts: list[str]) -> str:
    if not parts:
        return ""
    if len(parts) == 1:
        return parts[0]
    return ", ".join(parts[:-1]) + " e " + parts[-1]


def _level_of(layout: SpedLayout, reg: str) -> int:
    register = layout.register(reg)
    return register.nivel if register else 9


def _name_of(layout: SpedLayout, reg: str) -> str:
    register = layout.register(reg)
    return register.nome if register else reg


def _block_summaries(stats: SpedParseStats, layout: SpedLayout) -> list[SpedBlockSummary]:
    alerts_by_block: dict[str, int] = {}
    for alert in stats.alerts:
        bloco = alert.reg[:1] if alert.reg else ""
        alerts_by_block[bloco] = alerts_by_block.get(bloco, 0) + 1

    order = list(layout.blocos.keys())
    blocks = sorted(stats.block_lines.keys(), key=lambda b: order.index(b) if b in order else 99)
    summaries: list[SpedBlockSummary] = []
    for bloco in blocks:
        info = layout.blocos.get(bloco)
        regs = [
            (reg, qtd)
            for reg, qtd in stats.reg_counts.items()
            if reg.startswith(bloco)
            and not reg.endswith("001")
            and not reg.endswith("990")
            and reg not in {"0000", "9999"}
        ]
        regs.sort(key=lambda item: (_level_of(layout, item[0]), item[0]))
        counts = [
            SpedRegisterCount(reg=reg, nome=_name_of(layout, reg), quantidade=qtd)
            for reg, qtd in regs
        ]
        principais = [c for c in counts if c.reg in PLURALS][:3] or counts[:3]
        parts = [_count_phrase(c.reg, c.nome, c.quantidade) for c in principais]
        frase = _join_phrases(parts) if parts else "Bloco sem dados neste arquivo."
        for doc in ("C100", "D100"):
            if any(c.reg == doc for c in principais):
                entradas = stats.oper_counts.get((doc, "0"), 0)
                saidas = stats.oper_counts.get((doc, "1"), 0)
                frase += f" ({_fmt_int(entradas)} de entrada e {_fmt_int(saidas)} de saída)"
                break
        summaries.append(
            SpedBlockSummary(
                bloco=bloco,
                nome=info.nome if info else f"Bloco {bloco}",
                descricao=info.descricao if info else "",
                linha_abertura=stats.block_open_line.get(bloco),
                total_linhas=stats.block_lines[bloco],
                registros=counts,
                frase=frase if frase.endswith(".") else frase + ".",
                alertas=alerts_by_block.get(bloco, 0),
            )
        )
    return summaries


class SpedExplorer:
    """Acesso a um arquivo SPED já processado."""

    def __init__(self, sped_id: str, base_dir: Path | None = None) -> None:
        self.sped_id = sped_id
        self.db_path = _db_path(sped_id, base_dir)
        if not self.db_path.is_file():
            raise FileNotFoundError("Arquivo SPED não encontrado. Abra o arquivo novamente.")
        self.layout = load_layout(self.summary().sped)

    @contextmanager
    def _conn(self) -> Iterator[duckdb.DuckDBPyConnection]:
        conn = duckdb.connect(str(self.db_path), read_only=True)
        try:
            yield conn
        finally:
            conn.close()

    def summary(self) -> SpedFileSummary:
        with self._conn() as conn:
            row = conn.execute("SELECT summary_json FROM meta").fetchone()
        if row is None:
            raise FileNotFoundError("Resumo do arquivo SPED não encontrado.")
        return SpedFileSummary.model_validate_json(str(row[0]))

    def _node(self, row: tuple[Any, ...]) -> SpedTreeNode:
        reg = str(row[1])
        register = self.layout.register(reg)
        raw = str(row[4])
        return SpedTreeNode(
            linha=int(row[0]),
            reg=reg,
            nivel=int(row[2]),
            linha_pai=int(row[3]) if row[3] is not None else None,
            nome=register.nome if register else "Registro não descrito no leiaute",
            # Rótulo gerado sob demanda: só para as linhas que a interface vai mostrar
            rotulo=self._label(reg, register, raw),
            filhos=int(row[5]),
            alertas=int(row[6]),
            alertas_abaixo=int(row[7]),
        )

    def _label(self, reg: str, register: Any, raw: str) -> str:
        """Rótulo legível; aberturas/encerramentos de bloco dizem do que o bloco trata."""
        bloco = self.layout.blocos.get(reg[:1])
        if bloco is not None and len(reg) == 4 and reg[1:] == "001":
            return f"Bloco {reg[:1]}: {bloco.nome}"
        if bloco is not None and len(reg) == 4 and reg[1:] == "990":
            return f"Fim do bloco {reg[:1]}"
        return render_label(register, raw[1:-1].split("|")[1:], self.layout)

    _NODE_COLS = "linha, reg, nivel, linha_pai, raw, filhos, alertas, alertas_abaixo"

    def children(self, parent: int | None, offset: int = 0, limit: int = 200) -> SpedTreePage:
        where = "linha_pai IS NULL" if parent is None else "linha_pai = ?"
        params: list[Any] = [] if parent is None else [parent]
        with self._conn() as conn:
            total_row = conn.execute(f"SELECT COUNT(*) FROM nodes WHERE {where}", params).fetchone()
            rows = conn.execute(
                f"SELECT {self._NODE_COLS} FROM nodes WHERE {where} "
                "ORDER BY linha LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()
        return SpedTreePage(
            sped_id=self.sped_id,
            pai=parent,
            total=int(total_row[0]) if total_row else 0,
            offset=offset,
            limit=limit,
            nos=[self._node(r) for r in rows],
        )

    def _path(self, conn: duckdb.DuckDBPyConnection, linha: int) -> list[SpedTreeNode]:
        rows = conn.execute(
            """
            WITH RECURSIVE anc(l, depth) AS (
                SELECT ?::BIGINT, 0
                UNION ALL
                SELECT n.linha_pai, anc.depth + 1 FROM nodes n JOIN anc ON n.linha = anc.l
                WHERE n.linha_pai IS NOT NULL
            )
            SELECT nodes.linha, reg, nivel, linha_pai, raw, filhos, alertas, alertas_abaixo
            FROM nodes JOIN anc ON nodes.linha = anc.l
            ORDER BY anc.depth DESC
            """,
            [linha],
        ).fetchall()
        return [self._node(r) for r in rows]

    def record(self, linha: int, reveal_personal: bool = False) -> SpedRecordDetail:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT linha, reg, nivel, bloco, raw, mapeado FROM nodes WHERE linha = ?",
                [linha],
            ).fetchone()
            if row is None:
                raise KeyError(f"Linha {linha} não encontrada no arquivo.")
            path = self._path(conn, linha)
            alert_rows = conn.execute(
                "SELECT alert_json FROM alerts WHERE linha = ? ORDER BY codigo", [linha]
            ).fetchall()

        reg = str(row[1])
        register = self.layout.register(reg)
        raw = str(row[4])
        raw_fields = raw[1:-1].split("|")[1:]
        campos: list[SpedFieldValue] = []
        masked_fields = list(raw_fields)
        layout_fields = register.campos if register else []
        for idx, value in enumerate(raw_fields):
            field = layout_fields[idx] if idx < len(layout_fields) else None
            if field is None:
                campos.append(
                    SpedFieldValue(
                        posicao=idx + 2,
                        nome=f"CAMPO_{idx + 2:02d}",
                        titulo=f"Campo {idx + 2}",
                        valor_bruto=value,
                        valor_formatado=value,
                    )
                )
                continue
            shown_raw = value
            if field.pessoal and not reveal_personal and value.strip():
                shown_raw = str(mask_cpf(value))
                masked_fields[idx] = shown_raw
            significado = ""
            if field.valores:
                significado = self.layout.valores.get(field.valores, {}).get(value.strip(), "")
            campos.append(
                SpedFieldValue(
                    posicao=idx + 2,
                    nome=field.nome,
                    titulo=field.titulo or field.nome,
                    explicacao=field.explicacao,
                    valor_bruto=shown_raw,
                    valor_formatado=format_field(field, value, self.layout, reveal_personal),
                    significado=significado,
                    pessoal=field.pessoal,
                )
            )

        return SpedRecordDetail(
            sped_id=self.sped_id,
            linha=int(row[0]),
            reg=reg,
            nome=register.nome if register else "Registro não descrito no leiaute",
            descricao=register.descricao if register else "",
            nivel=int(row[2]),
            bloco=str(row[3]),
            caminho=path,
            campos=campos,
            linha_bruta="|" + "|".join([reg, *masked_fields]) + "|",
            alertas=[SpedAlert.model_validate_json(str(a[0])) for a in alert_rows],
            mapeado=bool(row[5]),
        )

    def alerts(self, limit: int = 500) -> list[SpedAlert]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT alert_json FROM alerts ORDER BY linha, codigo LIMIT ?", [limit]
            ).fetchall()
        return [SpedAlert.model_validate_json(str(r[0])) for r in rows]

    def search(self, query: str, limit: int = 50) -> SpedSearchResult:
        text = query.strip()
        with self._conn() as conn:
            match = re.fullmatch(r"linha\s*(\d{1,9})", text, flags=re.IGNORECASE)
            if match:
                sql = "SELECT linha, reg, raw FROM nodes WHERE linha = ? LIMIT ?"
                params: list[Any] = [int(match.group(1)), limit]
            elif (
                re.fullmatch(r"[0-9A-Za-z]\d{3}", text)
                and conn.execute(
                    "SELECT 1 FROM nodes WHERE reg = ? LIMIT 1", [text.upper()]
                ).fetchone()
            ):
                sql = "SELECT linha, reg, raw FROM nodes WHERE reg = ? ORDER BY linha LIMIT ?"
                params = [text.upper(), limit]
            else:
                like = "%" + text.replace("%", "").replace("_", "") + "%"
                sql = "SELECT linha, reg, raw FROM nodes WHERE raw ILIKE ? ORDER BY linha LIMIT ?"
                params = [like, limit]
            rows = conn.execute(sql, params).fetchall()
            hits = [
                SpedSearchHit(
                    linha=int(r[0]),
                    reg=str(r[1]),
                    rotulo=self._label(str(r[1]), self.layout.register(str(r[1])), str(r[2])),
                    caminho=[n.linha for n in self._path(conn, int(r[0]))],
                )
                for r in rows
            ]
        return SpedSearchResult(
            sped_id=self.sped_id, consulta=text, total=len(hits), resultados=hits
        )

    def register_table(self, reg: str) -> tuple[pl.DataFrame, pl.DataFrame]:
        """Tabela nomeada de um registro (para a caixa "Importar SPED") + excluídos com motivo."""
        register = self.layout.register(reg)
        if register is None or not register.campos:
            raise ValueError(f"O registro {reg} ainda não tem campos descritos no leiaute.")
        with self._conn() as conn:
            base = conn.sql(
                """
                SELECT n.linha, n.linha_pai, n.raw, p.reg AS reg_pai, p.raw AS raw_pai,
                       (SELECT string_agg(json_extract_string(a.alert_json, '$.titulo'), ' | ')
                        FROM alerts a WHERE a.linha = n.linha) AS motivo
                FROM nodes n LEFT JOIN nodes p ON p.linha = n.linha_pai
                WHERE n.reg = $reg ORDER BY n.linha
                """,
                params={"reg": reg},
            ).to_arrow_table()
            arquivo_row = conn.execute("SELECT arquivo FROM meta").fetchone()
        arquivo = str(arquivo_row[0]) if arquivo_row else ""
        df = pl.from_arrow(base)
        assert isinstance(df, pl.DataFrame)
        df = _expand_fields(df, "raw", register.campos, prefix="")
        parent_reg = register.pais[0] if register.pais else None
        if parent_reg:
            parent_layout = self.layout.register(parent_reg)
            if parent_layout and parent_layout.campos:
                keep = {
                    "CHV_NFE",
                    "NUM_DOC",
                    "DT_DOC",
                    "IND_OPER",
                    "COD_PART",
                    "COD_SIT",
                    "DT_INI",
                    "DT_FIN",
                    "DT_INV",
                    "CHV_CTE",
                }
                parent_fields = [f for f in parent_layout.campos if f.nome in keep]
                df = _expand_fields(
                    df,
                    "raw_pai",
                    parent_layout.campos,
                    prefix=f"{parent_reg.lower()}_",
                    only={f.nome for f in parent_fields},
                )
        df = df.with_columns(pl.lit(arquivo).alias("arquivo")).drop(["raw", "raw_pai", "reg_pai"])
        excluded = (
            df.filter(pl.col("motivo").is_not_null())
            .rename({"motivo": "motivo_exclusao"})
            .with_columns(pl.lit(f"SPED_{reg}").alias("regra_id"))
        )
        approved = df.filter(pl.col("motivo").is_null()).drop("motivo")
        return approved, excluded


def _expand_fields(
    df: pl.DataFrame,
    source: str,
    campos: list[Any],
    prefix: str,
    only: set[str] | None = None,
) -> pl.DataFrame:
    parts = pl.col(source).str.strip_chars("|").str.split("|")
    exprs: list[pl.Expr] = []
    for idx, field in enumerate(campos, start=1):
        if only is not None and field.nome not in only:
            continue
        value = parts.list.get(idx, null_on_oob=True)
        name = f"{prefix}{field.nome}"
        if field.tipo == "dinheiro":
            exprs.append(
                value.str.replace_all(r"\.", "")
                .str.replace(",", ".")
                .cast(pl.Decimal(precision=18, scale=2), strict=False)
                .alias(name)
            )
        elif field.tipo in {"decimal", "percentual"}:
            exprs.append(value.str.replace(",", ".").cast(pl.Float64, strict=False).alias(name))
        elif field.tipo == "data":
            exprs.append(
                pl.when(value.str.len_chars() == 8)
                .then(
                    pl.concat_str(
                        [
                            value.str.slice(4, 4),
                            pl.lit("-"),
                            value.str.slice(2, 2),
                            pl.lit("-"),
                            value.str.slice(0, 2),
                        ]
                    )
                )
                .otherwise(value)
                .alias(name)
            )
        else:
            exprs.append(value.alias(name))
    return df.with_columns(exprs) if exprs else df


def open_sped_file(path: Path, base_dir: Path | None = None) -> SpedFileSummary:
    """Processa (ou reaproveita) um arquivo SPED e devolve o resumo para o Mapa do arquivo."""
    if not path.is_file():
        raise FileNotFoundError("Arquivo SPED não encontrado.")
    sha = file_sha256(path)
    kind = detect_sped_kind(path)
    rules = effective_rules(kind)
    # O id muda quando as regras editadas mudam: o resultado em cache nunca fica desatualizado
    fingerprint = hashlib.sha256(
        f"{sha}:{kind}:{rules_fingerprint(kind)}:{guia_fingerprint(kind)}:{SCHEMA_VERSION}".encode()
    ).hexdigest()
    sped_id = f"sped_{fingerprint[:16]}"
    db_path = _db_path(sped_id, base_dir)

    if db_path.is_file():
        try:
            with duckdb.connect(str(db_path), read_only=True) as conn:
                row = conn.execute("SELECT summary_json, schema_version FROM meta").fetchone()
            if row and str(row[1]) == SCHEMA_VERSION:
                return SpedFileSummary.model_validate_json(str(row[0]))
        except duckdb.Error:
            pass
        db_path.unlink(missing_ok=True)

    layout = load_layout(kind)
    tmp_path = db_path.with_suffix(".tmp.duckdb")
    tmp_path.unlink(missing_ok=True)
    conn = duckdb.connect(str(tmp_path))
    try:
        conn.execute(
            """
            CREATE TABLE lines (
                linha BIGINT, reg VARCHAR, nivel INTEGER, linha_pai BIGINT,
                bloco VARCHAR, raw VARCHAR, mapeado BOOLEAN
            )
            """
        )

        def sink(batch: list[LineRow]) -> None:
            frame = pl.DataFrame(
                batch,
                schema={
                    "linha": pl.Int64,
                    "reg": pl.Utf8,
                    "nivel": pl.Int32,
                    "linha_pai": pl.Int64,
                    "bloco": pl.Utf8,
                    "raw": pl.Utf8,
                    "mapeado": pl.Boolean,
                },
            )
            conn.register("_batch", frame.to_arrow())
            conn.execute("INSERT INTO lines SELECT * FROM _batch")
            conn.unregister("_batch")

        stats = parse_sped_file(path, layout, sink, rules)

        alerts_frame = pl.DataFrame(
            {
                "linha": [a.linha for a in stats.alerts],
                "codigo": [a.codigo for a in stats.alerts],
                "alert_json": [a.model_dump_json() for a in stats.alerts],
            },
            schema={"linha": pl.Int64, "codigo": pl.Utf8, "alert_json": pl.Utf8},
        )
        conn.register("_alerts", alerts_frame.to_arrow())
        conn.execute("CREATE TABLE alerts AS SELECT * FROM _alerts")
        conn.unregister("_alerts")
        # Filhos diretos, alertas próprios e alertas na subárvore (ancestrais via CTE recursiva)
        conn.execute(
            """
            CREATE TABLE nodes AS
            WITH RECURSIVE
            own AS (SELECT linha, COUNT(*) AS n FROM alerts GROUP BY linha),
            up(linha, n) AS (
                SELECT l.linha_pai, own.n FROM own JOIN lines l ON l.linha = own.linha
                WHERE l.linha_pai IS NOT NULL
                UNION ALL
                SELECT l.linha_pai, up.n FROM up JOIN lines l ON l.linha = up.linha
                WHERE l.linha_pai IS NOT NULL
            ),
            below AS (SELECT linha, SUM(n) AS n FROM up GROUP BY linha),
            kids AS (SELECT linha_pai AS linha, COUNT(*) AS n FROM lines
                     WHERE linha_pai IS NOT NULL GROUP BY linha_pai)
            SELECT l.*,
                   COALESCE(kids.n, 0)::BIGINT AS filhos,
                   COALESCE(own.n, 0)::BIGINT AS alertas,
                   COALESCE(below.n, 0)::BIGINT AS alertas_abaixo
            FROM lines l
            LEFT JOIN kids ON kids.linha = l.linha
            LEFT JOIN own ON own.linha = l.linha
            LEFT JOIN below ON below.linha = l.linha
            ORDER BY l.linha
            """
        )
        conn.execute("DROP TABLE lines")
        conn.execute("CREATE INDEX idx_nodes_pai ON nodes(linha_pai)")
        conn.execute("CREATE INDEX idx_nodes_linha ON nodes(linha)")

        header = stats.header
        alert_codes = dict(sorted(stats.alert_totals.items()))
        summary = SpedFileSummary(
            sped_id=sped_id,
            sped=kind,
            arquivo=path.name,
            layout_nome=layout.nome,
            layout_versao=layout.versao,
            cod_ver=header.get("COD_VER", ""),
            empresa=header.get("NOME", ""),
            cnpj=header.get("CNPJ", ""),
            periodo_inicio=format_date(header.get("DT_INI", "")),
            periodo_fim=format_date(header.get("DT_FIN", "")),
            total_linhas=stats.total_linhas,
            blocos=_block_summaries(stats, layout),
            total_alertas=sum(stats.alert_totals.values()),
            alertas_por_codigo=alert_codes,
            sha256=sha,
        )
        conn.execute(
            "CREATE TABLE meta (summary_json VARCHAR, schema_version VARCHAR, arquivo VARCHAR)"
        )
        conn.execute(
            "INSERT INTO meta VALUES (?, ?, ?)",
            [summary.model_dump_json(), SCHEMA_VERSION, path.name],
        )
    except Exception:
        conn.close()
        tmp_path.unlink(missing_ok=True)
        raise
    conn.close()
    tmp_path.replace(db_path)
    return summary


def to_decimal_or_zero(raw: str) -> Decimal:
    return parse_decimal(raw) or Decimal("0")
