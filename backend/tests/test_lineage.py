"""Testes de "De onde veio?" e do funil de motivos de exclusão (Spec 0003, H4/H5)."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.api import routes
from app.engine import executor
from tests.conftest import make_client


@pytest.fixture()
def run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[object, str]:
    monkeypatch.setattr(routes, "RUNS_DIR", tmp_path)
    monkeypatch.setattr(executor, "ensure_runs_dir", lambda _=None: tmp_path)
    client = make_client()
    graph = client.get("/api/flows/default").json()
    run_id = client.post("/api/flows/run", json={"graph": graph}).json()["run_id"]
    return client, run_id


def _key_of(client: object, run_id: str, status: str) -> dict[str, object]:
    rows = client.get(  # type: ignore[attr-defined]
        f"/api/runs/{run_id}/nodes/ingestao_nfe/records?limit=50"
    ).json()["rows"]
    row = next(r for r in rows if r["status_nfe"] == status)
    return {"chave_nfe": row["chave_nfe"], "n_item": row["n_item"]}


def test_cancelled_note_stops_at_filter_with_reason(run: tuple[object, str]) -> None:
    client, run_id = run
    key = _key_of(client, run_id, "CANCELADA")
    body = client.get(f"/api/runs/{run_id}/lineage", params=key).json()  # type: ignore[attr-defined]
    statuses = [(p["node_id"], p["status"]) for p in body["passos"]]
    assert statuses == [
        ("ingestao_nfe", "seguiu"),
        ("filtro_vendas_autorizadas", "separado"),
        ("regra_icms_aliquotas", "nao_chegou"),
        ("dossie_auditoria", "nao_chegou"),
        ("tabela_tratada", "nao_chegou"),
    ]
    assert "cancelada" in body["passos"][1]["motivo"].lower()
    assert body["origem"]["arquivo"].endswith(".xml")


def test_authorized_item_carries_rule_details(run: tuple[object, str]) -> None:
    client, run_id = run
    key = _key_of(client, run_id, "AUTORIZADA")
    body = client.get(f"/api/runs/{run_id}/lineage", params=key).json()  # type: ignore[attr-defined]
    rule = next(p for p in body["passos"] if p["node_id"] == "regra_icms_aliquotas")
    assert rule["status"] == "seguiu"
    assert rule["detalhes"]["situacao_fiscal"] in {
        "CONFORME", "DIVERGENTE_A_MAIOR", "DIVERGENTE_A_MENOR"
    }
    assert isinstance(rule["detalhes"]["valor_esperado"], float)


def test_lineage_requires_a_complete_key(run: tuple[object, str]) -> None:
    client, run_id = run
    res = client.get(f"/api/runs/{run_id}/lineage", params={"chave_nfe": "x"})  # type: ignore[attr-defined]
    assert res.status_code == 400


def test_exclusion_reasons_feed_the_funnel(run: tuple[object, str]) -> None:
    client, run_id = run
    reasons = client.get(  # type: ignore[attr-defined]
        f"/api/runs/{run_id}/nodes/filtro_vendas_autorizadas/exclusion-reasons"
    ).json()
    assert sum(r["quantidade"] for r in reasons) == 2
    assert {r["regra_id"] for r in reasons} == {"FILTER_FILTRO_VENDAS_AUTORIZADAS"}
