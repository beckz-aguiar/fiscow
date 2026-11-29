"""Regressão LGPD: "Apagar dados desta análise" remove execução e lotes enviados (H5)."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.api import routes
from app.engine import executor
from tests.conftest import make_client

FIXTURE = (
    Path(__file__).resolve().parents[1] / "fixtures" / "nfe" / "nfe_001_venda_interna_valida.xml"
)


def test_delete_run_removes_database_and_upload_batch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runs_dir = tmp_path / "runs"
    uploads_dir = tmp_path / "uploads"
    runs_dir.mkdir()
    uploads_dir.mkdir()
    monkeypatch.setattr(routes, "RUNS_DIR", runs_dir)
    monkeypatch.setattr(routes, "UPLOADS_DIR", uploads_dir)
    monkeypatch.setattr(routes, "ensure_uploads_dir", lambda: uploads_dir)
    monkeypatch.setattr(executor, "ensure_runs_dir", lambda _=None: runs_dir)
    monkeypatch.setattr("app.config.UPLOADS_DIR", uploads_dir)

    client = make_client()
    upload = client.post(
        "/api/uploads/nfe",
        files=[("files", (FIXTURE.name, FIXTURE.read_bytes(), "text/xml"))],
    ).json()
    batch_dir = uploads_dir / upload["batch_id"]
    assert batch_dir.is_dir()

    graph = client.get("/api/flows/default").json()
    graph["nodes"][0]["config"]["source_dir"] = upload["source_dir"]
    run = client.post("/api/flows/run", json={"graph": graph}).json()
    run_id = run["run_id"]
    assert (runs_dir / f"{run_id}.duckdb").is_file()

    res = client.delete(f"/api/runs/{run_id}")
    assert res.status_code == 200
    assert res.json() == {"runs_removed": 1, "upload_batches_removed": 1}
    assert not (runs_dir / f"{run_id}.duckdb").exists()
    assert not batch_dir.exists()

    assert client.delete(f"/api/runs/{run_id}").status_code == 404
    # Tentativa de path traversal nunca apaga nada (rota não casa ou id é recusado)
    assert client.delete("/api/runs/..%2F..%2Fx").status_code in {400, 404, 405}
    assert client.delete("/api/runs/run.x").status_code == 400
