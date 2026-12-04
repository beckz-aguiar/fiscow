# ruff: noqa: E501 - módulo de textos (descrições e SQL das consultas prontas)
"""Cadastros SPED no Data Lake (0.3.4, Spec 0021).

Publica a base consolidada de cadastros como tabelas Parquet do Data Lake, cada uma com a rota de
tratamento (os arquivos SPED de origem, com o SHA-256, e o que foi feito com eles), e grava
consultas SQL prontas. Assim os cadastros podem ser consultados e cruzados no SQL do Data Lake (por
exemplo, com as tabelas tratadas das notas) e compartilhados com a equipe.

* CPF sempre mascarado: o Lake pode ser uma pasta compartilhada.
* Determinístico: mesma base, mesmas tabelas (linhas em ordem estável).
* As tabelas são substituídas a cada envio (o Lake guarda a foto mais recente da base).
* Registros consolidados (0.3.8): a tabela única com os registros escolhidos (C170, C190, D190...)
  vai como ``cadastros_registros_consolidados``, pronta para o Power BI.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import polars as pl

from app.config import resolve_lake_dir
from app.domain.models import LakeTableInfo, SavedQuery
from app.domain.privacy import mask_cpf
from app.engine.cadastros import CAMPOS_FISCAIS, ROTULOS, TIPO_ITEM, TIPO_SPED, BaseCadastros
from app.engine.datalake import publish_dataframe_to_lake, save_shared_query
from app.engine.route import RotaOrigem, RotaPasso, RotaTratamento

PREFIXO = "cadastros_"

#: Tabela do Lake → (descrição, entidade de origem ou None para as mudanças)
TABELAS: dict[str, tuple[str, str | None]] = {
    "cadastros_produtos": ("Produtos: versão mais recente de cada cadastro, com competências e mudanças", "produtos"),
    "cadastros_participantes": ("Participantes: versão mais recente, com competências e mudanças (CPF mascarado)", "participantes"),
    "cadastros_estabelecimentos": ("Estabelecimentos: versão mais recente de cada CNPJ", "estabelecimentos"),
    "cadastros_produtos_por_competencia": ("Produtos competência a competência, por escrituração", "produtos"),
    "cadastros_participantes_por_competencia": ("Participantes competência a competência (CPF mascarado)", "participantes"),
    "cadastros_mudancas": ("Mudanças entre competências e divergências entre EFD ICMS/IPI e EFD-Contribuições", None),
}  # fmt: skip

#: Consultas prontas gravadas no Lake junto com as tabelas
CONSULTAS: tuple[tuple[str, str, str, str], ...] = (
    (
        "cadastros_ncm_alterado",
        "Produtos que mudaram de NCM",
        "Cada troca de NCM de um produto entre competências, com o antes e o depois. Mudança de NCM "
        "pode mudar alíquota, benefício e substituição tributária.",
        "SELECT estabelecimento, codigo, descricao, competencia_anterior, valor_anterior AS ncm_anterior, "
        "competencia, valor_novo AS ncm_novo FROM cadastros_mudancas "
        "WHERE entidade = 'produtos' AND campo = 'cod_ncm' AND natureza = 'mudanca' "
        "ORDER BY competencia, estabelecimento, codigo",
    ),
    (
        "cadastros_mudancas_fiscais_por_mes",
        "Mudanças fiscais por competência",
        "Quantas mudanças que pesam no imposto (NCM, tipo do item, CEST, alíquota, documento, IE...) "
        "aconteceram em cada competência, por campo.",
        "SELECT competencia, entidade, campo_descricao, count(*) AS mudancas FROM cadastros_mudancas "
        "WHERE fiscal AND natureza = 'mudanca' GROUP BY competencia, entidade, campo_descricao "
        "ORDER BY competencia, mudancas DESC",
    ),
    (
        "cadastros_divergencias_escrituracoes",
        "Divergências entre EFD ICMS/IPI e EFD-Contribuições",
        "O mesmo cadastro, na mesma competência, diferente nas duas escriturações. O Fisco cruza as "
        "duas; a diferença costuma precisar de explicação.",
        "SELECT competencia, estabelecimento, entidade, codigo, descricao, campo_descricao, "
        "valor_anterior AS na_efd_icms_ipi, valor_novo AS na_efd_contribuicoes FROM cadastros_mudancas "
        "WHERE natureza = 'divergencia' ORDER BY competencia, estabelecimento, codigo",
    ),
    (
        "cadastros_produtos_sem_ncm_valido",
        "Produtos sem NCM válido",
        "Produtos (exceto serviços, tipo 09) sem NCM ou com NCM que não tem 8 dígitos na versão mais "
        "recente do cadastro.",
        "SELECT estabelecimento, cod_item, descr_item, cod_ncm, tipo_item, tipo_item_descricao, ultima "
        "FROM cadastros_produtos WHERE coalesce(tipo_item, '') <> '09' "
        "AND (cod_ncm IS NULL OR NOT regexp_full_match(cod_ncm, '[0-9]{8}')) "
        "ORDER BY estabelecimento, cod_item",
    ),
    (
        "cadastros_produtos_por_tipo",
        "Produtos por tipo do item e estabelecimento",
        "Quantos produtos de cada tipo (revenda, matéria-prima, uso e consumo...) cada "
        "estabelecimento tem. O tipo do item muda o direito a crédito.",
        "SELECT estabelecimento, tipo_item, tipo_item_descricao, count(*) AS produtos "
        "FROM cadastros_produtos GROUP BY estabelecimento, tipo_item, tipo_item_descricao "
        "ORDER BY estabelecimento, produtos DESC",
    ),
)


CONSOLIDADA = "cadastros_registros_consolidados"


def _descricao(tabela: str, consolidacao: dict[str, Any] | None) -> str:
    if tabela in TABELAS:
        return TABELAS[tabela][0]
    if tabela == CONSOLIDADA and consolidacao:
        return (
            f"Registros {', '.join(consolidacao['registros'])} numa tabela única (coluna Base), "
            "agrupados e sem valores duplicados"
        )
    return tabela


@dataclass
class ExportacaoLake:
    lake_dir: str
    tabelas: list[LakeTableInfo]
    consultas: list[SavedQuery]


def _texto_lista(df: pl.DataFrame, col: str) -> pl.DataFrame:
    if col in df.columns and isinstance(df.schema[col], pl.List):
        return df.with_columns(pl.col(col).list.join(", "))
    return df


def _mascarar_mudancas(df: pl.DataFrame) -> pl.DataFrame:
    """CPF que mudou: o antes e o depois também saem mascarados."""
    if df.height == 0:
        return df
    linhas = []
    for r in df.to_dicts():
        if r.get("campo") == "cpf":
            r["valor_anterior"] = mask_cpf(r.get("valor_anterior"))
            r["valor_novo"] = mask_cpf(r.get("valor_novo"))
        linhas.append(r)
    return pl.DataFrame(linhas, schema=df.schema)


def montar_tabelas(base: BaseCadastros) -> dict[str, pl.DataFrame]:
    """As tabelas do Lake a partir da base (sem gravar nada)."""
    saida: dict[str, pl.DataFrame] = {}
    for nome, (_desc, entidade) in TABELAS.items():
        if entidade is None:
            continue
        if nome.endswith("_por_competencia"):
            # O CPF sai cru daqui e é mascarado uma vez, na gravação do Lake
            df = base.por_competencia(entidade, revelar=True)
        else:
            itens = base.listar(entidade, limit=10_000_000, revelar=True)["itens"]
            df = pl.DataFrame(itens) if itens else pl.DataFrame()
            # Na versão mais recente, "competencia" repetiria "ultima"
            df = _texto_lista(df.drop("_chave", "competencia", strict=False), "tipos")
        if df.height and "cnpj_estab" in df.columns:
            df = df.rename({"cnpj_estab": "estabelecimento"})
        if df.height and "tipo" in df.columns:
            df = df.with_columns(
                pl.col("tipo")
                .replace_strict(TIPO_SPED, default=pl.col("tipo"))
                .alias("escrituracao")
            ).drop("tipo")
        if df.height and "tipo_item" in df.columns:
            df = df.with_columns(
                pl.col("tipo_item")
                .replace_strict(TIPO_ITEM, default=None, return_dtype=pl.String)
                .alias("tipo_item_descricao")
            )
        saida[nome] = df
    mud = pl.DataFrame(base.mudancas(limit=10_000_000, revelar=True)["itens"])
    if mud.height:
        mud = (
            _mascarar_mudancas(mud)
            .with_columns(
                pl.col("chave").str.split("|").list.last().alias("codigo"),
                pl.col("rotulo").alias("descricao"),
                pl.col("campo")
                .replace_strict(ROTULOS, default=pl.col("campo"))
                .alias("campo_descricao"),
                pl.col("campo").is_in(sorted(CAMPOS_FISCAIS)).alias("fiscal"),
                pl.col("tipo")
                .replace_strict(TIPO_SPED, default=pl.col("tipo"))
                .alias("escrituracao"),
            )
            .rename({"cnpj_estab": "estabelecimento"})
            .drop("rotulo", "tipo")
        )
        mud = mud.sort("competencia", "entidade", "chave", "campo", "natureza")
    saida["cadastros_mudancas"] = mud
    # Registros consolidados (0.3.8): CPF de participante já sai mascarado da base
    consolidada = base.tabela_consolidada(revelar=False)
    if consolidada.width:
        saida[CONSOLIDADA] = consolidada
    return saida


def _rota(
    base: BaseCadastros, tabela: str, linhas: int, colunas: list[str], gerada: str
) -> RotaTratamento:
    arquivos = base.arquivos()
    origens = [
        RotaOrigem(
            tipo=TIPO_SPED.get(str(a["tipo"]), str(a["tipo"])),
            referencia=str(a["nome"]),
            sha256=str(a["sha"]),
            detalhes=(
                f"Competência {str(a['competencia'])[5:7]}/{str(a['competencia'])[:4]}, CNPJ {a['cnpj']}"
                + ("" if a["vigente"] else "; substituído por retificadora (não entra nas tabelas)")
            ),
        )
        for a in arquivos
    ]
    vigentes = sum(1 for a in arquivos if a["vigente"])
    consolidacao = base.consolidacao()
    desc = _descricao(tabela, consolidacao)
    leitura = RotaPasso(
        ordem=1,
        node_id="bloco0",
        tipo="cadastros_sped",
        titulo="Leitura do bloco 0",
        o_que_fez="Leu os registros 0000, 0140, 0150, 0190, 0200 e 0205 de cada arquivo SPED, sem alterá-lo.",
        entradas=len(arquivos),
        saidas=len(arquivos),
        excluidos=0,
        duracao_ms=0,
    )
    if tabela == CONSOLIDADA and consolidacao:
        leitura = RotaPasso(
            ordem=1,
            node_id="registros",
            tipo="cadastros_sped",
            titulo=f"Leitura dos registros {', '.join(consolidacao['registros'])}",
            o_que_fez=(
                "Leu as linhas dos registros escolhidos em cada arquivo SPED vigente, com o documento "
                "(registro pai) e os cadastros 0150, 0200 e 0500, sem alterar o arquivo. Tirou "
                f"{consolidacao['duplicadas']} linha(s) da EFD-Contribuições cujo documento já está "
                "na EFD ICMS/IPI e somou os valores por documento, CFOP, CST e alíquota "
                f"({consolidacao['linhas_origem']} linhas do SPED viraram {consolidacao['linhas']}). "
                "Valores do cabeçalho do documento entram só na 1ª linha de cada documento."
            ),
            entradas=consolidacao["linhas_origem"] + consolidacao["duplicadas"],
            saidas=consolidacao["linhas"],
            excluidos=consolidacao["duplicadas"],
            duracao_ms=0,
        )
    passos = [
        leitura,
        RotaPasso(
            ordem=2, node_id="consolidacao", tipo="cadastros_sped", titulo="Consolidação",
            o_que_fez=(
                "Um arquivo por estabelecimento, competência e escrituração: a retificadora vale sobre a "
                "original; arquivo repetido (mesmo SHA-256) entra uma vez."
            ),
            entradas=len(arquivos), saidas=vigentes, excluidos=len(arquivos) - vigentes, duracao_ms=0,
        ),
        RotaPasso(
            ordem=3, node_id=tabela, tipo="cadastros_sped", titulo=desc,
            o_que_fez=f"Montou a tabela {tabela}. CPF mascarado (o Data Lake pode ser compartilhado).",
            entradas=vigentes, saidas=linhas, excluidos=0, duracao_ms=0,
        ),
    ]  # fmt: skip
    return RotaTratamento(
        tabela=tabela,
        fluxo_id="cadastros_sped",
        fluxo_nome="Cadastros SPED consolidados",
        run_id=_id_base(arquivos),
        gerada_em=gerada,
        origens=origens,
        passos=passos,
        linhas=linhas,
        colunas=colunas,
    )


def _id_base(arquivos: list[dict[str, Any]]) -> str:
    """Identifica a "foto" da base pelos arquivos que ela tem (não pela hora do envio)."""
    h = hashlib.sha256("|".join(sorted(str(a["sha"]) for a in arquivos)).encode()).hexdigest()
    return f"cadastros_{h[:12]}"


def exportar_para_lake(base: BaseCadastros, lake_dir: str | None = None) -> ExportacaoLake:
    """Publica as tabelas de cadastros e as consultas prontas no Data Lake."""
    arquivos = base.arquivos()
    if not arquivos:
        raise ValueError(
            "A base de cadastros está vazia: junte arquivos SPED antes de enviar ao Data Lake."
        )
    gerada = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    # Uma empresa = uma raiz de CNPJ; o nome é o da matriz (0001) quando ela está na base
    por_raiz: dict[str, list[dict[str, Any]]] = {}
    for a in arquivos:
        por_raiz.setdefault(str(a["cnpj"])[:8], []).append(a)
    if len(por_raiz) == 1:
        lista = sorted(
            next(iter(por_raiz.values())),
            key=lambda a: (str(a["cnpj"])[8:12] != "0001", str(a["cnpj"])),
        )
        empresa_ref = str(lista[0]["nome_empresa"])
    else:
        empresa_ref = f"{len(por_raiz)} empresas"
    run_id = _id_base(arquivos)
    publicadas: list[LakeTableInfo] = []
    consolidacao = base.consolidacao()
    for nome, df in montar_tabelas(base).items():
        if df.width == 0:
            continue
        publicadas.append(
            publish_dataframe_to_lake(
                df,
                nome,
                run_id=run_id,
                node_id="cadastros_sped",
                empresa_ref=empresa_ref,
                descricao=_descricao(nome, consolidacao),
                lake_dir=lake_dir,
                rota=_rota(base, nome, df.height, df.columns, gerada),
            )
        )
    consultas = [
        save_shared_query(
            titulo=titulo,
            sql=sql,
            query_id=qid,
            descricao=desc,
            autor="Fiscow (Cadastros SPED)",
            empresa_ref=empresa_ref,
            tags=["cadastros-sped"],
            lake_dir=lake_dir,
        )
        for qid, titulo, desc, sql in CONSULTAS
    ]
    return ExportacaoLake(
        lake_dir=str(resolve_lake_dir(lake_dir)), tabelas=publicadas, consultas=consultas
    )
