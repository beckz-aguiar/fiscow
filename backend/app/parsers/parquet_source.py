"""Entrada de dados por arquivos Parquet (Spec 0024).

Uma caixa "Arquivos Parquet" lê **um arquivo** ``.parquet`` ou **uma pasta** (todos os ``.parquet``
dela e das subpastas, como uma tabela só). A janela "Trazer vários de uma vez" lista as entradas de
uma pasta (cada arquivo do primeiro nível e cada subpasta) sem ler os dados, só os metadados.

Garantias:
* somente leitura; a assinatura ``PAR1`` (começo e fim do arquivo) é conferida antes de ler;
* determinismo: arquivos em ordem de caminho relativo (sem diferenciar maiúsculas) e linhas na
  ordem de cada arquivo; colunas de partição (``chave=valor`` no caminho) viram colunas de texto;
* arquivos com colunas diferentes se juntam pela união das colunas: o que falta fica nulo, nunca
  zero; tipos compatíveis são alargados (ex.: inteiro + decimal → decimal);
* o SHA-256 de cada arquivo vai para o manifesto e um hash do lote para a rota de tratamento.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import polars as pl
from pydantic import BaseModel

from app.engine.tools import tipo_de

PARQUET_MAGIC = b"PAR1"
#: Limite de linhas por caixa (a tabela inteira fica em memória durante a execução)
MAX_ROWS = 20_000_000
#: Limite de entradas listadas na janela "Trazer vários de uma vez"
MAX_ENTRADAS = 500
_PARTICAO_RE = re.compile(r"^([^=/\\]+)=(.*)$")


class ParquetColuna(BaseModel):
    nome: str
    tipo: str  # família do Fiscow: texto, inteiro, decimal, data, logico


class ParquetArquivo(BaseModel):
    caminho: str
    relativo: str
    bytes: int
    linhas: int


class ParquetConjunto(BaseModel):
    """Uma entrada: um arquivo ``.parquet`` ou uma pasta de Parquets (uma tabela só)."""

    nome: str
    caminho: str
    tipo: str  # "arquivo" ou "pasta"
    arquivos: int = 0
    linhas: int = 0
    bytes: int = 0
    colunas: list[ParquetColuna] = []
    erro: str | None = None


class ParquetListagem(BaseModel):
    pasta: str
    entradas: list[ParquetConjunto]
    total_encontradas: int
    limitado: bool = False


def _ordem(raiz: Path, arquivo: Path) -> str:
    return arquivo.relative_to(raiz).as_posix().lower()


def _e_parquet(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() == ".parquet"


def _confere_assinatura(path: Path) -> None:
    tamanho = path.stat().st_size
    if tamanho < 12:
        raise ValueError(f"'{path.name}' não é um arquivo Parquet (arquivo pequeno demais).")
    with path.open("rb") as fh:
        inicio = fh.read(4)
        fh.seek(-4, 2)
        fim = fh.read(4)
    if inicio != PARQUET_MAGIC or fim != PARQUET_MAGIC:
        raise ValueError(f"'{path.name}' não é um arquivo Parquet válido.")


def arquivos_do_conjunto(path: Path) -> tuple[Path, list[Path]]:
    """Raiz e arquivos de um conjunto (arquivo único ou pasta, com subpastas), em ordem estável."""
    alvo = path.expanduser().resolve()
    if alvo.is_file():
        if alvo.suffix.lower() != ".parquet":
            raise ValueError(f"'{alvo.name}' não tem a extensão .parquet.")
        return alvo.parent, [alvo]
    if alvo.is_dir():
        arquivos = sorted(
            (p for p in alvo.rglob("*") if _e_parquet(p)), key=lambda p: _ordem(alvo, p)
        )
        if not arquivos:
            raise FileNotFoundError(f"A pasta '{alvo.name}' não tem arquivos .parquet.")
        return alvo, arquivos
    raise FileNotFoundError("Arquivo ou pasta Parquet não encontrado.")


def _particoes(raiz: Path, arquivo: Path) -> dict[str, str]:
    partes = arquivo.parent.relative_to(raiz).parts if arquivo.parent != raiz else ()
    out: dict[str, str] = {}
    for parte in partes:
        m = _PARTICAO_RE.match(parte)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def _colunas(schema: dict[str, pl.DataType]) -> list[ParquetColuna]:
    return [ParquetColuna(nome=n, tipo=tipo_de(t)) for n, t in schema.items()]


def _linhas(path: Path) -> int:
    """Linhas pelo rodapé do Parquet, sem ler os dados."""
    return int(pl.scan_parquet(path, hive_partitioning=False).select(pl.len()).collect().item())


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for bloco in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(bloco)
    return digest.hexdigest()


def descrever_conjunto(path: Path, nome: str | None = None) -> ParquetConjunto:
    """Arquivos, linhas, colunas e tamanho de um conjunto, lendo só os metadados."""
    raiz, arquivos = arquivos_do_conjunto(path)
    alvo = path.expanduser().resolve()
    schema: dict[str, pl.DataType] = {}
    linhas = 0
    tamanho = 0
    for arq in arquivos:
        _confere_assinatura(arq)
        for n, t in pl.read_parquet_schema(arq).items():
            schema.setdefault(n, t)
        for chave in _particoes(raiz, arq):
            schema.setdefault(chave, pl.String())
        linhas += _linhas(arq)
        tamanho += arq.stat().st_size
    return ParquetConjunto(
        nome=nome or nome_da_entrada(alvo),
        caminho=str(alvo),
        tipo="arquivo" if alvo.is_file() else "pasta",
        arquivos=len(arquivos),
        linhas=linhas,
        bytes=tamanho,
        colunas=_colunas(schema),
    )


def nome_da_entrada(path: Path) -> str:
    """Nome da caixa: o arquivo sem extensão ou a pasta, sem o prefixo ``chave=`` de partição."""
    base = path.stem if path.suffix.lower() == ".parquet" else path.name
    m = _PARTICAO_RE.match(base)
    return (m.group(2) if m else base) or base


def listar_pasta(pasta: Path) -> ParquetListagem:
    """Entradas de uma pasta: cada ``.parquet`` do primeiro nível e cada subpasta com Parquets."""
    raiz = pasta.expanduser().resolve()
    if not raiz.is_dir():
        raise FileNotFoundError("Pasta não encontrada.")
    candidatos: list[Path] = []
    for item in sorted(raiz.iterdir(), key=lambda p: p.name.lower()):
        subpasta = item.is_dir() and any(_e_parquet(p) for p in item.rglob("*.parquet"))
        if _e_parquet(item) or subpasta:
            candidatos.append(item)
    return _descrever_varios(candidatos, str(raiz))


def listar_arquivos(caminhos: list[Path]) -> ParquetListagem:
    """Entradas a partir de arquivos escolhidos um a um (diálogo com seleção múltipla)."""
    alvos = sorted(
        {p.expanduser().resolve() for p in caminhos}, key=lambda p: str(p).lower()
    )
    pasta = str(alvos[0].parent) if alvos else ""
    return _descrever_varios(alvos, pasta)


def _descrever_varios(candidatos: list[Path], pasta: str) -> ParquetListagem:
    entradas: list[ParquetConjunto] = []
    for item in candidatos[:MAX_ENTRADAS]:
        try:
            entradas.append(descrever_conjunto(item))
        except (OSError, ValueError, pl.exceptions.PolarsError) as exc:
            entradas.append(
                ParquetConjunto(
                    nome=nome_da_entrada(item),
                    caminho=str(item),
                    tipo="pasta" if item.is_dir() else "arquivo",
                    erro=_mensagem(exc),
                )
            )
    return ParquetListagem(
        pasta=pasta,
        entradas=entradas,
        total_encontradas=len(candidatos),
        limitado=len(candidatos) > MAX_ENTRADAS,
    )


def _mensagem(exc: Exception) -> str:
    if isinstance(exc, (FileNotFoundError, ValueError)):
        return str(exc)
    return "Não foi possível ler o arquivo Parquet (arquivo corrompido ou formato não suportado)."


class LeituraParquet(BaseModel):
    """Metadados da leitura, para as métricas da caixa, a rota e o manifesto."""

    caminho: str
    arquivos: list[tuple[str, str]]  # (caminho relativo, SHA-256), em ordem de leitura
    lote_sha256: str
    linhas: int
    colunas: int


def ler_parquet(path: Path) -> tuple[pl.DataFrame, LeituraParquet]:
    """Lê o conjunto inteiro (arquivo ou pasta) numa tabela, em ordem determinística."""
    raiz, arquivos = arquivos_do_conjunto(path)
    for arq in arquivos:
        _confere_assinatura(arq)
    total = sum(_linhas(a) for a in arquivos)
    if total > MAX_ROWS:
        raise ValueError(
            f"São {total:,} linhas; o limite por caixa é {MAX_ROWS:,}. Divida a pasta em partes "
            "menores (uma caixa para cada) ou filtre os dados antes.".replace(",", ".")
        )
    frames: list[pl.DataFrame] = []
    hashes: list[tuple[str, str]] = []
    for arq in arquivos:
        df = pl.read_parquet(arq, hive_partitioning=False)
        part = _particoes(raiz, arq)
        if part:
            novas = {k: v for k, v in part.items() if k not in df.columns}
            df = df.with_columns([pl.lit(v, dtype=pl.String).alias(k) for k, v in novas.items()])
        frames.append(df)
        hashes.append((arq.relative_to(raiz).as_posix(), _sha256(arq)))
    tabela = frames[0] if len(frames) == 1 else pl.concat(frames, how="diagonal_relaxed")
    lote = hashlib.sha256()
    for rel, sha in hashes:
        lote.update(rel.encode("utf-8"))
        lote.update(bytes.fromhex(sha))
    return tabela, LeituraParquet(
        caminho=str(path.expanduser().resolve()),
        arquivos=hashes,
        lote_sha256=lote.hexdigest(),
        linhas=tabela.height,
        colunas=tabela.width,
    )
