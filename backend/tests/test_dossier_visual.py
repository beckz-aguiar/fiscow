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


def test_pdf_is_white_and_ignores_the_theme_colors(monkeypatch: pytest.MonkeyPatch) -> None:
    """0.3.1: o PDF sai em A4, fundo branco, sem as cores do tema (mesmo no tema escuro)."""
    printed: list[str] = []
    monkeypatch.setattr(
        "app.api.routes.html_to_pdf", lambda h, timeout_s=120: printed.append(h) or b"%PDF-"
    )
    escuro = {"brand": {"background": "#141513", "surface": "#1C1D1A", "primary": "#8DBF4A"}}
    client = make_client()
    run_id = _run_id()
    res = client.post(f"/api/runs/{run_id}/dossier/pdf", json={"brand_theme": escuro})
    assert res.status_code == 200
    doc = printed[0]
    assert "#141513" not in doc and "#1C1D1A" not in doc and "#8DBF4A" not in doc
    assert "--brand-background: #FFFFFF" in doc and "color-scheme: light" in doc
    assert "size: A4" in doc and "thead { display: table-header-group; }" in doc
    # A exportação HTML continua com o tema escolhido
    tela = client.post(f"/api/runs/{run_id}/dossier", json={"brand_theme": escuro}).json()["html"]
    assert "#141513" in tela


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


# ---------------------------------------------- seções configuráveis (Spec 0008, H9)
MARCAS = {
    "indicadores": "Base de cálculo analisada",
    "graficos": "Resultado das conferências",
    "raiox": "Caminho do dinheiro (Raio-X)",
    "oportunidades": "Oportunidades Fiscais &amp; Perfil da Empresa",
    "memoria_calculo": "Memória de Cálculo (Item a Item)",
    "etapas": "Etapas da Revisão",
    "rota": "Rota de Tratamento",
    "tabelas_tratadas": "Tabelas tratadas no Data Lake",
    "glossario": "<h2>Glossário</h2>",
    "exclusoes": "Registros Desconsiderados na Revisão",
    "integridade": "Integridade dos Documentos Fiscais",
    "fundamentacao": "Fundamentação Legal de Referência",
}


def test_section_catalog_lists_only_existing_sections() -> None:
    secoes = make_client().get("/api/dossier/secoes").json()
    assert [s["id"] for s in secoes] == list(MARCAS)


def test_default_dossier_has_every_section() -> None:
    html_doc = make_client().post(f"/api/runs/{_run_id()}/dossier", json={}).json()["html"]
    for secao, marca in MARCAS.items():
        assert marca in html_doc, secao


@pytest.mark.parametrize(
    "escolha", [["indicadores", "glossario"], ["etapas", "rota", "exclusoes"], []]
)
def test_chosen_sections_produce_exactly_that_output(escolha: list[str]) -> None:
    res = make_client().post(f"/api/runs/{_run_id()}/dossier", json={"secoes": escolha}).json()
    for secao, marca in MARCAS.items():
        assert (marca in res["html"]) == (secao in escolha), secao
    # Markdown acompanha a escolha e renumera as seções
    assert ("Resumo da Revisão" in res["markdown"]) == ("etapas" in escolha)
    assert ("## Glossário" in res["markdown"]) == ("glossario" in escolha)
    if "etapas" in escolha:
        assert "## 1. Resumo da Revisão" in res["markdown"]
    assert "Dossiê" in res["html"]  # cabeçalho sempre presente


def test_unknown_section_is_refused() -> None:
    res = make_client().post(f"/api/runs/{_run_id()}/dossier", json={"secoes": ["inventada"]})
    assert res.status_code == 400


def test_choice_saved_in_the_flow_box_is_respected_by_the_run() -> None:
    graph = build_default_example_graph()
    for node in graph.nodes:
        if node.type == "dossier_export":
            node.config["secoes"] = ["graficos"]
    run = execute_graph(graph, lake_dir=tempfile.mkdtemp())
    assert run.dossier is not None
    html_doc = run.dossier.html
    assert MARCAS["graficos"] in html_doc and MARCAS["etapas"] not in html_doc
    # Regenerar sem escolha explícita usa a escolha salva no fluxo
    again = make_client().post(f"/api/runs/{run.run_id}/dossier", json={}).json()["html"]
    assert MARCAS["graficos"] in again and MARCAS["fundamentacao"] not in again
