"""Testes automatizados da engine DAG, Data Quality, Trilha de Exclusões e Dossiê White-Label."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from app.config import DEFAULT_FIXTURES_DIR
from app.domain.models import (
    BrandTheme,
    BrandTokens,
    EdgeDefinition,
    GraphDefinition,
    NodeDefinition,
)
from app.engine.dag import CycleDetectedError, topological_sort_graph
from app.engine.executor import build_default_example_graph, execute_graph
from app.engine.store import DuckDBAuditStore
from app.parsers.nfe_xml import parse_nfe_directory


def test_dag_detects_cycle() -> None:
    cyclic_graph = GraphDefinition(
        graph_id="cyclic",
        name="Grafo com Ciclo",
        nodes=[
            NodeDefinition(id="a", type="ingest_nfe_xml", label="A"),
            NodeDefinition(id="b", type="audit_filter", label="B"),
        ],
        edges=[
            EdgeDefinition(id="e1", source="a", target="b"),
            EdgeDefinition(id="e2", source="b", target="a"),
        ],
    )
    with pytest.raises(CycleDetectedError):
        topological_sort_graph(cyclic_graph)


def test_nfe_data_quality_checks_all_fixture_anomalies() -> None:
    output = parse_nfe_directory(DEFAULT_FIXTURES_DIR)
    dq = output.data_quality

    assert dq.arquivos_lidos == 5
    assert dq.notas_unicas == 4
    assert dq.itens_lidos == 8
    assert output.approved_df.height == 6
    assert output.excluded_df.height == 2

    issue_codes = {issue.codigo for issue in dq.issues}
    assert "DUPLICATE_CHAVE_NFE" in issue_codes
    assert "CANCELLED_OR_DENIED_NFE" in issue_codes
    assert "HEADER_ITEMS_MISMATCH" in issue_codes
    assert "SEQUENCE_GAP" in issue_codes

    seq_issue = next(issue for issue in dq.issues if issue.codigo == "SEQUENCE_GAP")
    assert 1004 in seq_issue.detalhes["numeros_faltantes"]


def test_full_pipeline_determinism_and_audit_trail(tmp_path: Path) -> None:
    graph = build_default_example_graph()

    run_1 = execute_graph(graph, runs_dir=tmp_path, run_id="run_det_1")
    run_2 = execute_graph(graph, runs_dir=tmp_path, run_id="run_det_2")

    assert run_1.execution_order == [
        "ingestao_nfe",
        "filtro_vendas_autorizadas",
        "regra_icms_aliquotas",
        "tabela_tratada",
        "dossie_auditoria",
    ]
    assert run_1.execution_order == run_2.execution_order

    # Valida invariante entrada == aprovados + excluídos em todos os nós
    for node_id in run_1.execution_order:
        s1 = run_1.nodes[node_id]
        s2 = run_2.nodes[node_id]
        assert s1.input_count == s1.approved_count + s1.excluded_count
        assert s1.input_count == s2.input_count
        assert s1.approved_count == s2.approved_count
        assert s1.excluded_count == s2.excluded_count

    # Contagens exatas esperadas com as 5 fixtures sintéticas
    assert run_1.nodes["ingestao_nfe"].input_count == 8
    assert run_1.nodes["ingestao_nfe"].approved_count == 6
    assert run_1.nodes["ingestao_nfe"].excluded_count == 2

    assert run_1.nodes["filtro_vendas_autorizadas"].input_count == 6
    assert run_1.nodes["filtro_vendas_autorizadas"].approved_count == 4
    assert run_1.nodes["filtro_vendas_autorizadas"].excluded_count == 2

    rule_summary = run_1.nodes["regra_icms_aliquotas"]
    assert rule_summary.input_count == 4
    assert rule_summary.approved_count == 4
    assert rule_summary.excluded_count == 0
    assert rule_summary.metrics["total_base"] == 5000.0
    assert rule_summary.metrics["total_destacado"] == 795.0
    assert rule_summary.metrics["total_esperado"] == 780.0
    assert rule_summary.metrics["total_diferenca"] == 15.0
    assert rule_summary.metrics["itens_conformes"] == 2
    assert rule_summary.metrics["itens_divergentes"] == 2

    # Inspeciona a Trilha de Exclusões diretamente no DuckDB persistido
    with DuckDBAuditStore(tmp_path / "run_det_1.duckdb") as store:
        excl_filter = store.inspect_node("run_det_1", "filtro_vendas_autorizadas", kind="excluded")
        assert excl_filter.total == 2
        motivos = [str(row["motivo_exclusao"]) for row in excl_filter.rows]
        assert any("CFOP" in m for m in motivos)
        assert any("não autorizada" in m.lower() for m in motivos)

        calc_page_1 = store.inspect_node("run_det_1", "regra_icms_aliquotas", kind="approved")

    with DuckDBAuditStore(tmp_path / "run_det_2.duckdb") as store:
        calc_page_2 = store.inspect_node("run_det_2", "regra_icms_aliquotas", kind="approved")

    assert calc_page_1.rows == calc_page_2.rows


def test_dossier_inherits_white_label_brand_and_has_no_hardcoded_hex(tmp_path: Path) -> None:
    custom_theme = BrandTheme(
        appName="Consultoria Alfa Tax",
        subtitle="Auditoria Fiscal Independente",
        brand=BrandTokens(
            primary="#1A4D8F",
            secondary="#102A43",
            accent="#2B6CB0",
            surface="#FFFFFF",
            background="#F5F7FA",
            textPrimary="#102A43",
            textMuted="#486581",
            border="#D9E2EC",
        ),
    )
    graph = build_default_example_graph()
    result = execute_graph(graph, brand_theme=custom_theme, runs_dir=tmp_path, run_id="run_wl")

    assert result.dossier is not None
    html_content = result.dossier.html
    assert "Consultoria Alfa Tax" in html_content
    assert "--brand-primary: #1A4D8F;" in html_content
    assert "data:image/png;base64," in html_content

    # Garante que não há nenhuma cor hexadecimal hardcoded no CSS fora do bloco :root { ... }
    style_match = re.search(r"<style>(.*?)</style>", html_content, flags=re.DOTALL)
    assert style_match is not None
    style_body = style_match.group(1)
    style_without_root = re.sub(r":root\s*\{.*?\}", "", style_body, flags=re.DOTALL)
    assert re.search(r"#[0-9a-fA-F]{3,6}\b", style_without_root) is None


def test_temas_grafite_lima_tem_contraste_e_pares_claro_escuro() -> None:
    """Rebranding: cada família tem claro e escuro; tokens novos opcionais e validados."""
    import pytest
    from pydantic import ValidationError

    from app.config import load_raw_brand_config
    from app.domain.models import BrandConfigFile

    cfg = BrandConfigFile.model_validate(load_raw_brand_config())
    assert cfg.activePreset == "grafite-lima-escuro"
    pares = {(p.family, p.mode) for p in cfg.presets.values()}
    assert pares == {
        ("classica", "claro"),
        ("classica", "escuro"),
        ("grafite-lima", "claro"),
        ("grafite-lima", "escuro"),
    }
    claro = cfg.presets["grafite-lima-claro"].brand
    assert (claro.primary, claro.primaryText, claro.onPrimary) == ("#84CC16", "#4D7C0F", "#18181B")
    # Temas antigos (sem os tokens novos) continuam válidos
    assert BrandTokens().primaryText is None
    with pytest.raises(ValidationError):
        BrandTokens(primaryText="lima")


def test_dossie_usa_a_cor_de_texto_da_marca(tmp_path: Path) -> None:
    tema = BrandTheme(brand=BrandTokens(primary="#84CC16", primaryText="#4D7C0F"))
    graph = build_default_example_graph()
    result = execute_graph(graph, brand_theme=tema, runs_dir=tmp_path, run_id="run_tema")
    assert result.dossier is not None
    assert "--brand-primary: #4D7C0F;" in result.dossier.html
