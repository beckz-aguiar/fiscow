"""Catálogos das 6 escriturações e atualização pelo Portal SPED (Spec 0007), sem rede."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from app.engine.sped_explorer import open_sped_file
from app.parsers.sped_efd import detect_sped_kind
from app.parsers.sped_layout import load_layout
from app.rules import guias, guias_update
from app.rules.guias import SPED_KINDS, bloco_de, load_guia
from tests.conftest import make_client


@pytest.mark.parametrize("sped", SPED_KINDS)
def test_every_catalog_loads_with_its_official_source(sped: str) -> None:
    guia = load_guia(sped)
    assert guia.versao_guia and guia.url_fonte.startswith(("https://www.gov.br/", "http://sped"))
    assert len(guia.registros) >= 5
    if guia.formato == "registros":
        # O próprio Guia traz alguns registros sem tabela de campos (ex.: C191, D700)
        com_campos = sum(1 for r in guia.registros if r.campos)
        assert com_campos >= 0.98 * len(guia.registros)


def test_ecd_and_ecf_registers_come_from_the_cofis_manuals() -> None:
    ecd = {r.codigo: r for r in load_guia("ecd").registros}
    i050 = ecd["I050"]
    assert i050.nivel == 3 and [c.nome for c in i050.campos][:4] == [
        "REG",
        "DT_ALT",
        "COD_NAT",
        "IND_CTA",
    ]
    assert next(r for r in i050.regras if r.campo == "IND_CTA").valores == ["S", "A"]
    assert "COD_HASH_SUB" in {c.nome for c in ecd["0000"].campos}
    ecf = {r.codigo: r for r in load_guia("ecf").registros}
    k155 = ecf["K155"]
    assert [c.nome for c in k155.campos][-1] == "IND_VL_SLD_FIN"
    assert "REGRA_NATUREZA_PERMITIDA_PATRIMONIAL" in k155.validacao_registro
    assert load_guia("ecf").blocos["M"].startswith("Livro Eletrônico")


def test_event_catalogs_reinf_and_e_financeira() -> None:
    reinf = {r.codigo: r for r in load_guia("efd_reinf").registros}
    assert "R-2010" in reinf and "Quem está obrigado" in reinf["R-2010"].validacao_registro
    assert bloco_de("efd_reinf", "R-4010") == "4"
    efin = {r.codigo: r for r in load_guia("e_financeira").registros}
    mov = efin["evtMovOpFin"]
    assert len(mov.campos) > 100 and any(c.grupo for c in mov.campos)
    assert bloco_de("e_financeira", "evtMovOpFin") == "M"


def _ecd_file(tmp_path: Path) -> Path:
    linhas = [
        "|0000|LECD|01012026|31012026|EMPRESA EXEMPLO LTDA|00000000000191|SP||3550308||"
        "0|0|0|0||0|0||N|N|0|0||",
        "|0001|0|",
        "|0990|3|",
        "|I001|0|",
        "|I010|G|9.00|",
        "|I990|3|",
        "|9001|0|",
        "|9900|0000|1|",
        "|9990|3|",
        "|9999|10|",
    ]
    path = tmp_path / "ecd_exemplo.txt"
    path.write_text("\n".join(linhas) + "\n", encoding="latin-1")
    return path


def test_ecd_file_is_detected_and_opened_in_the_explorer(tmp_path: Path) -> None:
    path = _ecd_file(tmp_path)
    assert detect_sped_kind(path) == "ecd"
    layout = load_layout("ecd")
    assert layout.register("I050") is not None and "I" in layout.blocos
    (tmp_path / "cache").mkdir()
    summary = open_sped_file(path, tmp_path / "cache")
    assert summary.sped == "ecd" and summary.total_linhas == 10


# ---------------------------------------------------------------- atualização (sem rede)
def test_version_keys_understand_each_portal_label() -> None:
    key = guias_update.version_key
    assert key("efd_icms_ipi", "3.2.4") > key("efd_icms_ipi", "3.2.10"[:5])
    assert key("ecd", "Leiaute 9 (maio/2026)") > key("ecd", "Leiaute 9 (janeiro 2026)")
    assert key("ecf", "Leiaute 12 (23/07/2026)") > key("ecf", "Leiaute 12 (20/05/2026)")
    assert key("ecf", "Leiaute 13 (01/01/2027)") > key("ecf", "Leiaute 12 (23/07/2026)")


def test_only_the_official_portal_over_https_is_accepted() -> None:
    for url in ("http://www.gov.br/x", "https://evil.example/x", "file:///c:/x.pdf"):
        with pytest.raises(ValueError):
            guias_update._check_url(url)
    guias_update._check_url("https://www.gov.br/sped/x.pdf")


def _fake_portal(monkeypatch: pytest.MonkeyPatch, titulos: list[str]) -> None:
    def fake_fetch(url: str) -> dict[str, Any]:
        return {
            "items": [
                {"@type": "File", "title": t, "@id": f"https://www.gov.br/sped/pt-br/doc{i}.pdf"}
                for i, t in enumerate(titulos)
            ]
        }

    monkeypatch.setattr(guias_update, "fetch_json", fake_fetch)


def test_latest_document_is_the_highest_version(monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_portal(
        monkeypatch,
        [
            "Guia Prático da EFD ICMS IPI 3.2.3.pdf",
            "Guia Prático EFD - Versão 3.2.5.pdf",
            "Nota Técnica 2026.001 v1.0.pdf",
        ],
    )
    docs = guias_update.latest_documents("efd_icms_ipi")
    assert docs[0].versao == "3.2.5"
    assert docs[0].url == "https://www.gov.br/sped/pt-br/doc1.pdf/@@download/file"
    status = {s["sped"]: s for s in guias_update.check_updates()}
    assert status["efd_icms_ipi"]["atualizar"] is True


def _fake_download(url: str, target: Path, progress: Any) -> None:
    target.write_bytes(b"%PDF-1.7 fake")
    progress(10, 10)


def test_update_job_saves_catalog_apart_and_restore_returns_to_bundled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _fake_portal(monkeypatch, ["Manual da EFD-Reinf versão 2.1.3.pdf"])
    monkeypatch.setattr(guias_update, "download_pdf", _fake_download)
    atual = json.loads(load_guia("efd_reinf").model_dump_json(exclude={"origem"}))

    def fake_extract(pdf: Any, sped: str, versao: str, **kw: Any) -> dict[str, Any]:
        kw["progress"](1, 1)
        return {**atual, "versao_guia": versao, "url_fonte": kw["url"]}

    monkeypatch.setattr(guias_update, "extract", fake_extract)
    job = guias_update.start_update(["efd_reinf"], run_async=False)
    assert job.terminado and job.concluidos == ["efd_reinf"] and job.progresso == 100
    guia = load_guia("efd_reinf")
    assert guia.origem == "atualizado" and guia.versao_guia == "2.1.3"
    assert (guias.guias_atualizados_dir() / "efd_reinf.json").is_file()
    assert guias_update.restore_bundled("efd_reinf") is True
    assert load_guia("efd_reinf").origem == "embutido"


def test_update_refuses_a_document_that_extracts_too_little(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _fake_portal(monkeypatch, ["Manual da EFD-Reinf versão 2.1.3.pdf"])
    monkeypatch.setattr(guias_update, "download_pdf", _fake_download)
    atual = json.loads(load_guia("efd_reinf").model_dump_json(exclude={"origem"}))
    monkeypatch.setattr(
        guias_update,
        "extract",
        lambda *a, **k: {**atual, "registros": atual["registros"][:2]},
    )
    job = guias_update.start_update(["efd_reinf"], run_async=False)
    assert job.etapa == "erro" and "recusada" in job.erros["efd_reinf"]
    assert load_guia("efd_reinf").origem == "embutido"


def test_update_api(monkeypatch: pytest.MonkeyPatch) -> None:
    client = make_client()
    item = {
        "sped": "ecd",
        "nome": "ECD",
        "documento": "Manual de Orientação do Leiaute da ECD",
        "versao_atual": "9.00",
        "origem": "embutido",
        "versao_disponivel": None,
        "atualizar": False,
        "erro": None,
    }
    monkeypatch.setattr(guias_update, "check_updates", lambda: [item])
    monkeypatch.setattr("app.api.guias_routes.check_updates", guias_update.check_updates)
    assert client.get("/api/guias/atualizacoes").json()[0]["sped"] == "ecd"
    assert client.post("/api/guias/atualizacoes", json={"speds": ["xyz"]}).status_code == 400
    assert client.get("/api/guias/atualizacoes/naoexiste").status_code == 404
    assert client.delete("/api/guias/ecd/atualizacao").json() == {"restaurado": False}
