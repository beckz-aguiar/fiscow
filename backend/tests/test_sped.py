"""Testes do parser SPED, do Explorador e da caixa "Importar SPED" (Spec 0002)."""

from __future__ import annotations

from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from app.engine import executor, sped_explorer
from app.engine.sped_explorer import SpedExplorer, open_sped_file
from app.parsers.sped_efd import LineRow, detect_sped_kind, parse_sped_file
from app.parsers.sped_layout import format_brl, load_layout
from app.rules.guias import effective_rules
from tests.conftest import make_client

EXAMPLE = Path(__file__).resolve().parent / "fixtures" / "sped" / "efd_icms_ipi_exemplo.txt"


def _parse(path: Path) -> tuple[list[LineRow], list[str]]:
    rows: list[LineRow] = []
    kind = detect_sped_kind(path)
    stats = parse_sped_file(path, load_layout(kind), rows.extend, effective_rules(kind))
    return rows, sorted(a.codigo for a in stats.alerts)


def _write(tmp_path: Path, lines: list[str]) -> Path:
    target = tmp_path / "efd.txt"
    target.write_bytes(("\r\n".join(lines) + "\r\n").encode("latin-1"))
    return target


def test_example_has_exactly_the_three_planted_problems() -> None:
    _rows, codes = _parse(EXAMPLE)
    assert codes == [
        "CONTAGEM_9900_DIVERGENTE",
        "REGISTRO_ORFAO",
        "fiscow.C100.VL_DOC.soma_vl_opr",
    ]


def test_parent_child_hierarchy_by_level_stack() -> None:
    rows, _ = _parse(EXAMPLE)
    by_line = {r["linha"]: r for r in rows}
    roots = [r["reg"] for r in rows if r["linha_pai"] is None]
    assert roots == ["0000", "9999"]
    for row in rows:
        if row["reg"] in {"C170", "C190"} and by_line[row["linha_pai"]]["reg"] == "C100":
            assert by_line[row["linha_pai"]]["nivel"] == 2
    orphan = next(r for r in rows if r["reg"] == "C170")
    assert by_line[orphan["linha_pai"]]["reg"] == "C001"


def test_unmapped_register_repeated_does_not_crash(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        ["|0000|019|0|01012026|31012026|X|1||SP|1|1|||A|0|", "|0001|0|",
         "|0XYZ|a|", "|0XYZ|b|", "|0990|4|", "|9999|6|"],
    )
    rows, codes = _parse(path)
    assert codes.count("REGISTRO_NAO_MAPEADO") == 1
    assert [r["reg"] for r in rows].count("0XYZ") == 2


def test_malformed_and_blank_lines_are_reported(tmp_path: Path) -> None:
    path = _write(tmp_path, ["|0000|019|0|01012026|31012026|X|1||SP|1|1|||A|0|", "",
                             "linha sem pipes", "|9999|4|"])
    _rows, codes = _parse(path)
    assert "LINHA_VAZIA" in codes and "LINHA_MALFORMADA" in codes


def test_content_after_9999_is_ignored(tmp_path: Path) -> None:
    path = _write(tmp_path, ["|0000|019|0|01012026|31012026|X|1||SP|1|1|||A|0|", "|9999|2|",
                             "SBRCAAEPDR...assinatura..."])
    rows, codes = _parse(path)
    assert len(rows) == 2 and "LINHA_MALFORMADA" not in codes


@settings(
    max_examples=60,
    deadline=None,  # com medição de cobertura cada exemplo fica mais lento
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(st.lists(st.text(alphabet="|ABC0129,.xyz \t", max_size=40), max_size=30))
def test_parser_never_crashes_on_garbage(tmp_path: Path, lines: list[str]) -> None:
    path = tmp_path / "lixo.txt"
    path.write_text("\n".join(lines), encoding="latin-1", errors="replace")
    rows: list[LineRow] = []
    parse_sped_file(path, load_layout(), rows.extend, effective_rules("efd_icms_ipi"))


def test_brl_formatting() -> None:
    from decimal import Decimal

    assert format_brl(Decimal("1234567.5")) == "R$ 1.234.567,50"
    assert format_brl(Decimal("-0.1")) == "-R$ 0,10"


def test_explorer_map_tree_record_and_search(tmp_path: Path) -> None:
    summary = open_sped_file(EXAMPLE, base_dir=tmp_path)
    bloco_c = next(b for b in summary.blocos if b.bloco == "C")
    assert "7 notas fiscais" in bloco_c.frase
    assert "2 de entrada e 5 de saída" in bloco_c.frase
    assert bloco_c.alertas == 2

    ex = SpedExplorer(summary.sped_id, base_dir=tmp_path)
    root = ex.children(None)
    assert [n.reg for n in root.nos] == ["0000", "9999"]
    assert root.nos[0].alertas_abaixo == 3

    page = ex.children(1, offset=0, limit=5)
    assert page.total == 20 and len(page.nos) == 5

    pf = ex.search("C003").resultados[0]
    record = ex.record(pf.linha)
    cpf = next(c for c in record.campos if c.nome == "CPF")
    assert cpf.valor_formatado == "***.456.789-**"
    assert "12345678909" not in record.linha_bruta
    assert [n.reg for n in record.caminho] == ["0000", "0001", "0150"]
    revealed = ex.record(pf.linha, reveal_personal=True)
    assert "12345678909" in revealed.linha_bruta

    nota = ex.search("000104").resultados[0]
    assert nota.reg == "C100" and nota.caminho[-1] == nota.linha
    detail = ex.record(nota.linha)
    assert [a.codigo for a in detail.alertas] == ["fiscow.C100.VL_DOC.soma_vl_opr"]
    assert next(c for c in detail.campos if c.nome == "IND_OPER").valor_formatado == "Saída"


def test_reopening_same_file_reuses_processing(tmp_path: Path) -> None:
    first = open_sped_file(EXAMPLE, base_dir=tmp_path)
    second = open_sped_file(EXAMPLE, base_dir=tmp_path)
    assert first.sped_id == second.sped_id
    assert len(list(tmp_path.glob("*.duckdb"))) == 1


def test_api_open_navigate_and_guard_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sped_explorer, "sped_db_dir", lambda: tmp_path)
    client = make_client()

    summary = client.post("/api/sped/open", json={"source_path": "exemplo"}).json()
    sped_id = summary["sped_id"]
    assert summary["total_alertas"] == 3

    roots = client.get(f"/api/sped/{sped_id}/nodes").json()
    assert [n["reg"] for n in roots["nos"]] == ["0000", "9999"]
    record = client.get(f"/api/sped/{sped_id}/records/1").json()
    assert record["reg"] == "0000"
    assert client.get(f"/api/sped/{sped_id}/records/99999").status_code == 404
    assert client.get("/api/sped/sped_zzz/nodes").status_code == 400

    bad = client.post("/api/sped/open", json={"source_path": "uploads/../../segredo.txt"})
    assert bad.status_code == 400
    not_txt = client.post("/api/sped/open", json={"source_path": str(EXAMPLE.with_suffix(".xml"))})
    assert not_txt.status_code == 400


def test_api_upload_sped(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.api.sped_routes.ensure_uploads_dir", lambda: tmp_path)
    client = make_client()
    res = client.post(
        "/api/uploads/sped", files={"file": ("efd jan.txt", EXAMPLE.read_bytes(), "text/plain")}
    )
    assert res.status_code == 200
    body = res.json()
    assert body["arquivo"] == "efd_jan.txt"
    assert (tmp_path / body["source_path"].split("/")[1] / "efd_jan.txt").is_file()
    assert client.post(
        "/api/uploads/sped", files={"file": ("x.exe", b"MZ", "application/octet-stream")}
    ).status_code == 400


def test_flow_node_ingest_sped_feeds_trail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sped_explorer, "sped_db_dir", lambda: tmp_path / "sped")
    (tmp_path / "sped").mkdir()
    graph = {
        "graph_id": "g",
        "name": "SPED",
        "nodes": [
            {"id": "sped", "type": "ingest_sped", "label": "SPED",
             "config": {"source_path": "exemplo", "registro": "C170"}},
            {"id": "filtro", "type": "audit_filter", "label": "Filtro",
             "config": {"conditions": [{"campo": "CFOP", "operador": "eq", "valor": "2101"}]}},
        ],
        "edges": [{"id": "e1", "source": "sped", "target": "filtro"}],
    }
    from app.domain.models import GraphDefinition

    result = executor.execute_graph(GraphDefinition.model_validate(graph), runs_dir=tmp_path)
    sped = result.nodes["sped"]
    assert (sped.approved_count, sped.excluded_count) == (3, 1)
    assert result.nodes["filtro"].approved_count == 3
