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


def test_api_datalake_publish_and_shared_queries(tmp_path: Path, monkeypatch: object) -> None:
    runs_dir = tmp_path / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    lake_dir = tmp_path / "empresa_lake"
    monkeypatch.setattr(routes, "RUNS_DIR", runs_dir)  # type: ignore[attr-defined]
    from app.engine import executor

    monkeypatch.setattr(executor, "ensure_runs_dir", lambda _=None: runs_dir)  # type: ignore[attr-defined]

    client = TestClient(create_app())
    default_graph = client.get("/api/flows/default").json()
    run_res = client.post("/api/flows/run", json={"graph": default_graph})
    assert run_res.status_code == 200
    run_data = run_res.json()
    run_id = run_data["run_id"]

    # Valida que o Dossiê traz oportunidades de Materiais Intermediários sem jargões técnicos
    assert "Materiais Intermediários" in run_data["dossier"]["html"]
    assert "OPP_MATERIAIS_INTERMEDIARIOS_ICMS" not in run_data["dossier"]["html"]
    assert "Zero caixa-preta" not in run_data["dossier"]["html"]
    assert "Zero IA" not in run_data["dossier"]["html"]
    assert "LC nº 87/1996" in run_data["dossier"]["markdown"]

    # Publica tabela de cálculo ICMS no Data Lake compartilhável
    pub_res = client.post(
        "/api/lake/tables/publish",
        json={
            "run_id": run_id,
            "node_id": "regra_icms_aliquotas",
            "kind": "approved",
            "table_name": "vendas_icms_revisadas",
            "empresa_ref": "Empresa Exemplo Ltda",
            "descricao": "Itens de venda revisados no mês",
            "lake_dir": str(lake_dir),
        },
    )
    assert pub_res.status_code == 200
    assert pub_res.json()["row_count"] == 4

    # Salva consulta SQL compartilhável no mesmo Data Lake
    save_q = client.post(
        "/api/lake/queries",
        json={
            "titulo": "Resumo ICMS por CFOP",
            "descricao": "Totaliza base e diferença de ICMS por CFOP",
            "autor": "Auditoria Fiscal",
            "empresa_ref": "Empresa Exemplo Ltda",
            "sql": (
                "SELECT cfop, COUNT(*) AS qtd, ROUND(SUM(diferenca_icms), 2) AS dif_icms "
                "FROM vendas_icms_revisadas GROUP BY cfop ORDER BY cfop"
            ),
            "tags": ["icms", "cfop"],
            "lake_dir": str(lake_dir),
        },
    )
    assert save_q.status_code == 200
    saved_q_id = save_q.json()["query_id"]

    # Outro usuário apontando para o mesmo lake_dir vê a tabela e a query salva
    catalog = client.get("/api/lake/catalog", params={"lake_dir": str(lake_dir)})
    assert catalog.status_code == 200
    assert len(catalog.json()["tables"]) == 1
    assert len(catalog.json()["queries"]) == 1
    assert catalog.json()["queries"][0]["query_id"] == saved_q_id

    # Executa a query compartilhada sobre o Parquet
    exec_q = client.post(
        "/api/lake/queries/run",
        json={
            "sql": catalog.json()["queries"][0]["sql"],
            "lake_dir": str(lake_dir),
        },
    )
    assert exec_q.status_code == 200
    assert exec_q.json()["row_count"] == 2

    # Bloqueia instrução SQL destrutiva
    bad_q = client.post(
        "/api/lake/queries/run",
        json={"sql": "DROP TABLE vendas_icms_revisadas", "lake_dir": str(lake_dir)},
    )
    assert bad_q.status_code == 400


def test_api_detect_profile_and_extra_nodes(tmp_path: Path, monkeypatch: object) -> None:
    runs_dir = tmp_path / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(routes, "RUNS_DIR", runs_dir)  # type: ignore[attr-defined]
    from app.engine import executor

    monkeypatch.setattr(executor, "ensure_runs_dir", lambda _=None: runs_dir)  # type: ignore[attr-defined]

    client = TestClient(create_app())

    detect_res = client.post("/api/profile/detect", json={"source_dir": "fixtures/nfe"})
    assert detect_res.status_code == 200
    detected = detect_res.json()
    assert detected["profile"]["uf_sede"] == "SP"
    assert "opera_interestadual" in detected["profile"]["caracteristicas"]

    # Testa as novas caixas: group_aggregate, sql_transform e export_csv
    graph = {
        "graph_id": "extra_nodes_test",
        "name": "Fluxo com Agrupar, SQL e CSV",
        "nodes": [
            {
                "id": "ing",
                "type": "ingest_nfe_xml",
                "label": "Ingestão",
                "config": {"source_dir": "fixtures/nfe"},
            },
            {
                "id": "grp",
                "type": "group_aggregate",
                "label": "Agrupar por CFOP",
                "config": {"group_by": ["cfop"]},
            },
            {
                "id": "sql1",
                "type": "sql_transform",
                "label": "SQL Ordenado",
                "config": {"sql": "SELECT cfop, qtd_registros FROM input ORDER BY cfop"},
            },
            {
                "id": "csv1",
                "type": "export_csv",
                "label": "CSV Final",
                "config": {"filename": "resumo.csv", "delimiter": ";"},
            },
        ],
        "edges": [
            {"id": "e1", "source": "ing", "target": "grp"},
            {"id": "e2", "source": "grp", "target": "sql1"},
            {"id": "e3", "source": "sql1", "target": "csv1"},
        ],
    }

    run_res = client.post("/api/flows/run", json={"graph": graph})
    assert run_res.status_code == 200
    run_id = run_res.json()["run_id"]
    assert run_res.json()["nodes"]["grp"]["approved_count"] == 3
    assert run_res.json()["nodes"]["sql1"]["approved_count"] == 3

    csv_res = client.get(f"/api/runs/{run_id}/nodes/csv1/export-csv")
    assert csv_res.status_code == 200
    assert "cfop;qtd_registros" in csv_res.text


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
