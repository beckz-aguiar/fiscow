"""Entrada de dados por arquivos CSV (Spec 0024, "Input" com origem escolhida no painel).

Uma caixa de entrada com origem **CSV** lê **um arquivo** ``.csv`` (ou ``.txt`` delimitado) ou
**uma pasta** (todos os ``.csv`` dela e das subpastas, como uma tabela só).

Garantias:
* somente leitura; nada no arquivo é alterado;
* determinismo: arquivos em ordem de caminho relativo (sem diferenciar maiúsculas) e linhas na
  ordem de cada arquivo; separador e codificação detectados por regra fixa (sem amostragem
  aleatória): o separador é o que mais aparece no cabeçalho entre ``;``, ``,``, tabulação e ``|``
  (empate → ``;``, o padrão das planilhas em português); a codificação é UTF-8 e, se o arquivo não
  for UTF-8 válido, Windows-1252 (Latin-1), o padrão do Excel em português;
* **todas as colunas entram como texto**: zeros à esquerda de CNPJ, CFOP, NCM e chave de acesso
  nunca se perdem, e "1.234,56" não vira outro número. O tipo é trocado depois, com
  "Selecionar colunas";
* campo vazio fica nulo, nunca zero; cabeçalhos vazios ou repetidos ganham nome único;
* o SHA-256 de cada arquivo vai para o manifesto e um hash do lote para a rota de tratamento.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import polars as pl
from pydantic import BaseModel

#: Tamanho máximo somado dos arquivos de uma caixa (a tabela inteira fica em memória)
MAX_BYTES = 1024 * 1024 * 1024
EXTENSOES = {".csv"}
SEPARADORES = {";": ";", ",": ",", "\\t": "\t", "tab": "\t", "\t": "\t", "|": "|"}
_CANDIDATOS = (";", ",", "\t", "|")
_NOME_SEPARADOR = {
    ";": "ponto e vírgula (;)",
    ",": "vírgula (,)",
    "\t": "tabulação",
    "|": "barra (|)",
}


class CsvConjunto(BaseModel):
    """Um arquivo CSV ou uma pasta de CSVs (uma tabela só), como a caixa vai ler."""

    nome: str
    caminho: str
    tipo: str  # "arquivo" ou "pasta"
    arquivos: int = 0
    linhas: int = 0
    bytes: int = 0
    #: nome legível, ex.: "ponto e vírgula (;)"; "vários" se mudar entre arquivos
    separador: str = ""
    codificacao: str = ""  # "UTF-8", "Windows-1252 (Latin-1)" ou "várias"
    colunas: list[str] = []


class LeituraCsv(BaseModel):
    """Metadados da leitura, para as métricas da caixa, a rota e o manifesto."""

    caminho: str
    arquivos: list[tuple[str, str]]  # (caminho relativo, SHA-256), em ordem de leitura
    lote_sha256: str
    linhas: int
    colunas: int
    separador: str
    codificacao: str


def _e_csv(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in EXTENSOES


def arquivos_do_conjunto(path: Path) -> tuple[Path, list[Path]]:
    """Raiz e arquivos de um conjunto (arquivo único ou pasta, com subpastas), em ordem estável."""
    alvo = path.expanduser().resolve()
    if alvo.is_file():
        if alvo.suffix.lower() not in {".csv", ".txt"}:
            raise ValueError(f"'{alvo.name}' não é um arquivo .csv.")
        return alvo.parent, [alvo]
    if alvo.is_dir():
        arquivos = sorted(
            (p for p in alvo.rglob("*") if _e_csv(p)),
            key=lambda p: p.relative_to(alvo).as_posix().lower(),
        )
        if not arquivos:
            raise FileNotFoundError(f"A pasta '{alvo.name}' não tem arquivos .csv.")
        return alvo, arquivos
    raise FileNotFoundError("Arquivo ou pasta CSV não encontrado.")


def _decodifica(bruto: bytes, codificacao: str) -> tuple[bytes, str]:
    """Bytes em UTF-8 (sem BOM) e o nome da codificação original."""
    escolha = codificacao.strip().lower()
    if escolha in {"", "auto", "utf-8", "utf8"}:
        try:
            bruto.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            if escolha in {"utf-8", "utf8"}:
                raise ValueError(
                    "O arquivo não está em UTF-8. Escolha a codificação Latin-1 (Windows-1252) "
                    "ou deixe em Automática."
                ) from exc
        else:
            sem_bom = bruto[3:] if bruto.startswith(b"\xef\xbb\xbf") else bruto
            return sem_bom, "UTF-8"
    if escolha in {"", "auto", "latin-1", "latin1", "cp1252", "windows-1252"}:
        texto = bruto.decode("cp1252", errors="replace")
        return texto.encode("utf-8"), "Windows-1252 (Latin-1)"
    raise ValueError(
        f"Codificação '{codificacao}' não suportada. Use Automática, UTF-8 ou Latin-1."
    )


def _separador(dados: bytes, escolhido: str) -> str:
    escolha = escolhido.strip() if escolhido.strip() else "auto"
    if escolha != "auto":
        if escolha not in SEPARADORES:
            raise ValueError(f"Separador '{escolhido}' não suportado. Use ; , tabulação ou |.")
        return SEPARADORES[escolha]
    cabecalho = next((linha for linha in dados.splitlines() if linha.strip()), b"")
    texto = cabecalho.decode("utf-8", errors="replace")
    contagens = {c: texto.count(c) for c in _CANDIDATOS}
    melhor = max(_CANDIDATOS, key=lambda c: (contagens[c], c == ";"))
    return melhor if contagens[melhor] > 0 else ";"


def _nomes_unicos(brutos: list[str | None]) -> list[str]:
    nomes: list[str] = []
    vistos: set[str] = set()
    for i, bruto in enumerate(brutos, start=1):
        base = (bruto or "").strip() or f"coluna_{i}"
        nome = base
        n = 2
        while nome.lower() in vistos:
            nome = f"{base}_{n}"
            n += 1
        vistos.add(nome.lower())
        nomes.append(nome)
    return nomes


def _le_arquivo(
    path: Path, separador: str, codificacao: str
) -> tuple[pl.DataFrame, str, str, str]:
    """Tabela, separador, codificação e SHA-256 de um arquivo (lido uma vez só)."""
    bruto = path.read_bytes()
    dados, cod = _decodifica(bruto, codificacao)
    sep = _separador(dados, separador)
    if not dados.strip():
        raise ValueError(f"'{path.name}' está vazio.")
    try:
        df = pl.read_csv(
            dados,
            has_header=False,
            separator=sep,
            infer_schema=False,
            quote_char='"',
            raise_if_empty=False,
        )
    except pl.exceptions.ComputeError as exc:
        raise ValueError(
            f"'{path.name}': uma linha tem mais colunas que o cabeçalho. Confira o separador "
            f"(lido como {_NOME_SEPARADOR[sep]})."
        ) from exc
    if df.height == 0:
        raise ValueError(f"'{path.name}' está vazio.")
    nomes = _nomes_unicos(list(df.row(0)))
    df = df.slice(1).rename(dict(zip(df.columns, nomes, strict=True)))
    return df, sep, cod, hashlib.sha256(bruto).hexdigest()


def _resumo(valores: list[str]) -> str:
    unicos = sorted(set(valores))
    return unicos[0] if len(unicos) == 1 else "vários"


def _confere_tamanho(arquivos: list[Path]) -> int:
    total = sum(a.stat().st_size for a in arquivos)
    if total > MAX_BYTES:
        raise ValueError(
            f"Os arquivos somam {total / 1024 / 1024:,.0f} MB; o limite por caixa é "
            f"{MAX_BYTES // 1024 // 1024:,} MB. Divida em partes (uma caixa para cada) ou converta "
            "para Parquet.".replace(",", ".")
        )
    return total


def ler_csv(
    path: Path, separador: str = "auto", codificacao: str = "auto"
) -> tuple[pl.DataFrame, LeituraCsv]:
    """Lê o conjunto inteiro (arquivo ou pasta) numa tabela de texto, em ordem determinística."""
    raiz, arquivos = arquivos_do_conjunto(path)
    _confere_tamanho(arquivos)
    frames: list[pl.DataFrame] = []
    hashes: list[tuple[str, str]] = []
    seps: list[str] = []
    cods: list[str] = []
    for arq in arquivos:
        df, sep, cod, sha = _le_arquivo(arq, separador, codificacao)
        frames.append(df)
        seps.append(_NOME_SEPARADOR[sep])
        cods.append(cod)
        hashes.append((arq.relative_to(raiz).as_posix(), sha))
    tabela = frames[0] if len(frames) == 1 else pl.concat(frames, how="diagonal_relaxed")
    lote = hashlib.sha256()
    for rel, sha in hashes:
        lote.update(rel.encode("utf-8"))
        lote.update(bytes.fromhex(sha))
    return tabela, LeituraCsv(
        caminho=str(path.expanduser().resolve()),
        arquivos=hashes,
        lote_sha256=lote.hexdigest(),
        linhas=tabela.height,
        colunas=tabela.width,
        separador=_resumo(seps),
        codificacao=_resumo(cods),
    )


def descrever_csv(path: Path, separador: str = "auto", codificacao: str = "auto") -> CsvConjunto:
    """O que a caixa vai ler: arquivos, linhas, colunas, separador e codificação."""
    alvo = path.expanduser().resolve()
    _, arquivos = arquivos_do_conjunto(path)
    tabela, leitura = ler_csv(path, separador, codificacao)
    return CsvConjunto(
        nome=alvo.stem if alvo.is_file() else alvo.name,
        caminho=str(alvo),
        tipo="arquivo" if alvo.is_file() else "pasta",
        arquivos=len(arquivos),
        linhas=leitura.linhas,
        bytes=sum(a.stat().st_size for a in arquivos),
        separador=leitura.separador,
        codificacao=leitura.codificacao,
        colunas=list(tabela.columns),
    )
