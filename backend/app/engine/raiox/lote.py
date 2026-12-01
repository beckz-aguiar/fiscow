"""O que chegou no lote do Raio-X (Spec 0019, H1): notas fiscais (XML) e arquivos SPED (TXT).

Só reconhece: lê o cabeçalho de cada TXT (0000 e, na EFD-Contribuições, o 0110) e nunca altera
nada. TXT que não é EFD ICMS/IPI nem EFD-Contribuições é listado como ignorado, com o motivo.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from app.parsers.sped_efd import _detect_encoding, detect_sped_kind

TipoSped = Literal["efd_icms_ipi", "efd_contribuicoes"]

#: 0110, COD_INC_TRIB: 1 = não cumulativo, 2 = cumulativo, 3 = os dois
REGIME_0110 = {"1": "nao_cumulativo", "2": "cumulativo"}


class SpedNoLote(BaseModel):
    arquivo: str
    tipo: TipoSped
    cnpj: str
    nome: str
    uf: str
    dt_ini: str  # AAAA-MM-DD
    dt_fin: str
    competencia: str  # AAAA-MM
    retificadora: bool
    cod_inc_trib: str | None = None


class ArquivoIgnorado(BaseModel):
    arquivo: str
    motivo: str


class ConteudoLote(BaseModel):
    xmls: int
    speds: list[SpedNoLote]
    ignorados: list[ArquivoIgnorado]


def _iso(ddmmaaaa: str) -> str:
    return f"{ddmmaaaa[4:8]}-{ddmmaaaa[2:4]}-{ddmmaaaa[0:2]}" if len(ddmmaaaa) == 8 else ""


def ler_cabecalho_sped(path: Path) -> SpedNoLote:
    """0000 (e 0110 da Contribuições) de um TXT do SPED. ``ValueError`` se não for EFD."""
    tipo = detect_sped_kind(path)
    with path.open("r", encoding=_detect_encoding(path), errors="replace", newline="") as fh:
        primeira = fh.readline().strip().strip("|").split("|")
        if not primeira or primeira[0] != "0000":
            raise ValueError("não é um arquivo SPED (falta o registro 0000)")
        if tipo not in ("efd_icms_ipi", "efd_contribuicoes"):
            nome = {"ecd": "ECD", "ecf": "ECF"}.get(tipo, tipo)
            raise ValueError(
                f"{nome} não traz notas fiscais; o Raio-X usa EFD ICMS/IPI ou Contribuições"
            )
        cod_inc: str | None = None
        if tipo == "efd_contribuicoes":
            for n, linha in enumerate(fh):
                partes = linha.strip().strip("|").split("|")
                if partes[0] == "0110":
                    cod_inc = partes[1] if len(partes) > 1 else None
                    break
                if partes[0] in ("0990", "0140") or n > 50:
                    break
    c = primeira[1:]
    if tipo == "efd_icms_ipi":
        # COD_VER COD_FIN DT_INI DT_FIN NOME CNPJ CPF UF ...
        dt_ini, dt_fin, nome, cnpj, uf, retif = c[2], c[3], c[4], c[5] or c[6], c[7], c[1] == "1"
    else:
        # COD_VER TIPO_ESCRIT IND_SIT_ESP NUM_REC_ANTERIOR DT_INI DT_FIN NOME CNPJ UF ...
        dt_ini, dt_fin, nome, cnpj, uf, retif = c[4], c[5], c[6], c[7], c[8], c[1] == "1"
    if len(dt_ini) != 8:
        raise ValueError("data inicial do registro 0000 inválida")
    return SpedNoLote(
        arquivo=path.name,
        tipo=tipo,
        cnpj=cnpj,
        nome=nome,
        uf=uf,
        dt_ini=_iso(dt_ini),
        dt_fin=_iso(dt_fin),
        competencia=_iso(dt_ini)[:7],
        retificadora=retif,
        cod_inc_trib=cod_inc,
    )


def arquivos_sped(pasta: Path) -> list[Path]:
    return sorted((p for p in pasta.glob("*") if p.is_file() and p.suffix.lower() == ".txt"),
                  key=lambda p: p.name.lower())  # fmt: skip


def conteudo_do_lote(pasta: Path) -> ConteudoLote:
    """XML contados, SPED reconhecidos (ordenados) e TXT ignorados com o motivo."""
    xmls = sum(1 for p in pasta.glob("*") if p.is_file() and p.suffix.lower() == ".xml")
    speds: list[SpedNoLote] = []
    ignorados: list[ArquivoIgnorado] = []
    for p in arquivos_sped(pasta):
        try:
            speds.append(ler_cabecalho_sped(p))
        except (OSError, ValueError, IndexError) as exc:
            motivo = str(exc) if not isinstance(exc, IndexError) else "registro 0000 incompleto"
            ignorados.append(ArquivoIgnorado(arquivo=p.name, motivo=motivo))
    speds.sort(key=lambda s: (s.tipo, s.cnpj, s.competencia, s.arquivo))
    return ConteudoLote(xmls=xmls, speds=speds, ignorados=ignorados)


def raiz(cnpj: str | None) -> str:
    return (cnpj or "")[:8]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for bloco in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(bloco)
    return h.hexdigest()


def escrituracao_do_grafico(speds: list[SpedNoLote], cnpj: str) -> list[SpedNoLote]:
    """Arquivos que alimentam o Sankey quando só há SPED: os da empresa (raiz do CNPJ), de uma
    escrituração só (EFD ICMS/IPI quando houver), sem a original de quem tem retificadora."""
    da_empresa = [s for s in speds if raiz(s.cnpj) == raiz(cnpj)]
    tipo = (
        "efd_icms_ipi" if any(s.tipo == "efd_icms_ipi" for s in da_empresa) else "efd_contribuicoes"
    )
    escolhidos: dict[tuple[str, str], SpedNoLote] = {}
    for s in sorted(da_empresa, key=lambda s: (s.retificadora, s.arquivo)):
        if s.tipo == tipo:
            escolhidos[(s.cnpj, s.competencia)] = s  # a retificadora vem por último e vale
    return sorted(escolhidos.values(), key=lambda s: (s.cnpj, s.competencia, s.arquivo))
