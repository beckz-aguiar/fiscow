"""Testes da aba Guias SPED: catálogo, regras, pacotes e tabela tratada (Specs 0004/0005)."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.domain.guias import RegraEdicao
from app.domain.models import GraphDefinition
from app.engine import executor, sped_explorer
from app.engine.sped_explorer import open_sped_file
from app.parsers.sped_efd import detect_sped_kind, parse_sped_file
from app.parsers.sped_layout import load_layout
from app.rules.guias import effective_rules, load_guia, rules_fingerprint, save_overrides
from app.rules.loader import list_rule_packs, load_rule_pack, reset_user_pack, save_user_pack
from tests.conftest import make_client

FIX = Path(__file__).resolve().parent / "fixtures" / "sped"
ICMS = FIX / "efd_icms_ipi_exemplo.txt"
CONTRIB = FIX / "efd_contribuicoes_exemplo.txt"


def _alert_codes(path: Path) -> list[str]:
    kind = detect_sped_kind(path)
    stats = parse_sped_file(path, load_layout(kind), lambda _b: None, effective_rules(kind))
    return sorted(a.codigo for a in stats.alerts)


def test_catalogs_extracted_from_official_guides() -> None:
    icms = load_guia("efd_icms_ipi")
    contrib = load_guia("efd_contribuicoes")
    assert icms.versao_guia == "3.2.4" and len(icms.registros) >= 250
    assert contrib.versao_guia == "1.35" and len(contrib.registros) >= 190
    c100 = next(r for r in icms.registros if r.codigo == "C100")
    assert c100.nivel == 2 and len(c100.campos) == 29
    soma_icms = [r for r in c100.regras if r.tipo == "soma_filhos" and r.campo == "VL_ICMS"]
    assert soma_icms and soma_icms[0].filho == "C190"
    assert "registros analíticos (C190)" in soma_icms[0].texto_oficial


def test_layout_covers_every_register_of_both_speds() -> None:
    for kind in ("efd_icms_ipi", "efd_contribuicoes"):
        layout = load_layout(kind)
        guia = load_guia(kind)
        assert {r.codigo for r in guia.registros} <= {r.codigo for r in layout.registros}


def test_detects_sped_kind() -> None:
    assert detect_sped_kind(ICMS) == "efd_icms_ipi"
    assert detect_sped_kind(CONTRIB) == "efd_contribuicoes"


def test_examples_have_no_false_positives_with_all_guide_rules() -> None:
    assert _alert_codes(CONTRIB) == []
    assert _alert_codes(ICMS) == [
        "CONTAGEM_9900_DIVERGENTE",
        "REGISTRO_ORFAO",
        "fiscow.C100.VL_DOC.soma_vl_opr",
    ]


def test_guide_rule_catches_invalid_value(tmp_path: Path) -> None:
    text = ICMS.read_bytes().decode("latin-1").replace("|C100|1|0|C003|", "|C100|7|0|C003|", 1)
    broken = tmp_path / "efd.txt"
    broken.write_bytes(text.encode("latin-1"))
    assert "C100.IND_OPER.valores_validos" in _alert_codes(broken)


def test_disabling_a_rule_changes_results_and_cache_key() -> None:
    before = rules_fingerprint("efd_icms_ipi")
    save_overrides("efd_icms_ipi", {"fiscow.C100.VL_DOC.soma_vl_opr": RegraEdicao(ativa=False)})
    assert "fiscow.C100.VL_DOC.soma_vl_opr" not in _alert_codes(ICMS)
    assert rules_fingerprint("efd_icms_ipi") != before
    rule = next(
        r for r in effective_rules("efd_icms_ipi") if r.id == "fiscow.C100.VL_DOC.soma_vl_opr"
    )
    assert rule.editada and not rule.ativa


def test_tolerance_edit_silences_small_difference() -> None:
    save_overrides("efd_icms_ipi", {"fiscow.C100.VL_DOC.soma_vl_opr": RegraEdicao(tolerancia=1000)})
    assert "fiscow.C100.VL_DOC.soma_vl_opr" not in _alert_codes(ICMS)


def test_unknown_rule_edit_is_rejected() -> None:
    with pytest.raises(ValueError):
        save_overrides("efd_icms_ipi", {"nao.existe": RegraEdicao(ativa=False)})


def test_pack_edit_is_saved_apart_and_restorable() -> None:
    original = load_rule_pack("pis_nao_cumulativo")
    rule = original.regras[0].model_copy(update={"aliquota_esperada": 0.65})
    saved = save_user_pack(original.model_copy(update={"regras": [rule]}))
    assert saved.origem == "editado"
    assert load_rule_pack("pis_nao_cumulativo").regras[0].aliquota_esperada == 0.65
    assert (
        next(p for p in list_rule_packs() if p.pack_id == "pis_nao_cumulativo").origem == "editado"
    )
    assert reset_user_pack("pis_nao_cumulativo") is True
    assert load_rule_pack("pis_nao_cumulativo").regras[0].aliquota_esperada == 1.65


def test_pis_cofins_flow_finds_planted_item_and_saves_treated_table(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sped_explorer, "sped_db_dir", lambda: tmp_path / "sped")
    (tmp_path / "sped").mkdir()
    graph = GraphDefinition.model_validate(
        {
            "graph_id": "g",
            "name": "PIS",
            "nodes": [
                {
                    "id": "sped",
                    "type": "ingest_sped",
                    "label": "SPED",
                    "config": {"source_path": "exemplo_contribuicoes", "registro": "C170"},
                },
                {
                    "id": "pis",
                    "type": "legal_rule_apply",
                    "label": "PIS",
                    "config": {"rule_pack": "pis_nao_cumulativo"},
                },
                {
                    "id": "lake",
                    "type": "lake_publish",
                    "label": "Tabela tratada",
                    "config": {"table_name": "pis_conferido"},
                },
            ],
            "edges": [
                {"id": "1", "source": "sped", "target": "pis"},
                {"id": "2", "source": "pis", "target": "lake"},
            ],
        }
    )
    lake = tmp_path / "lake"
    result = executor.execute_graph(graph, runs_dir=tmp_path, lake_dir=str(lake))
    pis = result.nodes["pis"].metrics
    assert pis["itens_divergentes"] == 1 and pis["total_diferenca"] == -10.0
    assert (lake / "tables" / "pis_conferido.parquet").is_file()

    client = make_client()
    rota = client.get("/api/lake/tables/pis_conferido/rota", params={"lake_dir": str(lake)}).json()
    assert [p["tipo"] for p in rota["passos"]] == [
        "ingest_sped",
        "legal_rule_apply",
        "lake_publish",
    ]
    assert rota["origens"][0]["sha256"] and rota["linhas"] == 3
    catalog = client.get("/api/lake/catalog", params={"lake_dir": str(lake)}).json()
    assert catalog["tables"][0]["tem_rota"] is True


def test_explorer_opens_contribuicoes(tmp_path: Path) -> None:
    summary = open_sped_file(CONTRIB, base_dir=tmp_path)
    assert summary.sped == "efd_contribuicoes" and summary.total_alertas == 0
    assert any(b.bloco == "M" for b in summary.blocos)


def test_guias_api(monkeypatch: pytest.MonkeyPatch) -> None:
    client = make_client()
    resumos = client.get("/api/guias").json()
    assert {r["sped"] for r in resumos} == {
        "efd_icms_ipi",
        "efd_contribuicoes",
        "ecd",
        "ecf",
        "efd_reinf",
        "e_financeira",
    }
    icms = next(r for r in resumos if r["sped"] == "efd_icms_ipi")
    assert icms["documento"] == "Guia Prático da EFD ICMS/IPI" and icms["origem"] == "embutido"
    assert icms["url_fonte"].startswith("https://www.gov.br/sped/")
    regs = client.get("/api/guias/efd_icms_ipi/registros", params={"q": "C19"}).json()
    assert any(r["codigo"] == "C190" for r in regs)
    c100 = client.get("/api/guias/efd_icms_ipi/registros/C100").json()
    assert c100["regras"][0]["origem"] == "fiscow"
    assert client.get("/api/guias/efd_xxx/registros").status_code == 404

    res = client.put(
        "/api/guias/efd_icms_ipi/regras",
        json={"edicoes": {"C100.IND_OPER.valores_validos": {"severidade": "warning"}}},
    )
    assert res.status_code == 200
    edited = client.get("/api/guias/efd_icms_ipi/regras", params={"registro": "C100"}).json()
    assert (
        next(r for r in edited if r["id"] == "C100.IND_OPER.valores_validos")["severidade"]
        == "warning"
    )
    assert client.delete("/api/guias/efd_icms_ipi/regras").json() == {"restaurado": True}

    pack = client.get("/api/rules-packs").json()
    pis = next(p for p in pack if p["pack_id"] == "pis_nao_cumulativo")
    pis["regras"][0]["aliquota_esperada"] = 2.0
    assert client.put("/api/rules-packs/pis_nao_cumulativo", json=pis).json()["origem"] == "editado"
    pis["regras"][0]["aliquota_esperada"] = 500
    assert client.put("/api/rules-packs/pis_nao_cumulativo", json=pis).status_code == 422
    pis["regras"][0]["aliquota_esperada"] = 1.65
    assert client.put("/api/rules-packs/outro", json=pis).status_code == 400
    assert client.delete("/api/rules-packs/pis_nao_cumulativo").json() == {"restaurado": True}


def test_dossier_has_route_treated_table_and_glossary(tmp_path: Path) -> None:
    from app.engine.executor import build_default_example_graph

    result = executor.execute_graph(build_default_example_graph(), runs_dir=tmp_path)
    assert result.dossier is not None
    md, page = result.dossier.markdown, result.dossier.html
    assert "## Rota de tratamento" in md and "SHA-256" in md
    assert "## Tabelas tratadas no Data Lake" in md and "icms_saidas_conferido" in md
    assert "## Glossário" in md and "**CFOP:**" in md
    assert "Rota de Tratamento" in page and "class='glossary'" in page
