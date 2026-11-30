"""Ferramentas genéricas de preparação de dados do Estúdio (Spec 0009).

Cada ferramenta recebe a tabela que chega das etapas anteriores e devolve a tabela tratada (e, quando
separa registros, a Trilha de Exclusões com o motivo). Tudo é feito com expressões vetorizadas do
Polars: sem laços linha a linha em Python, sem execução de código do usuário e sem regras fiscais.

Para a mesma entrada e a mesma configuração, o resultado é sempre o mesmo (Constituição, Art. I).
"""

from __future__ import annotations

import polars as pl

#: Tipos mostrados ao usuário, nos painéis e nas validações
TIPOS: dict[str, str] = {
    "texto": "Texto",
    "inteiro": "Número inteiro",
    "decimal": "Número decimal",
    "moeda": "Valor em R$ (2 casas)",
    "data": "Data",
    "logico": "Verdadeiro/Falso",
}


def tipo_de(dtype: pl.DataType) -> str:
    """Tipo amigável de uma coluna do Polars."""
    if dtype == pl.Boolean:
        return "logico"
    if isinstance(dtype, pl.Decimal):
        return "moeda" if (dtype.scale or 0) == 2 else "decimal"
    if dtype.is_integer():
        return "inteiro"
    if dtype.is_float():
        return "decimal"
    if dtype in (pl.Date, pl.Datetime) or isinstance(dtype, pl.Datetime):
        return "data"
    return "texto"


def polars_type(tipo: str) -> pl.DataType:
    if tipo == "texto":
        return pl.Utf8()
    if tipo == "inteiro":
        return pl.Int64()
    if tipo == "decimal":
        return pl.Float64()
    if tipo == "moeda":
        return pl.Decimal(18, 2)
    if tipo == "data":
        return pl.Date()
    if tipo == "logico":
        return pl.Boolean()
    raise ValueError(f"Tipo desconhecido: '{tipo}'.")


def cast_checked(df: pl.DataFrame, coluna: str, tipo: str, alvo: str | None = None) -> pl.DataFrame:
    """Converte uma coluna e recusa a conversão se algum valor preenchido não couber no tipo.

    Nada é perdido em silêncio: se "12a" não vira número, a ferramenta para com uma mensagem clara.
    """
    destino = alvo or coluna
    dtype = polars_type(tipo)
    origem = pl.col(coluna)
    if tipo == "data" and df.schema[coluna] == pl.Utf8:
        convertido = origem.str.strip_chars().str.to_date(strict=False)
    elif tipo in ("inteiro", "decimal", "moeda") and df.schema[coluna] == pl.Utf8:
        texto = origem.str.strip_chars().str.replace_all(r"\.", "").str.replace(",", ".")
        # aceita "1.234,56" (pt-BR) e "1234.56"
        texto = pl.when(origem.str.contains(",")).then(texto).otherwise(origem.str.strip_chars())
        convertido = texto.cast(pl.Float64, strict=False)
        if tipo != "decimal":
            convertido = convertido.round(2 if tipo == "moeda" else 0)
        convertido = convertido.cast(dtype, strict=False)
    elif tipo == "logico" and df.schema[coluna] == pl.Utf8:
        low = origem.str.strip_chars().str.to_lowercase()
        convertido = (
            pl.when(low.is_in(["verdadeiro", "true", "sim", "s", "1"]))
            .then(True)
            .when(low.is_in(["falso", "false", "nao", "não", "n", "0"]))
            .then(False)
            .otherwise(None)
        )
    elif tipo in ("inteiro", "moeda") and df.schema[coluna].is_float():
        # decimal -> inteiro/R$: arredonda (não trunca)
        convertido = origem.round(0 if tipo == "inteiro" else 2).cast(dtype, strict=False)
    else:
        convertido = origem.cast(dtype, strict=False)
    vazio = origem.is_null()
    if df.schema[coluna] == pl.Utf8:
        vazio = vazio | (origem.str.strip_chars() == "")
    teste = df.select(convertido.alias("_novo"), vazio.alias("_vazio"), origem.alias("_orig"))
    falhas = teste.filter(pl.col("_novo").is_null() & ~pl.col("_vazio"))
    if falhas.height:
        exemplos = ", ".join(
            repr(str(v)) for v in falhas["_orig"].unique(maintain_order=True).head(3)
        )
        raise ValueError(
            f"{falhas.height} valor(es) da coluna '{coluna}' não podem ser convertidos para "
            f"{TIPOS[tipo].lower()} (ex.: {exemplos})."
        )
    return df.with_columns(convertido.alias(destino))
