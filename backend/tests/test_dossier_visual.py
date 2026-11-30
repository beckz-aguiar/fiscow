"""Indicadores visuais e PDF do Dossiê (Spec 0007, H5)."""

from __future__ import annotations

import tempfile
from decimal import Decimal

import pytest

from app.engine.executor import build_default_example_graph, execute_graph
from app.reporting import pdf
from app.reporting.charts import chart_colors, difference_by_rule
from tests.conftest import make_client


def _run_id() -> str:
    return execute_graph(build_default_example_graph(), lake_dir=tempfile.mkdtemp()).run_id


def test_dossier_has_the_three_visual_indicators() -> None:
    client = make_client()
    run_id = _run_id()
    html_doc = client.post(f"/api/runs/{run_id}/dossier", json={}).json()["html"]
    assert "Resultado das conferências" in html_doc
    assert "Onde está a diferença" in html_doc
    assert "Caminho dos dados" in html_doc
    # Todo número do gráfico também aparece escrito (não depende só da cor)
    assert "6 de 8 seguiram" in html_doc
    assert "R$ 40,00" in html_doc and "-R$ 25,00" in html_doc


def test_difference_by_rule_sums_per_rule_and_folds_the_tail() -> None:
    rows = [{"regra_titulo": f"Regra {i}", "diferenca": Decimal(i)} for i in range(1, 12)]
    rows.append({"regra_titulo": "Regra 1", "diferenca": Decimal("-0.5")})
    out = difference_by_rule(rows, chart_colors(False, "#157347", "#9A5B00"), limit=8)
    assert "Outras 3 regras" in out
    # As 3 menores (Regra 1 = 1 - 0,5; Regra 2; Regra 3) viram "Outras": 0,50 + 2 + 3
    assert "R$ 5,50" in out and "Regra 11" in out
    assert difference_by_rule([], chart_colors(True, "#4ADE80", "#FBBF24")) == ""


def test_pdf_route_prints_the_regenerated_dossier(monkeypatch: pytest.MonkeyPatch) -> None:
    printed: list[str] = []

    def fake_pdf(html_doc: str, timeout_s: int = 120) -> bytes:
        printed.append(html_doc)
        return b"%PDF-1.7 fake"

    monkeypatch.setattr("app.api.routes.html_to_pdf", fake_pdf)
    client = make_client()
    res = client.post(f"/api/runs/{_run_id()}/dossier/pdf", json={})
    assert res.status_code == 200 and res.headers["content-type"] == "application/pdf"
    assert res.content.startswith(b"%PDF-") and "Caminho dos dados" in printed[0]


def test_pdf_without_browser_explains_the_alternative(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pdf, "find_browser", lambda: None)
    with pytest.raises(pdf.PdfUnavailableError, match="Salvar como PDF"):
        pdf.html_to_pdf("<html></html>")
    monkeypatch.setattr(
        "app.api.routes.html_to_pdf",
        lambda *_a, **_k: (_ for _ in ()).throw(pdf.PdfUnavailableError("sem Edge")),
    )
    res = make_client().post(f"/api/runs/{_run_id()}/dossier/pdf", json={})
    assert res.status_code == 503
