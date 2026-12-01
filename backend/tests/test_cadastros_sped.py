"""Cadastros SPED consolidados (0.3.1, Spec 0018).

Só SPEDs fictícios (gerados por scripts/gerar_exemplo_cadastros.py).
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app.api import cadastros_routes
from app.engine.cadastros import BaseCadastros, arquivos_da_pasta, ler_bloco0
from tests.conftest import make_client

EXEMPLO = Path(__file__).parent / "fixtures" / "sped" / "cadastros"
MATRIZ = "12345678000195"


@pytest.fixture
def base(tmp_path: Path) -> BaseCadastros:
    b = BaseCadastros(tmp_path / "base")
    b.adicionar(arquivos_da_pasta(EXEMPLO))
    return b


def test_le_so_o_bloco_0_e_identifica_a_escrituracao() -> None:
    icms = ler_bloco0(EXEMPLO / "efd_icms_ipi_matriz_202603.txt")
    assert (icms.tipo, icms.competencia, icms.cnpj) == ("efd_icms_ipi", "2026-03", MATRIZ)
    assert len(icms.linhas["0200"]) == 4 and icms.linhas["0205"][0]["COD_ITEM"] == "P003"
    contrib = ler_bloco0(EXEMPLO / "efd_contribuicoes_202601.txt")
    # Na Contribuições, participantes e produtos ficam abaixo de cada estabelecimento (0140)
    assert {r["_ESTAB"] for r in contrib.linhas["0200"]} == {MATRIZ, "12345678000276"}


def test_nao_sped_e_recusado(tmp_path: Path) -> None:
    falso = tmp_path / "planilha.txt"
    falso.write_text("nome;valor\n", encoding="utf-8")
    res = BaseCadastros(tmp_path / "b").adicionar([falso])
    assert res.adicionados == [] and "não parece um arquivo SPED" in res.erros[0][1]


def test_consolida_competencias_e_mostra_a_falta(base: BaseCadastros) -> None:
    r = base.resumo()
    assert r["competencias"] == ["2026-01", "2026-02", "2026-03"]
    assert r["contagens"] == {"estabelecimentos": 2, "participantes": 8, "produtos": 8}
    filial = [c["competencia"] for c in r["cobertura"] if c["cnpj"] == "12345678000276"]
    assert filial == ["2026-01", "2026-03"]  # fevereiro faltando


def test_mudancas_e_divergencia_entre_escrituracoes(base: BaseCadastros) -> None:
    itens = base.mudancas(entidade="produtos", cnpj_estab=MATRIZ)["itens"]
    vistos = {
        (m["chave"], m["campo"], m["valor_anterior"], m["valor_novo"], m["natureza"]) for m in itens
    }
    assert (f"{MATRIZ}|P002", "cod_ncm", "48191000", "48192000", "mudanca") in vistos
    assert (f"{MATRIZ}|P003", "tipo_item", "04", "00", "mudanca") in vistos
    assert (f"{MATRIZ}|P004", "cod_ncm", "73269090", "73269000", "divergencia") in vistos
    # Campo que a Contribuições não tem (CEST) não vira divergência nem mudança
    assert not any(m["campo"] == "cest" for m in base.mudancas()["itens"])


def test_lista_a_versao_mais_recente_com_mudancas_primeiro(base: BaseCadastros) -> None:
    pagina = base.listar("produtos", cnpj_estab=MATRIZ)
    assert pagina["total"] == 4
    primeiro = pagina["itens"][0]
    assert primeiro["mudanca_fiscal"] and primeiro["n_mudancas"] >= 1
    p002 = next(i for i in pagina["itens"] if i["cod_item"] == "P002")
    assert (p002["cod_ncm"], p002["primeira"], p002["ultima"]) == ("48192000", "2026-01", "2026-03")
    assert base.listar("produtos", busca="papelao")["total"] == 2
    assert base.listar("produtos", tipo_item="00")["total"] == 2


def test_historico_e_0205(base: BaseCadastros) -> None:
    h = base.historico("produtos", f"{MATRIZ}|P003")
    competencias = [v["competencia"] for v in h["versoes"] if v["tipo"] == "efd_icms_ipi"]
    assert competencias == ["2026-01", "2026-02", "2026-03"]
    assert h["alteracoes_0205"][0]["descr_ant_item"] == "PARAFUSO M6 ZINCADO"
    with pytest.raises(KeyError):
        base.historico("produtos", "nao|existe")


def test_cpf_mascarado_salvo_pedido(base: BaseCadastros) -> None:
    pf = base.listar("participantes", busca="pessoa fisica")["itens"][0]
    assert pf["cpf"] == "***.456.789-**"
    revelado = base.listar("participantes", busca="pessoa fisica", revelar=True)["itens"][0]
    assert revelado["cpf"] == "12345678909"
    assert "12345678909" not in base.exportar_csv("participantes")


def test_repetido_nao_entra_e_ordem_nao_muda(tmp_path: Path, base: BaseCadastros) -> None:
    assert base.adicionar(arquivos_da_pasta(EXEMPLO)).adicionados == []
    outra = BaseCadastros(tmp_path / "outra")
    outra.adicionar(reversed(arquivos_da_pasta(EXEMPLO)))
    assert outra.mudancas()["itens"] == base.mudancas()["itens"]
    assert outra.listar("produtos")["itens"] == base.listar("produtos")["itens"]


def test_retificadora_substitui_a_original(tmp_path: Path) -> None:
    pasta = tmp_path / "speds"
    pasta.mkdir()
    original = EXEMPLO / "efd_icms_ipi_matriz_202601.txt"
    shutil.copy(original, pasta / "orig.txt")
    texto = original.read_bytes().decode("latin-1")
    retif = texto.replace("|0000|019|0|", "|0000|019|1|", 1)
    retif = retif.replace("CHAPA DE ACO 2MM", "CHAPA DE ACO 3MM")
    (pasta / "retif.txt").write_bytes(retif.encode("latin-1"))
    b = BaseCadastros(tmp_path / "b")
    b.adicionar(arquivos_da_pasta(pasta))
    p001 = next(i for i in b.listar("produtos")["itens"] if i["cod_item"] == "P001")
    assert p001["descr_item"] == "CHAPA DE ACO 3MM"
    vigentes = {a["nome"]: a["vigente"] for a in b.resumo()["arquivos"]}
    assert vigentes == {"orig.txt": False, "retif.txt": True}


def test_api_exemplo_lista_historico_csv_e_limpar(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cadastros_routes, "_base", lambda: BaseCadastros(tmp_path / "api"))
    client = make_client()
    res = client.post("/api/cadastros/arquivos", json={"exemplo": True}).json()
    assert len(res["adicionados"]) == 6 and res["resumo"]["mudancas_fiscais"] == 4
    assert res["resumo"]["rotulos"]["cod_ncm"] == "NCM"
    pagina = client.get("/api/cadastros/produtos", params={"so_mudancas": True}).json()
    assert pagina["total"] == 6
    chave = pagina["itens"][0]["_chave"]
    hist = client.get("/api/cadastros/produtos/historico", params={"chave": chave}).json()
    assert hist["mudancas"]
    mud = client.get("/api/cadastros/mudancas", params={"natureza": "divergencia"}).json()
    assert mud["total"] == 2
    csv = client.get("/api/cadastros/produtos/csv")
    assert csv.status_code == 200 and "cod_ncm" in csv.text and csv.text.startswith("﻿")
    assert client.get("/api/cadastros/notas").status_code == 422
    sha = res["resumo"]["arquivos"][0]["sha"]
    assert client.delete(f"/api/cadastros/arquivos/{sha}").status_code == 200
    assert client.delete("/api/cadastros").json()["arquivos"] == []


def test_api_upload_e_apagado_depois_de_lido(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cadastros_routes, "_base", lambda: BaseCadastros(tmp_path / "api"))
    client = make_client()
    arquivo = EXEMPLO / "efd_icms_ipi_matriz_202601.txt"
    up = client.post(
        "/api/uploads/sped", files={"file": (arquivo.name, arquivo.read_bytes(), "text/plain")}
    ).json()
    res = client.post("/api/cadastros/arquivos", json={"fontes": [up["source_path"]]}).json()
    assert res["adicionados"] == [arquivo.name]
    enviado = cadastros_routes.UPLOADS_DIR / up["source_path"].removeprefix("uploads/")
    assert not enviado.exists()


def test_consultas_e_gravacoes_em_paralelo_nao_se_atrapalham(tmp_path: Path) -> None:
    """As rotas rodam em paralelo: ler e esvaziar a base ao mesmo tempo não pode falhar."""
    from concurrent.futures import ThreadPoolExecutor

    pasta = tmp_path / "base"
    BaseCadastros(pasta).adicionar(arquivos_da_pasta(EXEMPLO))

    def tarefa(i: int) -> object:
        b = BaseCadastros(pasta)
        if i % 5 == 4:
            b.limpar()
            return b.adicionar(arquivos_da_pasta(EXEMPLO))
        return b.listar("produtos")

    with ThreadPoolExecutor(max_workers=8) as ex:
        resultados = list(ex.map(tarefa, range(20)))
    assert len(resultados) == 20


def test_envia_para_o_data_lake_com_rota_e_consultas_prontas(
    tmp_path: Path, base: BaseCadastros
) -> None:
    """0.3.4: tabelas Parquet com rota (arquivos SPED e SHA-256), CPF mascarado, consultas SQL."""
    import polars as pl

    from app.engine.cadastros_lake import exportar_para_lake
    from app.engine.datalake import execute_lake_sql, list_lake_catalog, read_table_route

    lake = str(tmp_path / "lake")
    res = exportar_para_lake(base, lake)
    nomes = {t.table_name: t.row_count for t in res.tabelas}
    assert nomes == {
        "cadastros_produtos": 8,
        "cadastros_participantes": 8,
        "cadastros_estabelecimentos": 2,
        "cadastros_produtos_por_competencia": 28,
        "cadastros_participantes_por_competencia": 24,
        "cadastros_mudancas": 8,
    }
    tabelas = Path(lake) / "tables"
    for nome in ("cadastros_participantes", "cadastros_participantes_por_competencia"):
        cpfs = set(pl.read_parquet(tabelas / f"{nome}.parquet")["cpf"].to_list())
        assert "12345678909" not in cpfs and "***.456.789-**" in cpfs
    rota = read_table_route("cadastros_produtos", lake)
    assert len(rota.origens) == 6 and all(len(o.sha256) == 64 for o in rota.origens)
    assert [p.titulo for p in rota.passos][:2] == ["Leitura do bloco 0", "Consolidação"]
    # Consultas prontas no catálogo e rodando no SQL do Lake
    catalogo = list_lake_catalog(lake)
    assert {q.query_id for q in catalogo.queries} >= {"cadastros_ncm_alterado"}
    ncm = execute_lake_sql(sql=res.consultas[0].sql, lake_dir=lake, limit=50)
    assert ncm.row_count == 2


def test_lake_deterministico_e_substitui_a_foto(tmp_path: Path, base: BaseCadastros) -> None:
    import polars as pl

    from app.engine.cadastros_lake import exportar_para_lake

    lake = str(tmp_path / "lake")
    exportar_para_lake(base, lake)
    antes = pl.read_parquet(Path(lake) / "tables" / "cadastros_produtos.parquet")
    exportar_para_lake(base, lake)
    depois = pl.read_parquet(Path(lake) / "tables" / "cadastros_produtos.parquet")
    assert antes.equals(depois)


def test_api_envia_para_o_lake_e_recusa_base_vazia(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cadastros_routes, "_base", lambda: BaseCadastros(tmp_path / "api"))
    client = make_client()
    vazio = client.post("/api/cadastros/lake", json={"lake_dir": str(tmp_path / "lake")})
    assert vazio.status_code == 400 and "vazia" in vazio.json()["detail"]
    client.post("/api/cadastros/arquivos", json={"exemplo": True})
    res = client.post("/api/cadastros/lake", json={"lake_dir": str(tmp_path / "lake")}).json()
    assert len(res["tabelas"]) == 6 and len(res["consultas"]) == 5
