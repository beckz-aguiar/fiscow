"""Cadastros SPED consolidados (0.3.1, Spec 0018).

Junta, numa base local única, as informações cadastrais do bloco 0 de vários arquivos SPED (EFD
ICMS/IPI e EFD-Contribuições) ao longo das competências: estabelecimentos (0000/0140), participantes
(0150), produtos (0200, com 0205) e unidades (0190). Mostra a versão mais recente de cada cadastro,
o histórico por competência e **o que mudou** (ex.: o NCM de um produto).

Princípios:

* **Só leitura e só o bloco 0.** O arquivo original nunca é alterado; a leitura para no 0990, então
  um arquivo de vários GB entra em frações de segundo.
* **Determinístico.** Mesma coleção de arquivos, mesma base: a ordem de chegada não muda o
  resultado (a retificadora vale sobre a original; entre duas iguais, vale a de maior SHA-256).
* **Sem duplicar.** Cada arquivo é identificado pelo SHA-256; enviar de novo não muda nada.
* **Privacidade.** CPF de participante sai mascarado, salvo pedido explícito (LGPD).
* **Registros consolidados (0.3.8).** As linhas de cada arquivo ficam guardadas na base; depois
  de trazer os arquivos, dá para escolher, entre os registros que eles têm (ex.: C170, D190,
  G110), quais juntar numa tabela única (``app.engine.cadastros_consolidacao``).
"""

from __future__ import annotations

import hashlib
import re
import threading
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import duckdb
import polars as pl

from app.config import USER_DATA_ROOT
from app.domain.privacy import mask_cpf
from app.engine.cadastros_consolidacao import (
    colunas_pessoais,
    consolidar,
    descrever_coluna,
    ler_linhas,
    nome_registro,
    normalizar,
    ordem_colunas,
)
from app.parsers.sped_efd import _detect_encoding, detect_sped_kind
from app.parsers.sped_layout import load_layout

Entidade = Literal["estabelecimentos", "participantes", "produtos"]

#: Limite de arquivos lidos de uma vez numa pasta (evita varrer um disco inteiro por engano)
MAX_ARQUIVOS_PASTA = 2000
#: Linhas lidas no máximo antes de desistir de achar o fim do bloco 0
MAX_LINHAS_BLOCO0 = 5_000_000

_DATA_RE = re.compile(r"^\d{8}$")


@dataclass(frozen=True)
class EntidadeConfig:
    tabela: str
    chave: tuple[str, ...]
    #: Campos acompanhados ao longo das competências (mudança = alerta)
    campos: tuple[str, ...]
    #: Campo que dá nome ao cadastro na lista
    rotulo: str
    #: Campos usados na busca de texto
    busca: tuple[str, ...]


ENTIDADES: dict[str, EntidadeConfig] = {
    "estabelecimentos": EntidadeConfig(
        "estabelecimentos",
        ("cnpj",),
        ("nome", "uf", "ie", "cod_mun", "im", "suframa", "ind_perfil", "ind_ativ"),
        "nome",
        ("cnpj", "nome", "ie", "uf"),
    ),
    "participantes": EntidadeConfig(
        "participantes",
        ("cnpj_estab", "cod_part"),
        ("nome", "cnpj", "cpf", "ie", "cod_pais", "cod_mun", "suframa", "endereco"),
        "nome",
        ("cod_part", "nome", "cnpj", "ie"),
    ),
    "produtos": EntidadeConfig(
        "produtos",
        ("cnpj_estab", "cod_item"),
        (
            "descr_item",
            "cod_ncm",
            "tipo_item",
            "ex_ipi",
            "cest",
            "aliq_icms",
            "cod_gen",
            "cod_lst",
            "unid_inv",
            "cod_barra",
        ),
        "descr_item",
        ("cod_item", "descr_item", "cod_ncm", "cest", "cod_barra"),
    ),
}

#: Nome de cada campo para a tela e as mensagens de mudança
ROTULOS: dict[str, str] = {
    "nome": "Nome",
    "uf": "UF",
    "ie": "Inscrição estadual",
    "cod_mun": "Município (código IBGE)",
    "im": "Inscrição municipal",
    "suframa": "SUFRAMA",
    "ind_perfil": "Perfil da EFD",
    "ind_ativ": "Atividade",
    "cnpj": "CNPJ",
    "cpf": "CPF",
    "cod_pais": "País",
    "endereco": "Endereço",
    "descr_item": "Descrição",
    "cod_ncm": "NCM",
    "tipo_item": "Tipo do item",
    "ex_ipi": "Exceção da TIPI",
    "cest": "CEST",
    "aliq_icms": "Alíquota de ICMS",
    "cod_gen": "Gênero do item",
    "cod_lst": "Serviço (LC 116)",
    "unid_inv": "Unidade de estoque",
    "cod_barra": "Código de barras",
}

#: Campos cuja mudança pesa no imposto (aparecem primeiro e com destaque)
CAMPOS_FISCAIS = {
    "cod_ncm",
    "tipo_item",
    "ex_ipi",
    "cest",
    "aliq_icms",
    "cod_lst",
    "cnpj",
    "cpf",
    "ie",
    "uf",
    "suframa",
    "ind_perfil",
}

TIPO_ITEM: dict[str, str] = {
    "00": "Mercadoria para revenda",
    "01": "Matéria-prima",
    "02": "Embalagem",
    "03": "Produto em processo",
    "04": "Produto acabado",
    "05": "Subproduto",
    "06": "Produto intermediário",
    "07": "Material de uso e consumo",
    "08": "Ativo imobilizado",
    "09": "Serviços",
    "10": "Outros insumos",
    "99": "Outras",
}

TIPO_SPED: dict[str, str] = {
    "efd_icms_ipi": "EFD ICMS/IPI",
    "efd_contribuicoes": "EFD-Contribuições",
}

_SCHEMAS: dict[str, dict[str, Any]] = {
    "estabelecimentos": {
        c: pl.String()
        for c in (
            "sha",
            "tipo",
            "competencia",
            "cnpj",
            "nome",
            "uf",
            "ie",
            "cod_mun",
            "im",
            "suframa",
            "ind_perfil",
            "ind_ativ",
        )
    },
    "participantes": {
        c: pl.String()
        for c in (
            "sha",
            "tipo",
            "competencia",
            "cnpj_estab",
            "cod_part",
            "nome",
            "cod_pais",
            "cnpj",
            "cpf",
            "ie",
            "cod_mun",
            "suframa",
            "endereco",
        )
    },
    "produtos": {
        c: pl.String()
        for c in (
            "sha",
            "tipo",
            "competencia",
            "cnpj_estab",
            "cod_item",
            "descr_item",
            "cod_barra",
            "cod_ant_item",
            "unid_inv",
            "tipo_item",
            "cod_ncm",
            "ex_ipi",
            "cod_gen",
            "cod_lst",
            "aliq_icms",
            "cest",
        )
    },
    "unidades": {
        c: pl.String() for c in ("sha", "tipo", "competencia", "cnpj_estab", "unid", "descr")
    },
    "alteracoes_item": {
        c: pl.String()
        for c in (
            "sha",
            "tipo",
            "competencia",
            "cnpj_estab",
            "cod_item",
            "descr_ant_item",
            "dt_ini",
            "dt_fim",
            "cod_ant_item",
        )
    },
}

_MUDANCAS_SCHEMA: dict[str, Any] = {
    "entidade": pl.String(),
    "chave": pl.String(),
    "cnpj_estab": pl.String(),
    "rotulo": pl.String(),
    "campo": pl.String(),
    "tipo": pl.String(),
    "competencia_anterior": pl.String(),
    "valor_anterior": pl.String(),
    "competencia": pl.String(),
    "valor_novo": pl.String(),
    "fiscal": pl.Boolean(),
    "natureza": pl.String(),  # "mudanca" (entre competências) | "divergencia" (entre escriturações)
}


def _tabela(
    conn: duckdb.DuckDBPyConnection, sql: str, params: list[Any] | None = None
) -> pl.DataFrame:
    """Resultado de uma consulta como DataFrame do Polars (via Arrow)."""
    frame = pl.from_arrow(conn.sql(sql, params=params or None).to_arrow_table())
    assert isinstance(frame, pl.DataFrame)
    return frame


def cadastros_dir() -> Path:
    return USER_DATA_ROOT / "cadastros"


def competencia(dt_ini: str) -> str:
    """DDMMAAAA → AAAA-MM."""
    return f"{dt_ini[4:8]}-{dt_ini[2:4]}"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for bloco in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(bloco)
    return h.hexdigest()


def chave_texto(valores: Iterable[str | None]) -> str:
    return "|".join(v or "" for v in valores)


# --------------------------------------------------------------------------------------------- #
# Leitura do bloco 0
# --------------------------------------------------------------------------------------------- #


@dataclass
class Bloco0:
    sha: str
    nome: str
    tipo: str
    cnpj: str
    nome_empresa: str
    uf: str
    dt_ini: str
    dt_fin: str
    retificadora: bool
    linhas: dict[str, list[dict[str, str]]] = field(default_factory=dict)

    @property
    def competencia(self) -> str:
        return competencia(self.dt_ini)


def ler_bloco0(path: Path, sha: str | None = None) -> Bloco0:
    """Lê só o bloco 0 de um arquivo SPED (para no 0990) e devolve os cadastros por registro."""
    tipo = detect_sped_kind(path)
    if tipo not in TIPO_SPED:
        raise ValueError(
            f"{path.name}: só EFD ICMS/IPI e EFD-Contribuições têm cadastros de participantes e "
            "produtos."
        )
    layout = load_layout(tipo)
    nomes: dict[str, list[str]] = {}
    for reg in ("0000", "0140", "0150", "0190", "0200", "0205"):
        registro = layout.register(reg)
        if registro is not None:
            nomes[reg] = [c.nome for c in registro.campos]

    def campos(reg: str, partes: list[str]) -> dict[str, str]:
        return {n: (partes[i].strip() if i < len(partes) else "") for i, n in enumerate(nomes[reg])}

    linhas: dict[str, list[dict[str, str]]] = {r: [] for r in nomes}
    cabecalho: dict[str, str] | None = None
    estab_atual = ""
    item_atual = ""
    with path.open("r", encoding=_detect_encoding(path), errors="replace", newline="") as fh:
        for n, bruta in enumerate(fh, start=1):
            if n > MAX_LINHAS_BLOCO0:
                raise ValueError(f"{path.name}: o bloco 0 não terminou (registro 0990 ausente).")
            partes = bruta.rstrip("\r\n").strip().strip("|").split("|")
            reg = partes[0] if partes else ""
            if n == 1 and reg != "0000":
                raise ValueError(
                    f"{path.name}: não parece um arquivo SPED (falta o registro 0000)."
                )
            if reg == "0990" or (reg and not reg.startswith("0")):
                break
            if reg not in nomes:
                continue
            valores = campos(reg, partes[1:])
            if reg == "0000":
                cabecalho = valores
                estab_atual = valores.get("CNPJ") or valores.get("CPF", "")
                continue
            if reg == "0140":
                estab_atual = valores.get("CNPJ", "")
            if reg == "0200":
                item_atual = valores.get("COD_ITEM", "")
            if reg == "0205":
                valores["COD_ITEM"] = item_atual
            valores["_ESTAB"] = estab_atual
            linhas[reg].append(valores)
    if cabecalho is None:
        raise ValueError(f"{path.name}: não parece um arquivo SPED (falta o registro 0000).")
    dt_ini = cabecalho.get("DT_INI", "")
    if not _DATA_RE.match(dt_ini):
        raise ValueError(f"{path.name}: data inicial do registro 0000 inválida.")
    if tipo == "efd_icms_ipi":
        retificadora = cabecalho.get("COD_FIN", "0") == "1"
    else:
        retificadora = cabecalho.get("TIPO_ESCRIT", "0") == "1"
    linhas["0000"] = [{**cabecalho, "_ESTAB": cabecalho.get("CNPJ") or cabecalho.get("CPF", "")}]
    return Bloco0(
        sha=sha or _sha256(path),
        nome=path.name,
        tipo=tipo,
        cnpj=cabecalho.get("CNPJ") or cabecalho.get("CPF", ""),
        nome_empresa=cabecalho.get("NOME", ""),
        uf=cabecalho.get("UF", ""),
        dt_ini=dt_ini,
        dt_fin=cabecalho.get("DT_FIN", ""),
        retificadora=retificadora,
        linhas=linhas,
    )


def _frames(b: Bloco0) -> dict[str, pl.DataFrame]:
    """Linhas do bloco 0 nas tabelas da base (todas como texto, como estão no arquivo)."""
    comum = {"sha": b.sha, "tipo": b.tipo, "competencia": b.competencia}
    estab: list[dict[str, str]] = []
    if b.tipo == "efd_icms_ipi":
        c = b.linhas["0000"][0]
        estab.append(
            {
                **comum,
                "cnpj": c["_ESTAB"],
                "nome": c.get("NOME", ""),
                "uf": c.get("UF", ""),
                "ie": c.get("IE", ""),
                "cod_mun": c.get("COD_MUN", ""),
                "im": c.get("IM", ""),
                "suframa": c.get("SUFRAMA", ""),
                "ind_perfil": c.get("IND_PERFIL", ""),
                "ind_ativ": c.get("IND_ATIV", ""),
            }
        )
    for c in b.linhas.get("0140", []):
        estab.append(
            {
                **comum,
                "cnpj": c.get("CNPJ", ""),
                "nome": c.get("NOME", ""),
                "uf": c.get("UF", ""),
                "ie": c.get("IE", ""),
                "cod_mun": c.get("COD_MUN", ""),
                "im": c.get("IM", ""),
                "suframa": c.get("SUFRAMA", ""),
                "ind_perfil": "",
                "ind_ativ": "",
            }
        )
    part = [
        {
            **comum,
            "cnpj_estab": c["_ESTAB"],
            "cod_part": c.get("COD_PART", ""),
            "nome": c.get("NOME", ""),
            "cod_pais": c.get("COD_PAIS", ""),
            "cnpj": c.get("CNPJ", ""),
            "cpf": c.get("CPF", ""),
            "ie": c.get("IE", ""),
            "cod_mun": c.get("COD_MUN", ""),
            "suframa": c.get("SUFRAMA", ""),
            "endereco": ", ".join(
                x
                for x in (
                    c.get("END", ""),
                    c.get("NUM", ""),
                    c.get("COMPL", ""),
                    c.get("BAIRRO", ""),
                )
                if x
            ),
        }
        for c in b.linhas.get("0150", [])
    ]
    prod = [
        {
            **comum,
            "cnpj_estab": c["_ESTAB"],
            "cod_item": c.get("COD_ITEM", ""),
            "descr_item": c.get("DESCR_ITEM", ""),
            "cod_barra": c.get("COD_BARRA", ""),
            "cod_ant_item": c.get("COD_ANT_ITEM", ""),
            "unid_inv": c.get("UNID_INV", ""),
            "tipo_item": c.get("TIPO_ITEM", ""),
            "cod_ncm": c.get("COD_NCM", ""),
            "ex_ipi": c.get("EX_IPI", ""),
            "cod_gen": c.get("COD_GEN", ""),
            "cod_lst": c.get("COD_LST", ""),
            "aliq_icms": c.get("ALIQ_ICMS", ""),
            "cest": c.get("CEST", ""),
        }
        for c in b.linhas.get("0200", [])
    ]
    unid = [
        {**comum, "cnpj_estab": c["_ESTAB"], "unid": c.get("UNID", ""), "descr": c.get("DESCR", "")}
        for c in b.linhas.get("0190", [])
    ]
    alt = [
        {
            **comum,
            "cnpj_estab": c["_ESTAB"],
            "cod_item": c.get("COD_ITEM", ""),
            "descr_ant_item": c.get("DESCR_ANT_ITEM", ""),
            "dt_ini": c.get("DT_INI", ""),
            "dt_fim": c.get("DT_FIM", ""),
            "cod_ant_item": c.get("COD_ANT_ITEM", ""),
        }
        for c in b.linhas.get("0205", [])
    ]
    dados = {
        "estabelecimentos": estab,
        "participantes": part,
        "produtos": prod,
        "unidades": unid,
        "alteracoes_item": alt,
    }
    return {t: pl.DataFrame(linhas, schema=_SCHEMAS[t]) for t, linhas in dados.items()}


# --------------------------------------------------------------------------------------------- #
# Base consolidada
# --------------------------------------------------------------------------------------------- #


@dataclass
class ResultadoAdicao:
    adicionados: list[str] = field(default_factory=list)
    repetidos: list[str] = field(default_factory=list)
    erros: list[tuple[str, str]] = field(default_factory=list)
    #: Já estavam na base (de uma versão anterior) e tiveram as linhas lidas agora
    atualizados: list[str] = field(default_factory=list)


_TRAVAS: dict[str, threading.RLock] = {}
_TRAVAS_LOCK = threading.Lock()


def _trava(path: Path) -> threading.RLock:
    with _TRAVAS_LOCK:
        return _TRAVAS.setdefault(str(path.resolve()), threading.RLock())


class BaseCadastros:
    """Base local (DuckDB) com os cadastros de todos os arquivos SPED adicionados."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self.dir = base_dir or cadastros_dir()
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path = self.dir / "cadastros.duckdb"
        with self._conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS arquivos (
                    sha VARCHAR PRIMARY KEY, nome VARCHAR, tipo VARCHAR, cnpj VARCHAR,
                    nome_empresa VARCHAR, uf VARCHAR, competencia VARCHAR, dt_ini VARCHAR,
                    dt_fin VARCHAR, retificadora BOOLEAN, importado_em VARCHAR
                )
                """
            )
            for tabela, schema in _SCHEMAS.items():
                cols = ", ".join(f"{c} VARCHAR" for c in schema)
                conn.execute(f"CREATE TABLE IF NOT EXISTS {tabela} ({cols})")
            cols = ", ".join(
                f"{c} {'BOOLEAN' if isinstance(t, pl.Boolean) else 'VARCHAR'}"
                for c, t in _MUDANCAS_SCHEMA.items()
            )
            conn.execute(f"CREATE TABLE IF NOT EXISTS mudancas ({cols})")
            # Linhas de cada arquivo (com o pai e o estabelecimento), para consolidar registros
            conn.execute(
                "CREATE TABLE IF NOT EXISTS linhas (sha VARCHAR, linha BIGINT, registro VARCHAR, "
                "pai BIGINT, estab VARCHAR, raw VARCHAR)"
            )
            conn.execute("CREATE TABLE IF NOT EXISTS linhas_lidas (sha VARCHAR PRIMARY KEY)")
            # Registros escolhidos para a tabela consolidada e o que entrou de cada um
            conn.execute(
                "CREATE TABLE IF NOT EXISTS consolidacao (registro VARCHAR, linhas_origem BIGINT, "
                "linhas BIGINT, duplicadas BIGINT, escrituracoes VARCHAR, gerado_em VARCHAR)"
            )
            # Restos do desenho anterior (tabela por registro), que não chegou a ser publicado
            conn.execute("DROP TABLE IF EXISTS registros_lidos")
            for (tabela,) in conn.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_name LIKE 'reg\\_%' ESCAPE '\\'"
            ).fetchall():
                conn.execute(f'DROP TABLE "{tabela}"')
            # Vale um arquivo por estabelecimento, competência e escrituração: a retificadora
            # sobre a original; entre iguais, o de maior SHA-256 (independe da ordem de chegada)
            conn.execute(
                """
                CREATE OR REPLACE VIEW arquivos_vigentes AS
                SELECT * EXCLUDE (rn) FROM (
                    SELECT *, row_number() OVER (
                        PARTITION BY cnpj, competencia, tipo
                        ORDER BY retificadora DESC, sha DESC
                    ) AS rn FROM arquivos
                ) WHERE rn = 1
                """
            )

    @contextmanager
    def _conn(self, read_only: bool = False) -> Iterator[duckdb.DuckDBPyConnection]:
        # O DuckDB não aceita, no mesmo processo, conexões com configurações diferentes ao mesmo
        # arquivo (ex.: uma só de leitura e outra de escrita). As rotas rodam em paralelo, então
        # o acesso à base é serializado; ``read_only`` fica só como intenção do chamador.
        _ = read_only
        with _trava(self.path):
            conn = duckdb.connect(str(self.path))
            try:
                yield conn
            finally:
                conn.close()

    # ---- escrita ------------------------------------------------------------------------ #

    def adicionar(self, caminhos: Iterable[Path]) -> ResultadoAdicao:
        """Junta arquivos: o bloco 0 (cadastros) e as linhas, para consolidar registros depois.

        Se já houver registros escolhidos, a tabela consolidada é refeita com os arquivos novos.
        """
        res = ResultadoAdicao()
        with self._conn() as conn:
            existentes = {
                str(r[0]): str(r[1])
                for r in conn.execute("SELECT sha, tipo FROM arquivos").fetchall()
            }
            lidas = {str(r[0]) for r in conn.execute("SELECT sha FROM linhas_lidas").fetchall()}
            for caminho in caminhos:
                try:
                    sha = _sha256(caminho)
                    if sha in existentes:
                        # Entrou numa versão que não guardava as linhas: lê agora
                        if sha not in lidas:
                            self._gravar_linhas(conn, caminho, sha, existentes[sha])
                            lidas.add(sha)
                            res.atualizados.append(caminho.name)
                        else:
                            res.repetidos.append(caminho.name)
                        continue
                    bloco = ler_bloco0(caminho, sha)
                except (OSError, ValueError) as exc:
                    res.erros.append((caminho.name, str(exc)))
                    continue
                conn.execute(
                    "INSERT INTO arquivos VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [
                        bloco.sha,
                        bloco.nome,
                        bloco.tipo,
                        bloco.cnpj,
                        bloco.nome_empresa,
                        bloco.uf,
                        bloco.competencia,
                        bloco.dt_ini,
                        bloco.dt_fin,
                        bloco.retificadora,
                        datetime.now(UTC).isoformat(timespec="seconds"),
                    ],
                )
                for tabela, frame in _frames(bloco).items():
                    if frame.height:
                        conn.register("_novo", frame.to_arrow())
                        conn.execute(f"INSERT INTO {tabela} SELECT * FROM _novo")
                        conn.unregister("_novo")
                existentes[sha] = bloco.tipo
                try:
                    self._gravar_linhas(conn, caminho, sha, bloco.tipo)
                    lidas.add(sha)
                except (OSError, ValueError) as exc:
                    res.erros.append((caminho.name, f"leitura dos registros: {exc}"))
                res.adicionados.append(bloco.nome)
            if res.adicionados:
                self._recalcular_mudancas(conn)
            if res.adicionados or res.atualizados:
                self._refazer_consolidacao(conn)
        return res

    @staticmethod
    def _gravar_linhas(conn: duckdb.DuckDBPyConnection, caminho: Path, sha: str, tipo: str) -> None:
        """Guarda as linhas do arquivo (em lotes), com o pai e o estabelecimento de cada uma."""
        conn.execute("DELETE FROM linhas WHERE sha = ?", [sha])
        for lote in ler_linhas(caminho, tipo, sha):
            conn.register("_lote", lote.to_arrow())
            try:
                conn.execute("INSERT INTO linhas SELECT * FROM _lote")
            finally:
                conn.unregister("_lote")
        conn.execute("INSERT OR IGNORE INTO linhas_lidas VALUES (?)", [sha])

    def remover(self, sha: str) -> bool:
        with self._conn() as conn:
            achou = conn.execute("SELECT count(*) FROM arquivos WHERE sha = ?", [sha]).fetchall()
            if not achou or not achou[0][0]:
                return False
            for tabela in ("arquivos", "linhas", "linhas_lidas", *_SCHEMAS):
                conn.execute(f"DELETE FROM {tabela} WHERE sha = ?", [sha])
            self._recalcular_mudancas(conn)
            self._refazer_consolidacao(conn)
        return True

    def limpar(self) -> None:
        with self._conn() as conn:
            for tabela in (
                "arquivos",
                "mudancas",
                "linhas",
                "linhas_lidas",
                "consolidacao",
                *_SCHEMAS,
            ):
                conn.execute(f"DELETE FROM {tabela}")
            conn.execute("DROP TABLE IF EXISTS consolidado")

    def _vigentes(self, conn: duckdb.DuckDBPyConnection, tabela: str) -> pl.DataFrame:
        return _tabela(conn, f"SELECT t.* FROM {tabela} t JOIN arquivos_vigentes a USING (sha)")

    def _recalcular_mudancas(self, conn: duckdb.DuckDBPyConnection) -> None:
        """Compara cada cadastro competência a competência (na mesma escrituração) e, na mesma
        competência, entre EFD ICMS/IPI e EFD-Contribuições."""
        saidas: list[pl.DataFrame] = []
        for nome, cfg in ENTIDADES.items():
            df = self._vigentes(conn, cfg.tabela)
            if df.height == 0:
                continue
            df = df.with_columns(
                pl.concat_str([pl.col(c).fill_null("") for c in cfg.chave], separator="|").alias(
                    "_chave"
                ),
                pl.col("cnpj_estab" if "cnpj_estab" in cfg.chave else "cnpj").alias("_estab"),
            ).unique(subset=["_chave", "tipo", "competencia"], keep="first", maintain_order=True)
            df = df.sort("_chave", "tipo", "competencia")
            for campo in cfg.campos:
                # Campo vazio numa escrituração que não o tem (ex.: CEST na Contribuições) não conta
                ant = df.with_columns(
                    pl.col(campo).shift(1).over(["_chave", "tipo"]).alias("_ant"),
                    pl.col("competencia").shift(1).over(["_chave", "tipo"]).alias("_comp_ant"),
                )
                mud = ant.filter(
                    pl.col("_comp_ant").is_not_null()
                    & (pl.col(campo).fill_null("") != pl.col("_ant").fill_null(""))
                )
                if mud.height:
                    saidas.append(
                        mud.select(
                            pl.lit(nome).alias("entidade"),
                            pl.col("_chave").alias("chave"),
                            pl.col("_estab").alias("cnpj_estab"),
                            pl.col(cfg.rotulo).alias("rotulo"),
                            pl.lit(campo).alias("campo"),
                            pl.col("tipo"),
                            pl.col("_comp_ant").alias("competencia_anterior"),
                            pl.col("_ant").alias("valor_anterior"),
                            pl.col("competencia"),
                            pl.col(campo).alias("valor_novo"),
                            pl.lit(campo in CAMPOS_FISCAIS).alias("fiscal"),
                            pl.lit("mudanca").alias("natureza"),
                        )
                    )
            # Divergência entre escriturações na mesma competência (só campos que as duas têm)
            icms = df.filter(pl.col("tipo") == "efd_icms_ipi")
            contrib = df.filter(pl.col("tipo") == "efd_contribuicoes")
            if icms.height and contrib.height:
                par = icms.join(contrib, on=["_chave", "competencia"], suffix="_c")
                for campo in cfg.campos:
                    if f"{campo}_c" not in par.columns:
                        continue
                    div = par.filter(
                        (pl.col(campo).fill_null("") != "")
                        & (pl.col(f"{campo}_c").fill_null("") != "")
                        & (pl.col(campo) != pl.col(f"{campo}_c"))
                    )
                    if div.height:
                        saidas.append(
                            div.select(
                                pl.lit(nome).alias("entidade"),
                                pl.col("_chave").alias("chave"),
                                pl.col("_estab").alias("cnpj_estab"),
                                pl.col(cfg.rotulo).alias("rotulo"),
                                pl.lit(campo).alias("campo"),
                                pl.lit("efd_icms_ipi x efd_contribuicoes").alias("tipo"),
                                pl.col("competencia").alias("competencia_anterior"),
                                pl.col(campo).alias("valor_anterior"),
                                pl.col("competencia"),
                                pl.col(f"{campo}_c").alias("valor_novo"),
                                pl.lit(campo in CAMPOS_FISCAIS).alias("fiscal"),
                                pl.lit("divergencia").alias("natureza"),
                            )
                        )
        conn.execute("DELETE FROM mudancas")
        if saidas:
            todas = pl.concat(saidas, how="vertical").cast(_MUDANCAS_SCHEMA)  # type: ignore[arg-type]
            conn.register("_mud", todas.to_arrow())
            conn.execute("INSERT INTO mudancas SELECT * FROM _mud")
            conn.unregister("_mud")

    # ---- leitura ------------------------------------------------------------------------ #

    def resumo(self) -> dict[str, Any]:
        with self._conn(read_only=True) as conn:
            arquivos = _tabela(
                conn,
                """
                SELECT a.*, (v.sha IS NOT NULL) AS vigente FROM arquivos a
                LEFT JOIN arquivos_vigentes v USING (sha)
                ORDER BY a.cnpj, a.competencia, a.tipo, a.nome
                """,
            )
            cobertura = conn.execute(
                """
                SELECT e.cnpj, any_value(e.nome) AS nome, e.competencia,
                       list(DISTINCT e.tipo ORDER BY e.tipo) AS tipos
                FROM estabelecimentos e JOIN arquivos_vigentes a USING (sha)
                GROUP BY e.cnpj, e.competencia ORDER BY e.cnpj, e.competencia
                """
            ).fetchall()
            contagens = {}
            for nome, cfg in ENTIDADES.items():
                chave = ", ".join(f"t.{c}" for c in cfg.chave)
                r = conn.execute(
                    f"SELECT count(*) FROM (SELECT DISTINCT {chave} FROM {cfg.tabela} t "
                    "JOIN arquivos_vigentes a USING (sha))"
                ).fetchall()
                contagens[nome] = int(r[0][0])
            mud = conn.execute(
                "SELECT natureza, fiscal, count(*) FROM mudancas GROUP BY ALL"
            ).fetchall()
            disponiveis, sem_linhas = self._disponiveis(conn)
            consolidacao = self._consolidacao_info(conn)
        competencias = sorted({c[2] for c in cobertura})
        return {
            "arquivos": arquivos.to_dicts(),
            "cobertura": [
                {"cnpj": c[0], "nome": c[1], "competencia": c[2], "tipos": list(c[3])}
                for c in cobertura
            ],
            "competencias": competencias,
            "contagens": contagens,
            "mudancas": sum(int(m[2]) for m in mud if m[0] == "mudanca"),
            "mudancas_fiscais": sum(int(m[2]) for m in mud if m[0] == "mudanca" and m[1]),
            "divergencias": sum(int(m[2]) for m in mud if m[0] == "divergencia"),
            "registros_disponiveis": disponiveis,
            "arquivos_sem_registros": sem_linhas,
            "consolidacao": consolidacao,
        }

    # ---- registros consolidados numa tabela única (0.3.8) ----------------------------------- #

    @staticmethod
    def _disponiveis(conn: duckdb.DuckDBPyConnection) -> tuple[list[dict[str, Any]], int]:
        """Registros com conteúdo nos arquivos vigentes (o que dá para consolidar) e quantos
        arquivos vigentes entraram sem as linhas guardadas (de uma versão anterior)."""
        linhas = conn.execute(
            """
            SELECT l.registro, a.tipo, count(DISTINCT l.sha) AS arquivos, count(*) AS linhas
            FROM linhas l JOIN arquivos_vigentes a USING (sha)
            GROUP BY l.registro, a.tipo ORDER BY l.registro, a.tipo DESC
            """
        ).fetchall()
        por_reg: dict[str, dict[str, Any]] = {}
        for reg, tipo, arquivos, n in linhas:
            item = por_reg.setdefault(
                str(reg),
                {
                    "registro": str(reg),
                    "nome": nome_registro(str(reg)),
                    "bloco": str(reg)[0],
                    "escrituracoes": [],
                    "arquivos": 0,
                    "linhas": 0,
                },
            )
            item["escrituracoes"].append(TIPO_SPED.get(str(tipo), str(tipo)))
            item["arquivos"] += int(arquivos)
            item["linhas"] += int(n)
        sem = conn.execute(
            "SELECT count(*) FROM arquivos_vigentes WHERE sha NOT IN (SELECT sha FROM linhas_lidas)"
        ).fetchall()[0][0]
        return list(por_reg.values()), int(sem)

    @staticmethod
    def _consolidacao_info(conn: duckdb.DuckDBPyConnection) -> dict[str, Any] | None:
        linhas = conn.execute(
            "SELECT registro, linhas_origem, linhas, duplicadas, escrituracoes, gerado_em "
            "FROM consolidacao ORDER BY registro"
        ).fetchall()
        if not linhas:
            return None
        bases = [
            {
                "registro": str(r[0]),
                "nome": nome_registro(str(r[0])),
                "linhas_origem": int(r[1]),
                "linhas": int(r[2]),
                "duplicadas": int(r[3]),
                "escrituracoes": [e for e in str(r[4] or "").split("|") if e],
            }
            for r in linhas
        ]
        return {
            "registros": [b["registro"] for b in bases],
            "bases": bases,
            "linhas": sum(b["linhas"] for b in bases),
            "linhas_origem": sum(b["linhas_origem"] for b in bases),
            "duplicadas": sum(b["duplicadas"] for b in bases),
            "gerado_em": str(linhas[0][5]),
        }

    def consolidacao(self) -> dict[str, Any] | None:
        """Os registros escolhidos e o que entrou de cada um (None = nada consolidado)."""
        with self._conn(read_only=True) as conn:
            return self._consolidacao_info(conn)

    def consolidar(self, registros: Iterable[str]) -> dict[str, Any] | None:
        """Junta os registros escolhidos numa tabela única; lista vazia desfaz a consolidação."""
        pedidos = normalizar(registros)
        with self._conn() as conn:
            if pedidos:
                disponiveis = {d["registro"] for d in self._disponiveis(conn)[0]}
                fora = [r for r in pedidos if r not in disponiveis]
                if fora:
                    raise ValueError(
                        f"Os arquivos da base não têm linhas do(s) registro(s) {', '.join(fora)}."
                    )
            self._montar_consolidado(conn, pedidos)
            return self._consolidacao_info(conn)

    def _refazer_consolidacao(self, conn: duckdb.DuckDBPyConnection) -> None:
        """Arquivos mudaram: a tabela consolidada é refeita com os mesmos registros escolhidos."""
        registros = [
            str(r[0]) for r in conn.execute("SELECT registro FROM consolidacao").fetchall()
        ]
        if registros:
            self._montar_consolidado(conn, sorted(registros))

    def _montar_consolidado(self, conn: duckdb.DuckDBPyConnection, registros: list[str]) -> None:
        conn.execute("DELETE FROM consolidacao")
        conn.execute("DROP TABLE IF EXISTS consolidado")
        if not registros:
            return
        lista = ", ".join(f"'{r}'" for r in registros)  # códigos já validados (4 caracteres)

        def linhas_de(tipo: str, _regs: list[str]) -> pl.DataFrame:
            return _tabela(
                conn,
                f"""
                WITH v AS (SELECT sha FROM arquivos_vigentes WHERE tipo = ?),
                sel AS (SELECT l.* FROM linhas l JOIN v USING (sha) WHERE l.registro IN ({lista})),
                pais AS (
                    SELECT p.* FROM linhas p
                    JOIN (SELECT DISTINCT sha, pai FROM sel WHERE pai IS NOT NULL) k
                      ON p.sha = k.sha AND p.linha = k.pai
                ),
                cad AS (
                    SELECT l.* FROM linhas l JOIN v USING (sha)
                    WHERE l.registro IN ('0150', '0200', '0500')
                )
                SELECT * FROM (SELECT * FROM sel UNION SELECT * FROM pais UNION SELECT * FROM cad)
                ORDER BY sha, linha
                """,
                [tipo],
            )

        vigentes = _tabela(conn, "SELECT sha, tipo, competencia FROM arquivos_vigentes")
        filiais = _tabela(
            conn,
            "SELECT DISTINCT e.sha, e.cnpj AS estab, e.uf, e.cod_mun FROM estabelecimentos e "
            "JOIN arquivos_vigentes a USING (sha)",
        ).unique(subset=["sha", "estab"], keep="first", maintain_order=True)
        res = consolidar(registros, linhas_de, vigentes, filiais)
        agora = datetime.now(UTC).isoformat(timespec="seconds")
        for b in res.bases:
            conn.execute(
                "INSERT INTO consolidacao VALUES (?, ?, ?, ?, ?, ?)",
                [
                    b.registro,
                    b.linhas_origem,
                    b.linhas,
                    b.duplicadas,
                    "|".join(b.escrituracoes),
                    agora,
                ],
            )
        if res.tabela.width:
            conn.register("_cons", res.tabela.to_arrow())
            try:
                conn.execute("CREATE TABLE consolidado AS SELECT * FROM _cons")
            finally:
                conn.unregister("_cons")

    def _colunas_consolidado(self, conn: duckdb.DuckDBPyConnection) -> list[str]:
        return [
            str(c[0])
            for c in conn.execute(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_name = 'consolidado' ORDER BY ordinal_position"
            ).fetchall()
        ]

    def listar_consolidado(
        self,
        busca: str = "",
        base: str = "",
        offset: int = 0,
        limit: int = 100,
        revelar: bool = False,
    ) -> dict[str, Any]:
        """Uma página da tabela consolidada (busca em todas as colunas, filtro por Base)."""
        with self._conn(read_only=True) as conn:
            nomes = self._colunas_consolidado(conn)
            if not nomes:
                raise KeyError("Nenhum registro consolidado: escolha os registros primeiro.")
            filtros, params = ["1=1"], []
            if base:
                filtros.append('"Base" = ?')
                params.append(base)
            if busca.strip():
                texto = ", ".join(f'CAST("{c}" AS VARCHAR)' for c in nomes)
                filtros.append(f"lower(concat_ws('|', {texto})) LIKE ?")
                params.append(f"%{busca.strip().lower()}%")
            where = " AND ".join(filtros)
            total = conn.execute(
                f"SELECT count(*) FROM consolidado WHERE {where}", params
            ).fetchall()[0][0]
            df = _tabela(
                conn,
                f"SELECT * FROM consolidado WHERE {where} LIMIT ? OFFSET ?",
                [*params, limit, offset],
            )
        df = self._mascarar_consolidado(df, revelar)
        usadas = [c for c in nomes if c in df.columns]
        return {
            "colunas": [descrever_coluna(c) for c in usadas],
            "total": int(total),
            "itens": df.to_dicts(),
        }

    @staticmethod
    def _mascarar_consolidado(df: pl.DataFrame, revelar: bool) -> pl.DataFrame:
        if revelar:
            return df
        return df.with_columns(
            pl.col(c).map_elements(lambda v: mask_cpf(v), return_dtype=pl.String)
            for c in colunas_pessoais(df.columns)
        )

    def tabela_consolidada(self, revelar: bool = False) -> pl.DataFrame:
        """A tabela consolidada inteira (para CSV e Data Lake), na ordem em que foi montada."""
        with self._conn(read_only=True) as conn:
            if not self._colunas_consolidado(conn):
                return pl.DataFrame()
            df = _tabela(conn, "SELECT * FROM consolidado")
        return self._mascarar_consolidado(df.select(ordem_colunas(df.columns)), revelar)

    def exportar_consolidado_csv(self, revelar: bool = False) -> str:
        """Tabela consolidada em CSV (;) com vírgula decimal, como o Excel em português espera."""
        df = self.tabela_consolidada(revelar)
        if df.height == 0:
            return ""
        numericas = [
            c for c, t in df.schema.items() if t.is_numeric() and c not in ("Ano", "Linhas_Origem")
        ]
        df = df.with_columns(
            pl.col(c).cast(pl.String).str.replace(".", ",", literal=True) for c in numericas
        )
        return df.write_csv(separator=";")

    def listar(
        self,
        entidade: str,
        busca: str = "",
        cnpj_estab: str = "",
        tipo_item: str = "",
        so_mudancas: bool = False,
        offset: int = 0,
        limit: int = 100,
        revelar: bool = False,
    ) -> dict[str, Any]:
        """Versão mais recente de cada cadastro, com a primeira e a última competência e o número
        de mudanças. A escrituração EFD ICMS/IPI tem preferência na mesma competência."""
        cfg = ENTIDADES[entidade]
        chave_txt = " || '|' || ".join(f"coalesce(t.{c}, '')" for c in cfg.chave)
        filtros = ["1=1"]
        params: list[Any] = []
        if busca.strip():
            termo = f"%{busca.strip().lower()}%"
            filtros.append("(" + " OR ".join(f"lower(u.{c}) LIKE ?" for c in cfg.busca) + ")")
            params += [termo] * len(cfg.busca)
        if cnpj_estab and "cnpj_estab" in cfg.chave:
            filtros.append("u.cnpj_estab = ?")
            params.append(cnpj_estab)
        if tipo_item and entidade == "produtos":
            filtros.append("u.tipo_item = ?")
            params.append(tipo_item)
        if so_mudancas:
            filtros.append("coalesce(m.n, 0) > 0")
        where = " AND ".join(filtros)
        sql = f"""
            WITH v AS (
                SELECT t.*, {chave_txt} AS _chave FROM {cfg.tabela} t
                JOIN arquivos_vigentes a USING (sha)
            ), agg AS (
                SELECT _chave, min(competencia) AS primeira, max(competencia) AS ultima,
                       count(DISTINCT competencia) AS n_competencias,
                       list(DISTINCT tipo ORDER BY tipo) AS tipos
                FROM v GROUP BY _chave
            ), u AS (
                SELECT * EXCLUDE (rn) FROM (
                    SELECT v.*, row_number() OVER (
                        PARTITION BY _chave
                        ORDER BY competencia DESC, (tipo = 'efd_icms_ipi') DESC, sha
                    ) AS rn FROM v
                ) WHERE rn = 1
            ), m AS (
                SELECT chave, count(*) AS n, bool_or(fiscal) AS fiscal FROM mudancas
                WHERE entidade = '{entidade}' GROUP BY chave
            )
            SELECT u.* EXCLUDE (sha), agg.primeira, agg.ultima, agg.n_competencias, agg.tipos,
                   coalesce(m.n, 0) AS n_mudancas, coalesce(m.fiscal, false) AS mudanca_fiscal
            FROM u JOIN agg USING (_chave) LEFT JOIN m ON m.chave = u._chave
            WHERE {where}
        """
        with self._conn(read_only=True) as conn:
            total = conn.execute(f"SELECT count(*) FROM ({sql})", params).fetchall()[0][0]
            linhas = _tabela(
                conn,
                f"SELECT * FROM ({sql}) ORDER BY mudanca_fiscal DESC, n_mudancas DESC, _chave "
                "LIMIT ? OFFSET ?",
                [*params, limit, offset],
            )
        return {
            "total": int(total),
            "itens": [self._protegido(r, revelar) for r in linhas.to_dicts()],
        }

    def historico(self, entidade: str, chave: str, revelar: bool = False) -> dict[str, Any]:
        cfg = ENTIDADES[entidade]
        chave_txt = " || '|' || ".join(f"coalesce(t.{c}, '')" for c in cfg.chave)
        with self._conn(read_only=True) as conn:
            linhas = _tabela(
                conn,
                f"""
                SELECT t.*, a.nome AS arquivo, (v.sha IS NOT NULL) AS vigente
                FROM {cfg.tabela} t JOIN arquivos a USING (sha)
                LEFT JOIN arquivos_vigentes v USING (sha)
                WHERE {chave_txt} = ? ORDER BY t.competencia, t.tipo, a.nome
                """,
                [chave],
            )
            mudancas = _tabela(
                conn,
                "SELECT * FROM mudancas WHERE entidade = ? AND chave = ? "
                "ORDER BY competencia, campo",
                [entidade, chave],
            )
            alteracoes: list[dict[str, Any]] = []
            if entidade == "produtos":
                estab, _, item = chave.partition("|")
                alteracoes = _tabela(
                    conn,
                    """
                    SELECT DISTINCT t.competencia, t.tipo, t.descr_ant_item, t.dt_ini, t.dt_fim,
                           t.cod_ant_item
                    FROM alteracoes_item t JOIN arquivos_vigentes a USING (sha)
                    WHERE t.cnpj_estab = ? AND t.cod_item = ? ORDER BY t.dt_ini, t.competencia
                    """,
                    [estab, item],
                ).to_dicts()
        if linhas.height == 0:
            raise KeyError("Cadastro não encontrado na base.")
        return {
            "versoes": [self._protegido(r, revelar) for r in linhas.drop("sha").to_dicts()],
            "mudancas": [self._mudanca_protegida(r, revelar) for r in mudancas.to_dicts()],
            "alteracoes_0205": alteracoes,
        }

    def mudancas(
        self,
        entidade: str = "",
        cnpj_estab: str = "",
        natureza: str = "",
        so_fiscais: bool = False,
        offset: int = 0,
        limit: int = 200,
        revelar: bool = False,
    ) -> dict[str, Any]:
        filtros = ["1=1"]
        params: list[Any] = []
        for col, val in (
            ("entidade", entidade),
            ("cnpj_estab", cnpj_estab),
            ("natureza", natureza),
        ):
            if val:
                filtros.append(f"{col} = ?")
                params.append(val)
        if so_fiscais:
            filtros.append("fiscal")
        where = " AND ".join(filtros)
        with self._conn(read_only=True) as conn:
            total = conn.execute(f"SELECT count(*) FROM mudancas WHERE {where}", params).fetchall()
            linhas = _tabela(
                conn,
                f"SELECT * FROM mudancas WHERE {where} "
                "ORDER BY fiscal DESC, competencia DESC, entidade, chave, campo LIMIT ? OFFSET ?",
                [*params, limit, offset],
            )
        return {
            "total": int(total[0][0]),
            "itens": [self._mudanca_protegida(r, revelar) for r in linhas.to_dicts()],
        }

    def por_competencia(self, entidade: str, revelar: bool = False) -> pl.DataFrame:
        """Todas as versões de cada cadastro, competência a competência (só arquivos vigentes),
        com o nome do arquivo de origem. CPF mascarado. Ordem estável (Data Lake, 0.3.4)."""
        cfg = ENTIDADES[entidade]
        ordem = ", ".join(f"t.{c}" for c in (*cfg.chave, "competencia", "tipo"))
        with self._conn() as conn:
            df = _tabela(
                conn,
                f"SELECT t.* EXCLUDE (sha), a.nome AS arquivo FROM {cfg.tabela} t "
                f"JOIN arquivos_vigentes a USING (sha) ORDER BY {ordem}, a.nome",
            )
        if "cpf" in df.columns and not revelar:
            df = df.with_columns(
                pl.col("cpf").map_elements(lambda v: mask_cpf(v), return_dtype=pl.String)
            )
        return df

    def arquivos(self) -> list[dict[str, Any]]:
        """Arquivos da base (com o SHA-256), em ordem estável."""
        with self._conn() as conn:
            df = _tabela(
                conn,
                "SELECT a.*, (v.sha IS NOT NULL) AS vigente FROM arquivos a "
                "LEFT JOIN arquivos_vigentes v USING (sha) "
                "ORDER BY a.cnpj, a.competencia, a.tipo, a.nome",
            )
        return df.to_dicts()

    def exportar_csv(self, entidade: str, revelar: bool = False, **filtros: Any) -> str:
        """Todos os cadastros consolidados da entidade (com os filtros da tela) em CSV (;)."""
        dados = self.listar(entidade, offset=0, limit=10_000_000, revelar=revelar, **filtros)
        if not dados["itens"]:
            return ""
        df = pl.DataFrame(dados["itens"]).drop("_chave", strict=False)
        df = df.with_columns(pl.col("tipos").list.join(", ")) if "tipos" in df.columns else df
        return df.write_csv(separator=";")

    # ---- privacidade -------------------------------------------------------------------- #

    @staticmethod
    def _protegido(r: dict[str, Any], revelar: bool) -> dict[str, Any]:
        if not revelar and r.get("cpf"):
            r["cpf"] = mask_cpf(r["cpf"])
        return r

    @staticmethod
    def _mudanca_protegida(r: dict[str, Any], revelar: bool) -> dict[str, Any]:
        if not revelar and r.get("campo") == "cpf":
            r["valor_anterior"] = mask_cpf(r.get("valor_anterior"))
            r["valor_novo"] = mask_cpf(r.get("valor_novo"))
        return r


def arquivos_da_pasta(pasta: Path) -> list[Path]:
    """Arquivos .txt da pasta e subpastas (o SPED costuma vir separado por mês), em ordem."""
    if not pasta.is_dir():
        raise FileNotFoundError("Pasta não encontrada.")
    achados = sorted(p for p in pasta.rglob("*") if p.is_file() and p.suffix.lower() == ".txt")
    if len(achados) > MAX_ARQUIVOS_PASTA:
        raise ValueError(
            f"A pasta tem {len(achados)} arquivos .txt; o limite é {MAX_ARQUIVOS_PASTA} por vez."
        )
    return achados
