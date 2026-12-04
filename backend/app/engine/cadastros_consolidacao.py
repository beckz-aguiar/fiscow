"""Registros SPED consolidados numa tabela única (0.3.8, Spec 0023).

Quem junta arquivos nos Cadastros SPED pode, depois de trazê-los, escolher entre os registros que
os arquivos têm (ex.: C170, C190, D190, G110) e consolidá-los **numa única tabela**, pronta para o
Power BI, sem precisar subir vários arquivos. Como a consulta de referência do usuário:

* Uma coluna ``Base`` diz de que registro veio a linha; colunas comuns (CNPJ, Ano, Mes, Periodo,
  Entrada_Saida, CFOP, CST_ICMS, alíquotas e valores VL_*) juntam as bases; os campos de cada
  registro vêm com o prefixo do registro (``C170F_VL_ITEM``, ``C100F_DT_DOC``, ``0150F_NOME``).
* **Agrupada**: soma os valores por documento + CFOP + CST + alíquota (C170, C190, C590, D190, D590
  com as chaves da consulta de referência). Os demais registros agrupam pelas colunas que não são
  valor (linhas iguais viram uma, com os valores somados).
* **Sem duplicar**: valores do cabeçalho do documento (C100, C500, D100, D500...) entram só na 1ª
  linha de cada documento, em cada Base; documento que está na EFD ICMS/IPI e na
  EFD-Contribuições fica só com a linha da EFD ICMS/IPI; a retificadora vale sobre a original; um
  arquivo enviado duas vezes conta uma vez.

Princípios: só leitura, determinístico (mesmos arquivos e escolhas, mesma tabela, mesma ordem) e
sem rede. Os valores não são alterados: só somados dentro de cada grupo.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import polars as pl

from app.domain.sped import SpedLayout
from app.engine.sped_explorer import _expand_fields
from app.parsers.sped_efd import _detect_encoding
from app.parsers.sped_layout import load_layout

REGISTRO_RE = re.compile(r"^[0-9A-Z]{4}$")
#: Quantos registros dá para consolidar de uma vez
MAX_REGISTROS = 200
#: Linhas gravadas por lote na base (limita a memória com arquivos grandes)
LOTE = 200_000

TIPOS = ("efd_icms_ipi", "efd_contribuicoes")
ESCRITURACAO = {"efd_icms_ipi": "EFD ICMS/IPI", "efd_contribuicoes": "EFD-Contribuições"}

LINHAS_SCHEMA: dict[str, Any] = {
    "sha": pl.String(),
    "linha": pl.Int64(),
    "registro": pl.String(),
    "pai": pl.Int64(),
    "estab": pl.String(),
    "raw": pl.String(),
}

#: Chaves que identificam um documento (como na consulta de referência)
DOCUMENTO: dict[str, tuple[str, ...]] = {
    "C100": ("CHV_NFE", "COD_MOD", "SER", "NUM_DOC", "COD_PART", "DT_DOC"),
    "C500": ("CHV_DOCE", "COD_MOD", "SER", "SUB", "NUM_DOC", "COD_PART", "DT_DOC"),
    "D100": ("CHV_CTE", "COD_MOD", "SER", "SUB", "NUM_DOC", "COD_PART", "DT_DOC"),
    "D500": ("COD_MOD", "SER", "SUB", "NUM_DOC", "COD_PART", "DT_DOC"),
}

#: Agrupamento de cada registro, como na consulta de referência ("R." = o registro, "P." = o pai)
_C170 = (
    "P.IND_OPER", "P.COD_SIT", "P.COD_PART", "P.DT_DOC", "P.DT_E_S", "R.NUM_ITEM", "R.COD_ITEM",
    "R.CFOP", "R.CST_ICMS", "R.ALIQ_ICMS", "R.ALIQ_ST", "R.CST_IPI", "R.ALIQ_IPI", "R.COD_CTA",
)  # fmt: skip
AGRUPAMENTO: dict[tuple[str, str], tuple[str, ...]] = {
    ("efd_icms_ipi", "C170"): _C170,
    ("efd_contribuicoes", "C170"): _C170,
    ("efd_icms_ipi", "C190"): (
        "P.IND_OPER", "P.COD_SIT", "P.COD_PART", "P.DT_DOC", "P.DT_E_S",
        "R.CST_ICMS", "R.CFOP", "R.ALIQ_ICMS",
    ),
    ("efd_icms_ipi", "C590"): (
        "P.IND_OPER", "P.COD_SIT", "P.CHV_DOCE", "P.COD_MOD", "P.SER", "P.SUB", "P.NUM_DOC",
        "P.COD_PART", "P.DT_DOC", "R.CST_ICMS", "R.CFOP", "R.ALIQ_ICMS",
    ),
    ("efd_icms_ipi", "D190"): (
        "P.IND_OPER", "P.COD_SIT", "P.COD_PART", "P.COD_CTA", "P.IND_FRT",
        "R.CST_ICMS", "R.CFOP", "R.ALIQ_ICMS",
    ),
    ("efd_icms_ipi", "D590"): (
        "P.IND_OPER", "P.COD_SIT", "P.COD_MOD", "P.SER", "P.SUB", "P.NUM_DOC", "P.COD_PART",
        "P.DT_DOC", "P.DT_A_P", "R.CST_ICMS", "R.CFOP", "R.ALIQ_ICMS",
    ),
    ("efd_icms_ipi", "G110"): (),
}  # fmt: skip

#: Valor comum (VL_*) que, num registro, tem outro nome
VALOR_COMUM_ALIAS: dict[str, dict[str, str]] = {
    "G110": {"VL_ICMS": "ICMS_APROP"},
}

#: Colunas comuns, na ordem da tabela, com título e tipo
COMUNS: tuple[tuple[str, str, str], ...] = (
    ("Base", "Base (registro de origem)", "texto"),
    ("Escrituracao", "Escrituração", "texto"),
    ("CNPJ", "Estabelecimento (CNPJ)", "texto"),
    ("Ano", "Ano", "inteiro"),
    ("Mes", "Mês", "texto"),
    ("Periodo", "Período", "texto"),
    ("Entrada_Saida", "Entrada ou saída", "texto"),
    ("CFOP", "CFOP", "texto"),
    ("CST_ICMS", "CST do ICMS", "texto"),
    ("ALIQ_ICMS", "Alíquota do ICMS", "percentual"),
    ("ALIQ_ST", "Alíquota do ICMS-ST", "percentual"),
    ("ALIQ_IPI", "Alíquota do IPI", "percentual"),
    ("VL_ITEM", "Valor da operação", "dinheiro"),
    ("VL_DESC", "Desconto", "dinheiro"),
    ("VL_BC_ICMS", "Base do ICMS", "dinheiro"),
    ("VL_ICMS", "ICMS", "dinheiro"),
    ("VL_BC_ICMS_ST", "Base do ICMS-ST", "dinheiro"),
    ("VL_ICMS_ST", "ICMS-ST", "dinheiro"),
    ("VL_BC_IPI", "Base do IPI", "dinheiro"),
    ("VL_IPI", "IPI", "dinheiro"),
    ("COD_PART", "Participante (código)", "texto"),
    ("NOME", "Nome", "texto"),
    ("CNPJ_Participante", "CNPJ do participante", "texto"),
    ("COD_ITEM", "Item (código)", "texto"),
    ("DESCR_ITEM", "Descrição do item", "texto"),
    ("COD_CTA", "Conta contábil", "texto"),
    ("NOME_CTA", "Nome da conta", "texto"),
    ("Nacional_Internacional", "Nacional ou internacional", "texto"),
    ("UF_Filial", "UF do estabelecimento", "texto"),
    ("COD_MUN_Filial", "Município do estabelecimento (IBGE)", "texto"),
    ("Municipio_Origem", "Município de origem (IBGE)", "texto"),
    ("Municipio_Destino", "Município de destino (IBGE)", "texto"),
    ("Linhas_Origem", "Linhas do SPED somadas", "inteiro"),
)
_VALORES_COMUNS = [c for c, _, t in COMUNS if t == "dinheiro"]

#: Campos dos cadastros que acompanham cada linha (0150, 0200 e 0500)
CAMPOS_0150 = ("COD_PART", "NOME", "COD_PAIS", "CNPJ", "CPF", "IE", "COD_MUN", "SUFRAMA")
CAMPOS_0200 = ("COD_ITEM", "DESCR_ITEM", "TIPO_ITEM", "COD_NCM", "EX_IPI", "CEST", "UNID_INV")
#: O leiaute do 0500 que o Fiscow traz está incompleto: as posições vêm do Guia Prático
CAMPOS_0500 = ("DT_ALT", "COD_NAT_CC", "IND_CTA", "NIVEL", "COD_CTA", "NOME_CTA")
TITULOS_0500 = {
    "DT_ALT": "Data da alteração",
    "COD_NAT_CC": "Natureza da conta",
    "IND_CTA": "Tipo da conta",
    "NIVEL": "Nível da conta",
    "COD_CTA": "Código da conta",
    "NOME_CTA": "Nome da conta",
}


def selecionavel(registro: str) -> bool:
    """Registros de abertura/encerramento e o bloco 9 não têm o que consolidar."""
    return not (registro.startswith("9") or registro[1:] in ("001", "990"))


def normalizar(registros: Iterable[str]) -> list[str]:
    """Códigos em maiúsculas, sem repetição, em ordem; recusa o que não parece um registro."""
    saida: set[str] = set()
    for r in registros:
        codigo = r.strip().upper()
        if not codigo:
            continue
        if not REGISTRO_RE.match(codigo):
            raise ValueError(f"“{r}” não é um código de registro SPED (ex.: C170).")
        saida.add(codigo)
    if len(saida) > MAX_REGISTROS:
        raise ValueError(f"Escolha até {MAX_REGISTROS} registros de uma vez.")
    return sorted(saida)


def nome_registro(registro: str) -> str:
    for tipo in TIPOS:
        lay = load_layout(tipo).register(registro)
        if lay is not None and lay.nome:
            return lay.nome
    return ""


# --------------------------------------------------------------------------------------------- #
# Leitura do arquivo (na entrada): as linhas ficam na base, com o pai e o estabelecimento
# --------------------------------------------------------------------------------------------- #


def ler_linhas(path: Path, tipo: str, sha: str) -> Iterator[pl.DataFrame]:
    """Linhas do arquivo em lotes: número da linha, registro, linha do pai e estabelecimento.

    O pai é o último registro um nível acima (como o Guia Prático organiza o arquivo); o
    estabelecimento é o CNPJ do 0000 ou, na EFD-Contribuições, o do 0140 / X010 do bloco.
    """
    layout = load_layout(tipo)
    nivel = {r.codigo: r.nivel for r in layout.registros}
    pos_cnpj: dict[str, int] = {}
    for r in layout.registros:
        nomes = [c.nome for c in r.campos]
        if "CNPJ" in nomes and (
            r.codigo == "0140" or (r.codigo[1:] == "010" and r.codigo[0] != "0")
        ):
            pos_cnpj[r.codigo] = 1 + nomes.index("CNPJ")
    lay0 = layout.register("0000")
    cab0 = [c.nome for c in lay0.campos] if lay0 else []
    abertos: dict[int, int] = {}
    estab_arquivo = estab = ""
    lote: dict[str, list[Any]] = {k: [] for k in LINHAS_SCHEMA}

    def soltar() -> pl.DataFrame:
        df = pl.DataFrame(lote, schema=LINHAS_SCHEMA)
        for v in lote.values():
            v.clear()
        return df

    with path.open("r", encoding=_detect_encoding(path), errors="replace", newline="") as fh:
        for n, bruta in enumerate(fh, start=1):
            texto = bruta.rstrip("\r\n").strip()
            if not texto.startswith("|"):
                continue
            fim = texto.find("|", 1)
            reg = texto[1:fim] if fim > 0 else ""
            nv = nivel.get(reg)
            if nv is None:
                continue
            if reg == "0000":
                valores = dict(zip(cab0, texto.strip("|").split("|")[1:], strict=False))
                estab_arquivo = estab = (valores.get("CNPJ") or valores.get("CPF") or "").strip()
            elif nv <= 1:
                estab = estab_arquivo
            elif reg in pos_cnpj:
                partes = texto.strip("|").split("|")
                i = pos_cnpj[reg]
                estab = (
                    partes[i].strip() if i < len(partes) and partes[i].strip() else estab_arquivo
                )
            if selecionavel(reg):
                lote["sha"].append(sha)
                lote["linha"].append(n)
                lote["registro"].append(reg)
                lote["pai"].append(abertos.get(nv - 1) if nv >= 3 else None)
                lote["estab"].append(estab)
                lote["raw"].append(texto)
                if len(lote["linha"]) >= LOTE:
                    yield soltar()
            abertos[nv] = n
            for k in [k for k in abertos if k > nv]:
                del abertos[k]
            if reg == "9999":
                break
    if lote["linha"]:
        yield soltar()


# --------------------------------------------------------------------------------------------- #
# Consolidação
# --------------------------------------------------------------------------------------------- #


def _aditivo(tipo: str, nome: str) -> bool:
    """Valor que se soma (dinheiro e quantidades); alíquotas e indicadores não se somam."""
    if tipo == "dinheiro":
        return True
    return tipo == "decimal" and not nome.startswith(("ALIQ", "IND_", "PERC", "PER_", "FAT_"))


@dataclass
class ResumoBase:
    """O que entrou de um registro na tabela consolidada."""

    registro: str
    linhas_origem: int = 0
    linhas: int = 0
    #: Linhas da EFD-Contribuições deixadas de fora porque o documento já está na EFD ICMS/IPI
    duplicadas: int = 0
    escrituracoes: list[str] = field(default_factory=list)


@dataclass
class _Parte:
    tipo: str
    registro: str
    df: pl.DataFrame
    chaves: list[str]
    somar: list[str]
    #: Valores do cabeçalho do documento (somados só na 1ª linha de cada documento)
    somar_pai: list[str]
    pai: str | None


def _cadastro(linhas: pl.DataFrame, tipo: str, reg: str, campos: tuple[str, ...], chave: str,
              por_estab: bool) -> pl.DataFrame:  # fmt: skip
    """0150/0200/0500 de cada arquivo, um por código (o primeiro do arquivo)."""
    sub = linhas.filter(pl.col("registro") == reg)
    lay = load_layout(tipo).register(reg)
    if reg == "0500" or lay is None:
        exprs = [
            pl.col("raw").str.strip_chars("|").str.split("|").list.get(i, null_on_oob=True)
            .alias(f"{reg}F_{c}")
            for i, c in enumerate(campos, start=1)
        ]  # fmt: skip
        sub = sub.with_columns(exprs)
    else:
        sub = _expand_fields(sub, "raw", lay.campos, prefix=f"{reg}F_", only=set(campos))
    chaves = ["sha", "estab"] if por_estab else ["sha"]
    cols = [*chaves, *[f"{reg}F_{c}" for c in campos if f"{reg}F_{c}" in sub.columns]]
    return (
        sub.sort("sha", "linha")
        .select(cols)
        .unique(subset=[*chaves, f"{reg}F_{chave}"], keep="first", maintain_order=True)
        .with_columns(pl.col(f"{reg}F_{chave}").alias("_k"))
    )


def _parte(
    tipo: str,
    registro: str,
    linhas: pl.DataFrame,
    pais: pl.DataFrame,
    cadastros: dict[str, pl.DataFrame],
) -> list[_Parte]:
    """As linhas de um registro numa escrituração, já com tipos, pai e cadastros (sem agrupar)."""
    layout: SpedLayout = load_layout(tipo)
    lay = layout.register(registro)
    if lay is None or not lay.campos or linhas.height == 0:
        return []
    df = linhas.join(pais, left_on=["sha", "pai"], right_on=["sha", "linha"], how="left")
    df = _expand_fields(df, "raw", lay.campos, prefix=f"{registro}F_")
    proprios = {c.nome: c for c in lay.campos}
    saida: list[_Parte] = []
    codigos_pai = sorted({p for p in df["reg_pai"].drop_nulls().unique().to_list()})
    grupos: list[tuple[str | None, pl.DataFrame]] = [
        (p, df.filter(pl.col("reg_pai") == p)) for p in codigos_pai
    ]
    sem_pai = df.filter(pl.col("reg_pai").is_null())
    if sem_pai.height:
        grupos.append((None, sem_pai))
    for pai, sub in grupos:
        lay_pai = layout.register(pai) if pai else None
        campos_pai = {c.nome: c for c in (lay_pai.campos if lay_pai else [])}
        if lay_pai is not None and campos_pai:
            sub = _expand_fields(sub, "raw_pai", lay_pai.campos, prefix=f"{pai}F_")

        def col(ref: str, pai: str | None = pai, sub: pl.DataFrame = sub) -> str | None:
            origem, nome = ref.split(".", 1)
            c = f"{registro}F_{nome}" if origem == "R" else (f"{pai}F_{nome}" if pai else "")
            return c if c and c in sub.columns else None

        # Cadastros: participante, item e conta (do mesmo arquivo e estabelecimento)
        cod_part = col("R.COD_PART") or col("P.COD_PART")
        if cod_part and "0150" in cadastros:
            sub = sub.join(
                cadastros["0150"], left_on=["sha", "estab", cod_part],
                right_on=["sha", "estab", "_k"], how="left",
            )  # fmt: skip
        cod_item = col("R.COD_ITEM")
        if cod_item and "0200" in cadastros:
            sub = sub.join(
                cadastros["0200"], left_on=["sha", "estab", cod_item],
                right_on=["sha", "estab", "_k"], how="left",
            )  # fmt: skip
        cod_cta = col("R.COD_CTA") or col("P.COD_CTA")
        if cod_cta and "0500" in cadastros:
            sub = sub.join(
                cadastros["0500"], left_on=["sha", cod_cta], right_on=["sha", "_k"],
                how="left",
            )  # fmt: skip

        # Documento: chave para não duplicar entre escriturações e 1ª linha de cada um
        doc_reg = registro if registro in DOCUMENTO else (pai if pai in DOCUMENTO else None)
        if doc_reg:
            partes_doc = [
                pl.col(f"{doc_reg}F_{c}").cast(pl.String).fill_null("")
                for c in DOCUMENTO[doc_reg]
                if f"{doc_reg}F_{c}" in sub.columns
            ]
            sub = sub.with_columns(pl.concat_str(partes_doc, separator="|").alias("_doc"))
        else:
            sub = sub.with_columns(pl.lit(None, dtype=pl.String).alias("_doc"))
        somar_pai: list[str] = []
        if pai and pai != registro:
            somar_pai = [f"{pai}F_{c.nome}" for c in campos_pai.values() if c.tipo == "dinheiro"]
            # 1ª linha de cada documento = a de menor número de linha no arquivo
            primeira = pl.int_range(pl.len()).over(["sha", "pai"]) == 0
            sub = sub.sort("sha", "linha").with_columns(
                pl.when(primeira).then(pl.col(c)).otherwise(None).alias(c) for c in somar_pai
            )

        somar = [f"{registro}F_{c.nome}" for c in proprios.values() if _aditivo(c.tipo, c.nome)]
        esp = AGRUPAMENTO.get((tipo, registro))
        if esp is not None:
            chaves = [c for ref in esp if (c := col(ref))]
        else:
            chaves = [
                f"{registro}F_{c.nome}" for c in proprios.values() if not _aditivo(c.tipo, c.nome)
            ]
            chaves += [f"{pai}F_{c.nome}" for c in campos_pai.values() if c.tipo != "dinheiro"]
        saida.append(_Parte(tipo, registro, sub, chaves, somar, somar_pai, pai))
    return saida


def _agrupar(p: _Parte, competencias: dict[str, tuple[str, str]]) -> pl.DataFrame:
    """Soma os valores dentro de cada grupo e monta as colunas comuns."""
    df = p.df.with_columns(
        pl.col("sha").replace_strict(
            {s: c for s, (c, _) in competencias.items()}, default=None
        ).alias("Periodo"),
        pl.lit(p.registro).alias("Base"),
        pl.lit(ESCRITURACAO[p.tipo]).alias("Escrituracao"),
        pl.col("estab").alias("CNPJ"),
    )  # fmt: skip
    df = df.with_columns(
        pl.col("Periodo").str.slice(0, 4).cast(pl.Int32, strict=False).alias("Ano"),
        pl.col("Periodo").str.slice(5, 2).alias("Mes"),
    ).sort("CNPJ", "Periodo", "sha", "linha")  # ordem estável: estabelecimento, período, arquivo
    fixas = ["Base", "Escrituracao", "CNPJ", "Ano", "Mes", "Periodo"]
    chaves = [*fixas, *[c for c in p.chaves if c not in fixas]]
    ignorar = {"sha", "linha", "pai", "estab", "raw", "raw_pai", "reg_pai", "registro", "_doc"}
    somar = set(p.somar) | set(p.somar_pai)
    outras = [c for c in df.columns if c not in ignorar and c not in somar and c not in chaves]
    # Campo que não é chave nem valor: fica quando é o mesmo no grupo todo; quando o grupo junta
    # valores diferentes (ex.: o número de notas diferentes), fica vazio, para não enganar
    agg = df.group_by(chaves, maintain_order=True).agg(
        *[pl.col(c).sum() for c in [*p.somar, *p.somar_pai]],
        *[
            pl.when(pl.col(c).drop_nulls().n_unique() <= 1)
            .then(pl.col(c).drop_nulls().first())
            .otherwise(None)
            .alias(c)
            for c in outras
        ],
        pl.len().cast(pl.Int64).alias("Linhas_Origem"),
    )
    return _comuns(agg, p.registro, p.pai)


def _comuns(df: pl.DataFrame, registro: str, pai: str | None) -> pl.DataFrame:
    def achar(*nomes: str) -> pl.Expr:
        cols = [n for n in nomes if n in df.columns]
        if not cols:
            return pl.lit(None, dtype=pl.String)
        return pl.coalesce([pl.col(c).cast(pl.String) for c in cols])

    r, pp = f"{registro}F_", f"{pai}F_" if pai else "_sem_pai_"
    alias = VALOR_COMUM_ALIAS.get(registro, {})
    exprs: list[pl.Expr] = []
    for nome in _VALORES_COMUNS:
        candidatos = [r + alias.get(nome, nome)]
        if nome == "VL_ITEM":
            candidatos.append(r + "VL_OPR")
        if nome == "VL_DESC":
            candidatos.append(pp + "VL_DESC")
        cols = [c for c in candidatos if c in df.columns]
        valor = (
            pl.coalesce([pl.col(c).cast(pl.Decimal(38, 2)) for c in cols])
            if cols
            else pl.lit(None, dtype=pl.Decimal(38, 2))
        )
        exprs.append(valor.alias(nome))
    for nome in ("ALIQ_ICMS", "ALIQ_ST", "ALIQ_IPI"):
        exprs.append(
            (pl.col(r + nome) if r + nome in df.columns else pl.lit(None, dtype=pl.Float64))
            .cast(pl.Float64)
            .alias(nome)
        )
    ind_oper = achar(r + "IND_OPER", pp + "IND_OPER")
    entrada_saida = (
        pl.when(ind_oper == "0").then(pl.lit("Entrada"))
        .when(ind_oper == "1").then(pl.lit("Saída"))
        .otherwise(None)
    )  # fmt: skip
    cfop = achar(r + "CFOP")
    nome_proprio = r + "NOME" if registro in ("0000", "0140", "0150") else "_x_"
    exprs += [
        entrada_saida.alias("Entrada_Saida"),
        cfop.alias("CFOP"),
        achar(r + "CST_ICMS").alias("CST_ICMS"),
        achar(r + "COD_PART", pp + "COD_PART").alias("COD_PART"),
        achar("0150F_NOME", nome_proprio).alias("NOME"),
        achar("0150F_CNPJ").alias("CNPJ_Participante"),
        achar(r + "COD_ITEM").alias("COD_ITEM"),
        achar("0200F_DESCR_ITEM").alias("DESCR_ITEM"),
        achar(r + "COD_CTA", pp + "COD_CTA").alias("COD_CTA"),
        achar("0500F_NOME_CTA").alias("NOME_CTA"),
        pl.when(cfop.is_null()).then(None)
        .when(cfop.str.slice(0, 1).is_in(["3", "7"])).then(pl.lit("Internacional"))
        .otherwise(pl.lit("Nacional")).alias("Nacional_Internacional"),
    ]  # fmt: skip
    df = df.with_columns(exprs)
    mun_part = achar("0150F_COD_MUN")
    return df.with_columns(
        pl.when(pl.col("Entrada_Saida") == "Entrada").then(mun_part)
        .when(pl.col("Entrada_Saida") == "Saída").then(pl.col("COD_MUN_Filial"))
        .otherwise(None).alias("Municipio_Origem"),
        pl.when(pl.col("Entrada_Saida") == "Entrada").then(pl.col("COD_MUN_Filial"))
        .when(pl.col("Entrada_Saida") == "Saída").then(mun_part)
        .otherwise(None).alias("Municipio_Destino"),
    )  # fmt: skip


@dataclass
class Consolidado:
    tabela: pl.DataFrame
    bases: list[ResumoBase]


def consolidar(
    registros: list[str],
    linhas_de: Any,
    vigentes: pl.DataFrame,
    filiais: pl.DataFrame,
) -> Consolidado:
    """Monta a tabela única.

    ``linhas_de(tipo, registros)`` devolve as linhas guardadas (só arquivos vigentes) daqueles
    registros naquela escrituração; ``vigentes`` traz sha, tipo e competência de cada arquivo;
    ``filiais`` traz UF e município de cada estabelecimento (sha, estab, uf, cod_mun).
    """
    competencias = {
        str(r["sha"]): (str(r["competencia"]), str(r["tipo"])) for r in vigentes.to_dicts()
    }
    resumo = {r: ResumoBase(r) for r in registros}
    vistos_doc: dict[str, set[str]] = {}
    vistos_linha: dict[str, set[str]] = {}
    tabelas: list[tuple[int, int, pl.DataFrame]] = []
    for tipo in TIPOS:
        linhas = linhas_de(tipo, registros)
        if linhas.height == 0:
            continue
        cadastros = {
            "0150": _cadastro(linhas, tipo, "0150", CAMPOS_0150, "COD_PART", por_estab=True),
            "0200": _cadastro(linhas, tipo, "0200", CAMPOS_0200, "COD_ITEM", por_estab=True),
            "0500": _cadastro(linhas, tipo, "0500", CAMPOS_0500, "COD_CTA", por_estab=False),
        }
        pais = linhas.select(
            "sha", "linha", pl.col("registro").alias("reg_pai"), pl.col("raw").alias("raw_pai")
        )
        filial = filiais.select(
            "sha",
            "estab",
            pl.col("uf").alias("UF_Filial"),
            pl.col("cod_mun").alias("COD_MUN_Filial"),
        )
        for registro in registros:
            proprias = linhas.filter(pl.col("registro") == registro)
            for parte in _parte(tipo, registro, proprias, pais, cadastros):
                df = parte.df.with_columns(
                    pl.concat_str(
                        [pl.col("estab"), pl.col("sha").replace_strict(
                            {s: c for s, (c, _) in competencias.items()}, default="")],
                        separator="|",
                    ).alias("_onde")
                )  # fmt: skip
                chave_doc = pl.concat_str([pl.col("_onde"), pl.col("_doc")], separator="|")
                chave_linha = pl.concat_str([pl.col("_onde"), pl.col("raw")], separator="|")
                if tipo == "efd_icms_ipi":
                    vistos_doc.setdefault(registro, set()).update(
                        df.filter(pl.col("_doc").is_not_null()).select(chave_doc).to_series()
                    )
                    vistos_linha.setdefault(registro, set()).update(
                        df.filter(pl.col("_doc").is_null()).select(chave_linha).to_series()
                    )
                else:
                    docs = list(vistos_doc.get(registro, set()))
                    brutas = list(vistos_linha.get(registro, set()))
                    repetida = (pl.col("_doc").is_not_null() & chave_doc.is_in(docs)) | (
                        pl.col("_doc").is_null() & chave_linha.is_in(brutas)
                    )
                    antes = df.height
                    df = df.filter(~repetida)
                    resumo[registro].duplicadas += antes - df.height
                if df.height == 0:
                    continue
                df = df.drop("_onde").join(filial, on=["sha", "estab"], how="left")
                parte.df = df
                agrupada = _agrupar(parte, competencias)
                resumo[registro].linhas_origem += df.height
                resumo[registro].linhas += agrupada.height
                if ESCRITURACAO[tipo] not in resumo[registro].escrituracoes:
                    resumo[registro].escrituracoes.append(ESCRITURACAO[tipo])
                tabelas.append((registros.index(registro), TIPOS.index(tipo), agrupada))
    if not tabelas:
        return Consolidado(pl.DataFrame(), list(resumo.values()))
    # Uma Base depois da outra (na ordem dos códigos), EFD ICMS/IPI antes da EFD-Contribuições
    tabelas.sort(key=lambda t: (t[0], t[1]))
    junta = pl.concat([t[2] for t in tabelas], how="diagonal_relaxed")
    return Consolidado(junta.select(ordem_colunas(junta.columns)), list(resumo.values()))


def ordem_colunas(colunas: list[str]) -> list[str]:
    """Comuns primeiro; depois os campos de cada registro (na ordem em que apareceram)."""
    comuns = [c for c, _, _ in COMUNS if c in colunas and c != "Linhas_Origem"]
    resto = [c for c in colunas if c not in comuns and c != "Linhas_Origem"]
    fim = ["Linhas_Origem"] if "Linhas_Origem" in colunas else []
    return [*comuns, *resto, *fim]


_PREFIXO_RE = re.compile(r"^([0-9A-Z]{4})F_(.+)$")


def descrever_coluna(nome: str) -> dict[str, str]:
    """Título (do Guia Prático) e tipo de uma coluna da tabela consolidada."""
    for c, titulo, tipo in COMUNS:
        if c == nome:
            return {"nome": nome, "titulo": titulo, "tipo": tipo}
    m = _PREFIXO_RE.match(nome)
    if m:
        reg, campo = m.groups()
        if reg == "0500" and campo in TITULOS_0500:
            return {"nome": nome, "titulo": f"{TITULOS_0500[campo]} (0500)", "tipo": "texto"}
        for tipo_sped in TIPOS:
            lay = load_layout(tipo_sped).register(reg)
            achado = next((x for x in (lay.campos if lay else []) if x.nome == campo), None)
            if achado is not None:
                titulo = f"{achado.titulo or campo} ({reg})"
                return {"nome": nome, "titulo": titulo, "tipo": achado.tipo}
    return {"nome": nome, "titulo": nome, "tipo": "texto"}


def colunas_pessoais(colunas: Iterable[str]) -> list[str]:
    """Colunas com dado pessoal (CPF) segundo o leiaute (ex.: 0150F_CPF)."""
    saida = []
    for nome in colunas:
        m = _PREFIXO_RE.match(nome)
        if not m:
            continue
        reg, campo = m.groups()
        for tipo in TIPOS:
            lay = load_layout(tipo).register(reg)
            if lay is not None and any(c.nome == campo and c.pessoal for c in lay.campos):
                saida.append(nome)
                break
    return saida
