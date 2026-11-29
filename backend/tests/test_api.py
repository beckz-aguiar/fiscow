"""Testes ponta a ponta dos endpoints REST da API local do Fiscow."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.api import routes
from app.main import create_app


def test_api_end_to_end_flow(tmp_path: Path, monkeypatch: object) -> None:
    monkeypatch.setattr(routes, "RUNS_DIR", tmp_path)  # type: ignore[attr-defined]
    from app.engine import executor

    monkeypatch.setattr(executor, "ensure_runs_dir", lambda _=None: tmp_path)  # type: ignore[attr-defined]

    client = TestClient(create_app())

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    brand_res = client.get("/api/brand/default")
    assert brand_res.status_code == 200
    assert brand_res.json()["appName"] == "Fiscow"

    logo_full = client.get("/api/brand/assets/full")
    assert logo_full.status_code == 200
    assert logo_full.headers["content-type"].startswith("image/")

    logo_compact = client.get("/api/brand/assets/compact")
    assert logo_compact.status_code == 200

    packs_res = client.get("/api/rules-packs")
    assert packs_res.status_code == 200
    assert any(p["pack_id"] == "exemplo_revisao_icms" for p in packs_res.json())

    flow_res = client.get("/api/flows/default")
    assert flow_res.status_code == 200
    default_graph = flow_res.json()

    run_res = client.post("/api/flows/run", json={"graph": default_graph})
    assert run_res.status_code == 200
    run_data = run_res.json()
    run_id = run_data["run_id"]
    assert run_data["dossier"] is not None

    approved_res = client.get(
        f"/api/runs/{run_id}/nodes/regra_icms_aliquotas/records",
        params={"kind": "approved", "limit": 20, "offset": 0},
    )
    assert approved_res.status_code == 200
    assert approved_res.json()["total"] == 4

    excluded_res = client.get(
        f"/api/runs/{run_id}/nodes/filtro_vendas_autorizadas/records",
        params={"kind": "excluded", "limit": 20, "offset": 0},
    )
    assert excluded_res.status_code == 200
    assert excluded_res.json()["total"] == 2

    recompiled_res = client.post(
        f"/api/runs/{run_id}/dossier",
        json={
            "brand_theme": {
                "appName": "Escritório Demo",
                "subtitle": "Revisão Fiscal",
                "logoFullUrl": "/api/brand/assets/full",
                "logoCompactUrl": "/api/brand/assets/compact",
                "logoAlt": "Logo Demo",
                "presetId": "custom",
                "brand": {
                    "primary": "#224466",
                    "secondary": "#112233",
                    "accent": "#336699",
                    "surface": "#FFFFFF",
                    "background": "#F8FAFC",
                    "textPrimary": "#0F172A",
                    "textMuted": "#475569",
                    "border": "#CBD5E1",
                },
                "status": {
                    "approved": "#157347",
                    "approvedBg": "#E8F7EF",
                    "excluded": "#B42318",
                    "excludedBg": "#FEECEB",
                    "warning": "#9A5B00",
                    "warningBg": "#FFF4DE",
                },
            }
        },
    )
    assert recompiled_res.status_code == 200
    assert "Escritório Demo" in recompiled_res.json()["html"]
    assert "--brand-primary: #224466;" in recompiled_res.json()["html"]


def test_api_upload_and_inspect_sources(tmp_path: Path, monkeypatch: object) -> None:
    monkeypatch.setattr(routes, "ensure_uploads_dir", lambda _=None: tmp_path)  # type: ignore[attr-defined]
    from app import config as cfg_mod

    monkeypatch.setattr(cfg_mod, "UPLOADS_DIR", tmp_path)  # type: ignore[attr-defined]

    client = TestClient(create_app())

    inspect_default = client.get("/api/sources/inspect", params={"source_dir": "fixtures/nfe"})
    assert inspect_default.status_code == 200
    assert inspect_default.json()["exists"] is True
    assert inspect_default.json()["xml_count"] == 5

    sample_xml = (
        Path(__file__).resolve().parent
        / "fixtures"
        / "nfe"
        / "nfe_001_venda_interna_valida.xml"
    ).read_bytes()

    upload_res = client.post(
        "/api/uploads/nfe",
        files=[("files", ("minha_nota.xml", sample_xml, "application/xml"))],
    )
    assert upload_res.status_code == 200
    body = upload_res.json()
    assert body["files_count"] == 1
    assert body["source_dir"].startswith("uploads/")

    inspect_uploaded = client.get("/api/sources/inspect", params={"source_dir": body["source_dir"]})
    assert inspect_uploaded.status_code == 200
    assert inspect_uploaded.json()["xml_count"] == 1


def test_api_rejects_cyclic_graph() -> None:
    client = TestClient(create_app())
    bad_graph = {
        "graph_id": "bad",
        "name": "Ciclo",
        "nodes": [
            {"id": "n1", "type": "ingest_nfe_xml", "label": "N1"},
            {"id": "n2", "type": "audit_filter", "label": "N2"},
        ],
        "edges": [
            {"id": "e1", "source": "n1", "target": "n2"},
            {"id": "e2", "source": "n2", "target": "n1"},
        ],
    }
    res = client.post("/api/flows/run", json={"graph": bad_graph})
    assert res.status_code == 400
    assert "Ciclo" in res.json()["detail"]
