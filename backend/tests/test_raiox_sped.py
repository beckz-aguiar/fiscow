"""Raio-X com TXT do SPED e conciliação XML × SPED (Spec 0019). Só arquivos fictícios."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app.engine.raiox.conciliacao import conciliar
from app.engine.raiox.fluxo import analisar_lote, montar_fluxo_raiox
from app.engine.raiox.lote import conteudo_do_lote
from tests.conftest import make_client

FIX = Path(__file__).parent / "fixtures"
SPED_JAN = FIX / "sped" / "efd_icms_ipi_exemplo.txt"
CONTRIB = FIX / "sped" / "efd_contribuicoes_exemplo.txt"
EXEMPLO = FIX / "raiox"
EMPRESA = "12345678000195"


@pytest.fixture
def ambiente(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    import app.api.routes as routes
    import app.engine.raiox.fluxo as fluxo
    from app.engine import executor

    runs = tmp_path / "runs"
    runs.mkdir()
    monkeypatch.setattr(routes, "RUNS_DIR", runs)
    monkeypatch.setattr(executor, "ensure_runs_dir", lambda _=None: runs)
    monkeypatch.setattr(fluxo, "USER_DATA_ROOT", tmp_path / "dados")
    return tmp_path


def _dois_meses(pasta: Path) -> Path:
    """O SPED de exemplo (jan) e uma cópia como fevereiro: as linhas se repetem de propósito."""
    pasta.mkdir()
    shutil.copy(SPED_JAN, pasta / "jan.txt")
    texto = SPED_JAN.read_bytes().decode("latin-1")
    fev = texto.replace("|01012026|31012026|", "|01022026|28022026|", 1)
    (pasta / "fev.txt").write_bytes(fev.encode("latin-1"))
    return pasta


def test_lote_reconhece_xml_sped_e_ignora_o_resto(tmp_path: Path) -> None:
    lote = tmp_path / "lote"
    shutil.copytree(EXEMPLO, lote)
    shutil.copy(CONTRIB, lote / "contrib.txt")
    (lote / "anotacoes.txt").write_text("não sou SPED", encoding="utf-8")
    c = conteudo_do_lote(lote)
    assert c.xmls == 5
    assert [(s.tipo, s.competencia) for s in c.speds] == [
        ("efd_contribuicoes", "2026-01"),
        ("efd_icms_ipi", "2026-03"),
    ]
    assert c.speds[0].cod_inc_trib == "1"
    assert [i.arquivo for i in c.ignorados] == ["anotacoes.txt"]
    assert "não é um arquivo SPED" in c.ignorados[0].motivo


def test_so_sped_empresa_do_0000_regime_do_0110_e_fluxo(tmp_path: Path) -> None:
    lote = _dois_meses(tmp_path / "lote")
    shutil.copy(CONTRIB, lote / "contrib.txt")
    a = analisar_lote(lote, tmp_path)
    assert (a.fonte, a.empresa_sugerida, a.regime_sugerido) == ("sped", EMPRESA, "nao_cumulativo")
    assert "0110" in a.motivo_regime and a.perguntas == ["regime"]  # sugestão só vale escolhida
    assert a.notas > 0 and a.itens > 0
    g = montar_fluxo_raiox(str(lote), EMPRESA, "nao_cumulativo")
    tipos = {n.id: n.type for n in g.nodes}
    # Uma entrada por arquivo da EFD ICMS/IPI (a Contribuições fica fora do gráfico)
    assert tipos == {
        "sped_1": "ingest_sped",
        "sped_2": "ingest_sped",
        "itens": "union",
        "icms": "legal_rule_apply",
        "pis": "legal_rule_apply",
        "cofins": "legal_rule_apply",
    }


def test_so_sped_liga_cada_conferencia_ao_item_do_arquivo_certo(ambiente: Path) -> None:
    lote = _dois_meses(ambiente / "lote")
    client = make_client()
    res = client.post(
        "/api/raiox", json={"source_dir": str(lote), "cnpj": EMPRESA, "regime": "nao_cumulativo"}
    )
    assert res.status_code == 200, res.text
    run_id = res.json()["run"]["run_id"]
    sankey = client.get(f"/api/runs/{run_id}/dinheiro").json()
    icms = next(n for n in sankey["nos"] if n["id"] == "t:icms")
    conforme = next(n for n in sankey["nos"] if n["id"] == "s:conforme")
    # Os dois arquivos são iguais: todo o ICMS conferido (nada "sem regra" por ligação errada)
    assert icms["valor"] == conforme["valor"]
    # Só SPED: não há conciliação
    assert client.get(f"/api/runs/{run_id}/conciliacao").status_code == 404


def test_conciliacao_do_exemplo_mostra_cada_situacao() -> None:
    r = conciliar(EXEMPLO, EMPRESA)
    por_numero = {n: s for n, s in r.notas.select("numero_nf", "situacao").iter_rows()}
    assert por_numero == {
        1001: "confere",
        1002: "valores_diferentes",
        1003: "so_no_xml",
        1004: "so_no_sped",
        1005: "situacao_diferente",
    }
    nf1002 = r.notas.filter(r.notas["numero_nf"] == 1002).row(0, named=True)
    assert nf1002["campos_diferentes"] == "ICMS" and nf1002["itens_diferentes"] == 1
    itens = {
        n: (s, c)
        for n, s, c in r.itens.select("n_item", "situacao", "campos_diferentes").iter_rows()
    }
    assert itens == {1: ("confere", ""), 2: ("valores_diferentes", "ICMS")}
    assert r.meta["periodos"]["efd_icms_ipi"] == {"inicio": "2026-03-01", "fim": "2026-03-31"}
    assert len(r.meta["arquivos"][0]["sha256"]) == 64


def test_conciliacao_fora_do_periodo_nao_vira_so_no_xml(tmp_path: Path) -> None:
    lote = tmp_path / "lote"
    shutil.copytree(EXEMPLO, lote)
    texto = (lote / "efd_icms_ipi_202603.txt").read_bytes().decode("latin-1")
    # Escrituração de abril: as notas de março ficam fora do período
    abril = texto.replace("|01032026|31032026|", "|01042026|30042026|", 1)
    (lote / "efd_icms_ipi_202603.txt").write_bytes(abril.encode("latin-1"))
    r = conciliar(lote, EMPRESA)
    assert "so_no_xml" not in r.notas["situacao"].to_list()
    assert r.meta["fora_do_periodo"]["efd_icms_ipi"] == 1  # a NF 1003, que não está no SPED


def test_conciliacao_deterministica(tmp_path: Path) -> None:
    a, b = conciliar(EXEMPLO, EMPRESA), conciliar(EXEMPLO, EMPRESA)
    assert a.notas.equals(b.notas) and a.itens.equals(b.itens) and a.meta == b.meta


def test_api_xml_e_sped_juntos_concilia_e_guarda_na_execucao(ambiente: Path) -> None:
    client = make_client()
    analise = client.post("/api/raiox/analisar", json={"source_dir": str(EXEMPLO)}).json()
    assert analise["fonte"] == "xml" and analise["conciliacao"] is True
    assert analise["empresa_sugerida"] == EMPRESA and "empresa" not in analise["perguntas"]
    assert analise["motivo_empresa"] == "É a empresa dos arquivos SPED enviados."
    res = client.post(
        "/api/raiox", json={"source_dir": str(EXEMPLO), "cnpj": EMPRESA, "regime": "nao_cumulativo"}
    )
    assert res.status_code == 200, res.text
    run_id = res.json()["run"]["run_id"]
    c = client.get(f"/api/runs/{run_id}/conciliacao").json()
    assert c["contagens"]["efd_icms_ipi"] == {
        "confere": 1,
        "situacao_diferente": 1,
        "so_no_sped": 1,
        "so_no_xml": 1,
        "valores_diferentes": 1,
    }
    nf = next(n for n in c["notas"] if n["numero_nf"] == 1002)
    icms = next(x for x in nf["comparacao"] if x["campo"] == "ICMS")
    assert (icms["xml"], icms["sped"], icms["igual"]) == ("215.00", "200.00", False)
    itens = client.get(
        f"/api/runs/{run_id}/conciliacao/itens", params={"chave": nf["chave_nfe"]}
    ).json()
    assert [i["situacao"] for i in itens] == ["confere", "valores_diferentes"]
    # O gráfico continua vindo das notas
    assert client.get(f"/api/runs/{run_id}/dinheiro").status_code == 200


def test_upload_aceita_xml_e_txt_juntos(ambiente: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import app.api.routes as routes

    monkeypatch.setattr(routes, "ensure_uploads_dir", lambda: ambiente / "uploads")
    (ambiente / "uploads").mkdir()
    client = make_client()
    arquivos = [
        ("files", (p.name, p.read_bytes(), "application/octet-stream"))
        for p in sorted(EXEMPLO.iterdir())
    ]
    res = client.post("/api/uploads/nfe", files=arquivos)
    assert res.status_code == 200, res.text
    assert "efd_icms_ipi_202603.txt" in res.json()["files"] and res.json()["files_count"] == 6


def test_registros_de_cada_leiaute_para_a_caixinha() -> None:
    """0.3.3: a lista da caixinha vem do leiaute da escrituração (o mesmo que a leitura usa)."""
    client = make_client()
    icms = {r["codigo"] for r in client.get("/api/sped/layouts/efd_icms_ipi/registros").json()}
    contrib = {
        r["codigo"] for r in client.get("/api/sped/layouts/efd_contribuicoes/registros").json()
    }
    assert {"C170", "E110", "H010"} <= icms and not {"M200", "A100"} & icms
    assert {"C170", "M200", "A100", "F100"} <= contrib and not {"E110", "H010"} & contrib
    assert client.get("/api/sped/layouts/ecd/registros").status_code == 422


def test_etapas_do_raiox_sped_ja_dizem_a_escrituracao(tmp_path: Path) -> None:
    lote = _dois_meses(tmp_path / "lote")
    g = montar_fluxo_raiox(str(lote), EMPRESA, "nao_cumulativo")
    sped_1 = next(n for n in g.nodes if n.id == "sped_1")
    assert sped_1.config["sped_kind"] == "efd_icms_ipi"
    assert (sped_1.config["competencia"], sped_1.config["cnpj"]) == ("01/2026", EMPRESA)


def test_porque_a_mais_e_a_menos_explica_a_conta(ambiente: Path) -> None:
    """0.3.8: o Sankey diz por que o imposto ficou a mais ou a menos (alíquota, base e valores)."""
    client = make_client()
    res = client.post(
        "/api/raiox",
        json={"source_dir": str(FIX / "nfe"), "cnpj": EMPRESA, "regime": "nao_cumulativo"},
    )
    run_id = res.json()["run"]["run_id"]
    mais = client.get(f"/api/runs/{run_id}/dinheiro/porque", params={"no": "s:a_mais"}).json()
    assert len(mais) == 1 and mais[0]["situacao"] == "a_mais"
    assert "A nota usou 20% sobre a base de R$ 2.000,00; a regra manda 18%." in mais[0]["frase"]
    assert mais[0]["dispositivo_legal"].startswith("RICMS/SP")
    assert mais[0]["regra_pack_id"] and mais[0]["regra_id"]
    menos = client.get(f"/api/runs/{run_id}/dinheiro/porque", params={"no": "s:a_menos"}).json()
    assert "R$ 25,00 a menos" in menos[0]["frase"] and "a regra manda 12%" in menos[0]["frase"]
    # Sem diferença, não há o que explicar
    assert (
        client.get(f"/api/runs/{run_id}/dinheiro/porque", params={"no": "s:conforme"}).json() == []
    )
