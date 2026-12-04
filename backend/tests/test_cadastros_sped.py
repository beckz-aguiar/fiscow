"""Cadastros SPED consolidados (0.3.1, Spec 0018).

Só SPEDs fictícios (gerados por scripts/gerar_exemplo_cadastros.py).
"""

from __future__ import annotations

import shutil
from pathlib import Path

import polars as pl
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


# ---- 0.3.8: registros consolidados numa tabela única ---------------------------------------- #

ORIGINAL_0126 = EXEMPLO / "efd_icms_ipi_matriz_202601.txt"
CONTRIB_0126 = EXEMPLO / "efd_contribuicoes_202601.txt"


def _campos(arquivo: Path, registro: str) -> list[list[str]]:
    texto = arquivo.read_text(encoding="latin-1")
    return [
        ln.strip().strip("|").split("|")
        for ln in texto.splitlines()
        if ln.startswith(f"|{registro}|")
    ]


def _valor(txt: str) -> float:
    return float(txt.replace(".", "").replace(",", ".") or 0)


def _arquivo_com(tmp_path: Path, nome: str, extras: list[str], retificadora: bool = False) -> Path:
    """O SPED de janeiro da matriz com linhas a mais no bloco C (antes do C990)."""
    texto = ORIGINAL_0126.read_text(encoding="latin-1")
    if retificadora:
        texto = texto.replace("|0000|019|0|", "|0000|019|1|", 1)
    linhas = texto.splitlines()
    fim = next(i for i, ln in enumerate(linhas) if ln.startswith("|C990|"))
    linhas[fim:fim] = extras
    destino = tmp_path / nome
    destino.write_text("\r\n".join(linhas) + "\r\n", encoding="latin-1")
    return destino


def test_lista_os_registros_que_os_arquivos_tem(base: BaseCadastros) -> None:
    res = base.resumo()
    disp = {d["registro"]: d for d in res["registros_disponiveis"]}
    assert {"0000", "0150", "0200", "C100", "C170", "C190"} <= set(disp)
    # Abertura, encerramento e bloco 9 não têm o que consolidar
    assert not {"0001", "0990", "C001", "C990", "9900", "9999"} & set(disp)
    assert disp["C170"]["linhas"] == 12 and disp["C170"]["arquivos"] == 5
    assert disp["C170"]["escrituracoes"] == ["EFD ICMS/IPI", "EFD-Contribuições"]
    assert disp["C190"]["escrituracoes"] == ["EFD ICMS/IPI"] and disp["C170"]["nome"]
    assert res["arquivos_sem_registros"] == 0 and res["consolidacao"] is None


def test_consolida_numa_tabela_unica_sem_alterar_os_valores(base: BaseCadastros) -> None:
    info = base.consolidar(["c190", "C170"])
    assert info is not None and info["registros"] == ["C170", "C190"]
    df = base.tabela_consolidada()
    assert df["Base"].unique(maintain_order=True).to_list() == ["C170", "C190"]
    for coluna in (
        "Base",
        "CNPJ",
        "Ano",
        "Mes",
        "Periodo",
        "Entrada_Saida",
        "CFOP",
        "VL_ITEM",
        "C170F_VL_ITEM",
        "C100F_DT_DOC",
        "0150F_NOME",
        "0200F_COD_NCM",
        "C190F_VL_OPR",
    ):
        assert coluna in df.columns, coluna
    icms = [a for a in arquivos_da_pasta(EXEMPLO) if a.name.startswith("efd_icms_ipi")]
    # Mesmos totais dos arquivos: só somados dentro de cada grupo
    c170 = df.filter(pl.col("Base") == "C170")
    total_itens = sum(_valor(c[6]) for a in icms for c in _campos(a, "C170"))
    assert float(c170["C170F_VL_ITEM"].sum()) == float(c170["VL_ITEM"].sum()) == total_itens
    total_opr = sum(_valor(c[4]) for a in icms for c in _campos(a, "C190"))
    assert float(df.filter(pl.col("Base") == "C190")["VL_ITEM"].sum()) == total_opr
    # Valor do cabeçalho (C100) só na 1ª linha de cada documento: o total bate com as notas
    total_docs = sum(_valor(c[11]) for a in icms for c in _campos(a, "C100"))
    assert float(c170["C100F_VL_DOC"].sum()) == total_docs
    nota = c170.filter(pl.col("C100F_NUM_DOC") == "000001011")
    assert nota["C100F_VL_DOC"].cast(pl.Float64).to_list() == [1900.0, 0.0]
    # Mesma nota nas duas escriturações: fica a da EFD ICMS/IPI
    assert set(df["Escrituracao"].to_list()) == {"EFD ICMS/IPI"}
    bases = {b["registro"]: b for b in info["bases"]}
    assert bases["C170"]["duplicadas"] == 4 and bases["C170"]["linhas_origem"] == 8
    assert (c170["Entrada_Saida"] == "Entrada").sum() == 2
    entrada = c170.filter(pl.col("COD_PART") == "F001").row(0, named=True)
    assert entrada["NOME"] == "FORNECEDOR DE ACO FICTICIO SA" and entrada["DESCR_ITEM"]
    assert (entrada["Municipio_Origem"], entrada["Municipio_Destino"]) == ("3304557", "3550308")


def test_agrupa_como_a_consulta_e_mascara_cpf(tmp_path: Path) -> None:
    b = BaseCadastros(tmp_path / "b")
    extras = [
        # Outra nota para o mesmo cliente, no mesmo dia, com o mesmo item, CFOP, CST e alíquota
        "|C100|1|0|C001|55|00|001|000001013|35260112345678000195550010000010131000010132|06012026|06012026|500,00|0|0,00|0,00|500,00|9|0,00|0,00|0,00|500,00|90,00|0,00|0,00|0,00|0,00|0,00|0,00|0,00|",
        "|C170|1|P004|SUPORTE METALICO|5,00000|UN|500,00|0,00|0|000|5102||500,00|18,00|90,00|0,00|0,00|0,00|0|||0,00|0,00|0,00|01|500,00|1,6500|||8,25|01|500,00|7,6000|||38,00||0,00|",  # noqa: E501
        # Venda a pessoa física (CPF)
        "|C100|1|0|C003|55|00|001|000001014|35260112345678000195550010000010141000010148|08012026|08012026|100,00|0|0,00|0,00|100,00|9|0,00|0,00|0,00|100,00|18,00|0,00|0,00|0,00|0,00|0,00|0,00|0,00|",
        "|C170|1|P003|PARAFUSO SEXTAVADO M6|50,00000|UN|100,00|0,00|0|000|5102||100,00|18,00|18,00|0,00|0,00|0,00|0|||0,00|0,00|0,00|01|100,00|1,6500|||1,65|01|100,00|7,6000|||7,60||0,00|",  # noqa: E501
    ]
    b.adicionar([_arquivo_com(tmp_path, "jan.txt", extras)])
    b.consolidar(["C170"])
    df = b.tabela_consolidada()
    assert df.height == 4  # 5 itens: 2 da mesma combinação viram 1
    junto = df.filter(pl.col("Linhas_Origem") == 2).row(0, named=True)
    assert float(junto["VL_ITEM"]) == 2000.0 and float(junto["C170F_QTD"]) == 15.0
    # O grupo junta duas notas: o número fica vazio e o valor de cada nota entra uma vez
    assert junto["C100F_NUM_DOC"] is None and float(junto["C100F_VL_DOC"]) == 2400.0
    pf = df.filter(pl.col("COD_PART") == "C003").row(0, named=True)
    assert pf["0150F_CPF"] == "***.456.789-**"
    assert (
        b.tabela_consolidada(revelar=True).filter(pl.col("COD_PART") == "C003")["0150F_CPF"][0]
        == "12345678909"
    )
    # Determinístico: refazer dá a mesma tabela
    b.consolidar(["C170"])
    assert b.tabela_consolidada().equals(df)


def test_documento_so_na_contribuicoes_entra_e_a_tabela_acompanha_os_arquivos(
    tmp_path: Path,
) -> None:
    b = BaseCadastros(tmp_path / "b")
    b.adicionar([CONTRIB_0126])
    b.consolidar(["C170"])
    df = b.tabela_consolidada()
    assert set(df["Escrituracao"]) == {"EFD-Contribuições"} and int(df["Linhas_Origem"].sum()) == 4
    assert set(df["CNPJ"]) == {MATRIZ, "12345678000276"}  # o estabelecimento vem do C010
    # Chegaram as EFD ICMS/IPI de janeiro: a tabela é refeita e as notas ficam só uma vez
    b.adicionar([ORIGINAL_0126, EXEMPLO / "efd_icms_ipi_filial_rj_202601.txt"])
    info = b.consolidacao()
    assert info is not None and info["duplicadas"] == 4
    df = b.tabela_consolidada()
    assert set(df["Escrituracao"]) == {"EFD ICMS/IPI"} and int(df["Linhas_Origem"].sum()) == 4


def test_retificadora_remocao_e_limpeza(tmp_path: Path) -> None:
    b = BaseCadastros(tmp_path / "b")
    b.adicionar([ORIGINAL_0126])
    b.consolidar(["C170"])
    assert b.tabela_consolidada().height == 3
    texto = ORIGINAL_0126.read_text(encoding="latin-1").replace("|0000|019|0|", "|0000|019|1|", 1)
    retif = tmp_path / "retificadora.txt"
    retif.write_text(
        "\r\n".join(ln for ln in texto.splitlines() if "|C170|2|P003|" not in ln) + "\r\n",
        encoding="latin-1",
    )
    b.adicionar([retif])
    assert b.tabela_consolidada().height == 2  # só a retificadora vale
    sha = next(a["sha"] for a in b.arquivos() if a["nome"] == "retificadora.txt")
    b.remover(sha)
    assert b.tabela_consolidada().height == 3
    assert b.consolidar([]) is None and b.tabela_consolidada().height == 0
    b.consolidar(["C170"])
    b.limpar()
    assert b.consolidacao() is None and b.resumo()["registros_disponiveis"] == []
    with pytest.raises(KeyError):
        b.listar_consolidado()


def test_arquivo_de_versao_anterior_tem_as_linhas_lidas_ao_reenviar(tmp_path: Path) -> None:
    import duckdb

    b = BaseCadastros(tmp_path / "b")
    arquivos = arquivos_da_pasta(EXEMPLO)
    b.adicionar(arquivos)
    with duckdb.connect(str(b.path)) as conn:  # como uma base da 0.3.7
        conn.execute("DELETE FROM linhas")
        conn.execute("DELETE FROM linhas_lidas")
    assert b.resumo()["arquivos_sem_registros"] == 6
    res = b.adicionar(arquivos)
    assert len(res.atualizados) == 6 and res.adicionados == []
    assert b.resumo()["arquivos_sem_registros"] == 0
    assert len(b.adicionar(arquivos).repetidos) == 6


def test_registro_invalido_ou_ausente_e_recusado(base: BaseCadastros) -> None:
    with pytest.raises(ValueError, match="não é um código"):
        base.consolidar(["C17"])
    with pytest.raises(ValueError, match="não é um código"):
        base.consolidar(["C170; DROP"])
    with pytest.raises(ValueError, match="D190"):
        base.consolidar(["C170", "D190"])


def test_api_registros_consolidados_lista_csv_e_lake(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cadastros_routes, "_base", lambda: BaseCadastros(tmp_path / "api"))
    client = make_client()
    assert client.get("/api/cadastros/consolidado").status_code == 404
    corpo = client.post("/api/cadastros/arquivos", json={"exemplo": True}).json()
    assert "C170" in {d["registro"] for d in corpo["resumo"]["registros_disponiveis"]}
    info = client.post("/api/cadastros/consolidar", json={"registros": ["C170", "C190"]}).json()
    assert info["registros"] == ["C170", "C190"] and info["linhas"] == 14
    pagina = client.get("/api/cadastros/consolidado", params={"limit": 2}).json()
    assert pagina["total"] == 14 and len(pagina["itens"]) == 2
    titulos = {c["nome"]: c["titulo"] for c in pagina["colunas"]}
    assert titulos["Base"].startswith("Base") and "(C170)" in titulos["C170F_VL_ITEM"]
    so_c190 = client.get("/api/cadastros/consolidado", params={"base": "C190"}).json()
    assert so_c190["total"] == 6 and {i["Base"] for i in so_c190["itens"]} == {"C190"}
    busca = client.get("/api/cadastros/consolidado", params={"busca": "parafuso"}).json()
    assert busca["total"] == 2
    csv = client.get("/api/cadastros/consolidado/csv")
    assert csv.status_code == 200 and "C170F_VL_ITEM" in csv.text and "1500,00" in csv.text
    assert client.post("/api/cadastros/consolidar", json={"registros": ["XX"]}).status_code == 400
    assert client.get("/api/cadastros/consolidado", params={"base": "x"}).status_code == 422
    assert client.get("/api/cadastros").json()["consolidacao"]["linhas"] == 14
    lake = tmp_path / "lake"
    envio = client.post("/api/cadastros/lake", json={"lake_dir": str(lake)}).json()
    assert "cadastros_registros_consolidados" in {t["table_name"] for t in envio["tabelas"]}
    df = pl.read_parquet(lake / "tables" / "cadastros_registros_consolidados.parquet")
    assert df.height == 14 and "C100F_DT_DOC" in df.columns
    assert client.post("/api/cadastros/consolidar", json={"registros": []}).json() is None
