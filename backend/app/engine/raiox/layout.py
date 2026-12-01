"""Layout determinístico do Sankey do Raio-X (Spec 0017, T-012).

Recebe as fatias de valor (``fatias.py``) já filtradas pelo escopo e devolve nós e faixas com
coordenadas prontas para desenhar, na tela e no Dossiê (o mesmo cálculo serve aos dois).

* 4 colunas fixas: agrupamento → composição → tributo → situação.
* Ordem explícita em cada coluna (valor decrescente na coluna 0; ordem fixa nas demais), desempate
  pelo identificador: o mesmo lote sempre gera o mesmo desenho.
* A largura de cada faixa é proporcional ao valor, com a mesma escala em todas as colunas.
* Identidades estáveis (``g:``, ``c:``, ``t:``, ``s:``): "Como está" e "Como deveria ser" têm os
  mesmos nós e faixas, o que permite animar a troca entre os cenários.
* Colunas com muitas categorias juntam as menores em "Outros" (a coluna 0 é a única que cresce).
"""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from typing import Any, Literal

import polars as pl
from pydantic import BaseModel, Field

from app.domain.composicao import COMPONENTES
from app.engine.raiox.fatias import ACRESCIMOS, POR_DENTRO, POR_FORA, SITUACOES

Cenario = Literal["declarado", "esperado", "comparar"]
Agrupamento = Literal["operacao", "produto", "ncm", "nota", "cliente", "uf_dest", "item"]

LARGURA = 1180.0  # espaço para os rótulos da coluna de situação (sem cortar)
ALTURA = 560.0
LARGURA_NO = 12.0
ESPACO = 10.0
COLUNAS_X = (170.0, 430.0, 690.0, 930.0)
MAX_GRUPOS = 12

ROTULO_SITUACAO = {
    "conforme": "Conforme",
    "a_mais": "Imposto a mais",
    "a_menos": "Imposto a menos",
    "dados_insuficientes": "Dados insuficientes",
    "fora_vigencia": "Fora da vigência",
    "sem_regra": "Sem regra",
    "aguardando_regime": "Aguardando o regime",
    "recolhido_das": "Recolhido no DAS",
}
_ROTULO_COMP = {c.id: c.rotulo for c in COMPONENTES}
_ROTULO_COMP.update(
    {
        "mercadoria": "Mercadoria",
        "sem_tributos": "Valor sem tributos",
        "nao_explicado": "Não explicado",
        "servicos": "Serviços",
    }
)
_TIPOS: dict[int, Literal["composicao", "tributo", "situacao"]] = {
    1: "composicao",
    2: "tributo",
    3: "situacao",
}
ORDEM_C1 = ["mercadoria", *POR_FORA, *ACRESCIMOS, "servicos", "nao_explicado"]
ORDEM_C2 = [f"t:{x}" for x in (*POR_DENTRO, "sem_tributos", *POR_FORA)]


class RegraRef(BaseModel):
    node_id: str
    pack_id: str
    rule_id: str
    titulo: str
    dispositivo_legal: str
    valor: Decimal


class SankeyNo(BaseModel):
    id: str
    coluna: int
    rotulo: str
    tipo: Literal["grupo", "outros", "composicao", "tributo", "situacao"]
    valor: Decimal
    valor_declarado: Decimal
    valor_esperado: Decimal
    x: float
    y: float
    largura: float
    altura: float
    situacao: str | None = None
    #: Para nós da coluna 0: o filtro que "entra" neste grupo (trilha de navegação)
    filtro: dict[str, str] | None = None
    regras: list[RegraRef] = Field(default_factory=list)
    #: Origem do valor no Guia SPED, quando a entrada é o SPED: {sped, registro, campo} (H7.5)
    campo_guia: dict[str, str] | None = None


class SankeyFaixa(BaseModel):
    id: str
    origem: str
    destino: str
    valor: Decimal
    valor_declarado: Decimal
    valor_esperado: Decimal
    x0: float
    y0: float
    x1: float
    y1: float
    espessura: float
    situacao: str | None = None
    regras: list[RegraRef] = Field(default_factory=list)


class SankeyResumo(BaseModel):
    total: Decimal
    tributos_declarados: Decimal
    tributos_esperados: Decimal
    a_regularizar: Decimal
    a_recuperar: Decimal
    por_situacao: dict[str, Decimal]
    itens: int
    notas: int
    nao_explicado: Decimal
    informativos: dict[str, Decimal]


class SankeyLayout(BaseModel):
    largura: float
    altura: float
    cenario: Cenario
    agrupamento: Agrupamento
    nos: list[SankeyNo]
    faixas: list[SankeyFaixa]
    resumo: SankeyResumo


def _grupo(row: dict[str, Any], agrupamento: Agrupamento) -> tuple[str, str, dict[str, str]]:
    """(chave, rótulo, filtro) do grupo de uma fatia."""
    chave_nfe = str(row["chave_nfe"])
    nota_label = f"NF {row.get('numero_nf')}"
    if agrupamento == "operacao":
        v = str(row["operacao"])
        return v, v, {"campo": "operacao", "valor": v}
    if agrupamento == "nota":
        return chave_nfe, nota_label, {"campo": "chave_nfe", "valor": chave_nfe}
    if agrupamento == "item":
        if not row.get("n_item"):
            return (
                f"{chave_nfe}#0",
                f"{nota_label} · nota",
                {"campo": "chave_nfe", "valor": chave_nfe},
            )
        k = f"{chave_nfe}#{row['n_item']}"
        return k, f"{nota_label} · item {row['n_item']}", {"campo": "item", "valor": k}
    if agrupamento == "produto":
        if not row.get("c_prod"):
            return "_nota", "Da nota (serviços, sem item)", {"campo": "c_prod", "valor": ""}
        v = str(row["c_prod"])
        return v, f"{row.get('x_prod') or v} ({v})", {"campo": "c_prod", "valor": v}
    campo = {"ncm": "ncm", "cliente": "cliente", "uf_dest": "uf_dest"}[agrupamento]
    v = str(row.get(campo) or "")
    rotulo = v or "Não informado"
    if agrupamento == "ncm" and not v:
        rotulo = "Da nota (sem NCM)"
    return v or "_vazio", rotulo, {"campo": campo, "valor": v}


Trio = tuple[Decimal, Decimal, Decimal]  # (valor do cenário, declarado, esperado)
_ZERO: Trio = (Decimal(0), Decimal(0), Decimal(0))


def _soma(alvo: dict[Any, Trio], k: Any, v: Trio) -> None:
    a = alvo.get(k, _ZERO)
    alvo[k] = (a[0] + v[0], a[1] + v[1], a[2] + v[2])


def _d(v: Any) -> Decimal:
    return v if isinstance(v, Decimal) else Decimal(str(v or 0))


_COMP = {c.id: c for c in COMPONENTES}


def _campo_guia(no_id: str, fonte_sped: str | None) -> dict[str, str] | None:
    """Campo do Guia SPED de onde vem o valor de um nó de composição ou de tributo."""
    if not fonte_sped or no_id[:2] not in {"c:", "t:"}:
        return None
    comp = _COMP.get(no_id[2:])
    if comp is None:
        return None
    if comp.sped_item:
        return {"sped": fonte_sped, "registro": "C170", "campo": comp.sped_item}
    if comp.sped_doc:
        return {"sped": fonte_sped, "registro": "C100", "campo": comp.sped_doc}
    return None


def calcular_layout(
    fatias: pl.DataFrame,
    agrupamento: Agrupamento = "operacao",
    cenario: Cenario = "declarado",
    fonte_sped: str | None = None,
) -> SankeyLayout:
    # "comparar": o valor das notas não muda (grupos, composição e tributos seguem o declarado);
    # só as faixas tributo → situação ganham a largura do maior entre declarado e esperado, para
    # a tela dividi-las em parte comum + diferença (a mais ou a menos)
    fluxo = fatias.filter(~pl.col("coluna1").str.starts_with("info:"))
    info = fatias.filter(pl.col("coluna1").str.starts_with("info:"))

    faixas_val: dict[tuple[str, str], Trio] = {}
    rotulos: dict[str, str] = {}
    filtros: dict[str, dict[str, str]] = {}
    regras_no: dict[str, dict[tuple[str, str, str], dict[str, Any]]] = defaultdict(dict)
    regras_faixa: dict[tuple[str, str], dict[tuple[str, str, str], dict[str, Any]]] = defaultdict(
        dict
    )
    situacao_no: dict[str, str] = {}

    for row in fluxo.iter_rows(named=True):
        decl, esp = _d(row["valor_declarado"]), _d(row["valor_esperado"])
        val = esp if cenario == "esperado" else decl
        trio = (val, decl, esp)
        trio_situacao = (max(decl, esp), decl, esp) if cenario == "comparar" else trio
        gk, gr, gf = _grupo(row, agrupamento)
        g, c1 = f"g:{gk}", f"c:{row['coluna1']}"
        rotulos[g], filtros[g] = gr, gf
        rotulos[c1] = _ROTULO_COMP.get(str(row["coluna1"]), str(row["coluna1"]))
        _soma(faixas_val, (g, c1), trio)
        c2 = row.get("coluna2")
        if c2:
            rotulos[c2] = _ROTULO_COMP.get(str(c2)[2:], str(c2)[2:])
            _soma(faixas_val, (c1, c2), trio)
            sit = row.get("situacao")
            if sit:
                s = f"s:{sit}"
                rotulos[s] = ROTULO_SITUACAO.get(str(sit), str(sit))
                situacao_no[s] = str(sit)
                _soma(faixas_val, (c2, s), trio_situacao)
                if row.get("regra_id"):
                    rk = (
                        str(row["regra_node_id"]),
                        str(row["regra_pack_id"]),
                        str(row["regra_id"]),
                    )
                    for destino in (regras_no[c2], regras_faixa[(c2, s)]):
                        r = destino.setdefault(
                            rk,
                            {
                                "node_id": rk[0],
                                "pack_id": rk[1],
                                "rule_id": rk[2],
                                "titulo": str(row.get("regra_titulo") or ""),
                                "dispositivo_legal": str(row.get("dispositivo_legal") or ""),
                                "valor": Decimal(0),
                            },
                        )
                        r["valor"] += val

    # Coluna 0 com muitas categorias: junta as menores em "Outros"
    grupos = sorted(
        {k[0] for k in faixas_val if k[0].startswith("g:")},
        key=lambda g: (-sum(v[0] for (o, _), v in faixas_val.items() if o == g), rotulos[g]),
    )
    if len(grupos) > MAX_GRUPOS:
        resto = set(grupos[MAX_GRUPOS - 1 :])
        novas: dict[tuple[str, str], Trio] = {}
        for (o, d), v in faixas_val.items():
            _soma(novas, ("g:_outros" if o in resto else o, d), v)
        faixas_val = novas
        rotulos["g:_outros"] = f"Outros ({len(resto)})"
        grupos = [*grupos[: MAX_GRUPOS - 1], "g:_outros"]

    faixas_val = {k: v for k, v in faixas_val.items() if v[0] > 0}
    # Valor de cada nó = o maior entre o que entra e o que sai (grupos só saem; situações só
    # recebem; composição e tributo têm os dois e, no fechamento, são iguais)
    entra: dict[str, Trio] = {}
    sai: dict[str, Trio] = {}
    for (o, d), v in faixas_val.items():
        _soma(sai, o, v)
        _soma(entra, d, v)
    nos_val: dict[str, Trio] = {
        no: max(entra.get(no, _ZERO), sai.get(no, _ZERO), key=lambda t: t[0])
        for no in set(entra) | set(sai)
    }

    colunas: list[list[str]] = [
        [g for g in grupos if nos_val.get(g, _ZERO)[0] > 0],
        [f"c:{c}" for c in ORDEM_C1 if nos_val.get(f"c:{c}", _ZERO)[0] > 0],
        [c for c in ORDEM_C2 if nos_val.get(c, _ZERO)[0] > 0],
        [f"s:{s}" for s in SITUACOES if nos_val.get(f"s:{s}", _ZERO)[0] > 0],
    ]
    escalas = [
        (ALTURA - (len(col) - 1) * ESPACO) / float(sum(nos_val[n][0] for n in col))
        for col in colunas
        if col
    ]
    escala = min(escalas) if escalas else 1.0

    nos: dict[str, SankeyNo] = {}
    for ci, col in enumerate(colunas):
        alturas = [max(float(nos_val[n][0]) * escala, 1.0) for n in col]
        y = (ALTURA - (sum(alturas) + ESPACO * max(len(col) - 1, 0))) / 2
        for n, h in zip(col, alturas, strict=True):
            val, decl, esp = nos_val[n]
            nos[n] = SankeyNo(
                id=n,
                coluna=ci,
                rotulo=rotulos[n],
                tipo=_TIPOS[ci] if ci else ("outros" if n == "g:_outros" else "grupo"),
                valor=val,
                valor_declarado=decl,
                valor_esperado=esp,
                x=COLUNAS_X[ci],
                y=round(y, 2),
                largura=LARGURA_NO,
                altura=round(h, 2),
                situacao=situacao_no.get(n),
                filtro=filtros.get(n),
                regras=[RegraRef(**r) for _, r in sorted(regras_no.get(n, {}).items())],
                campo_guia=_campo_guia(n, fonte_sped),
            )
            y += h + ESPACO

    # Faixas: empilhadas dentro de cada nó na ordem vertical da outra ponta
    saidas: dict[str, list[tuple[str, str]]] = defaultdict(list)
    entradas: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for k in faixas_val:
        if k[0] in nos and k[1] in nos:
            saidas[k[0]].append(k)
            entradas[k[1]].append(k)
    off_saida: dict[tuple[str, str], float] = {}
    off_entrada: dict[tuple[str, str], float] = {}
    for lista in saidas.values():
        acc = 0.0
        for k in sorted(lista, key=lambda k: (nos[k[1]].y, k[1])):
            off_saida[k] = acc
            acc += float(faixas_val[k][0]) * escala
    for lista in entradas.values():
        acc = 0.0
        for k in sorted(lista, key=lambda k: (nos[k[0]].y, k[0])):
            off_entrada[k] = acc
            acc += float(faixas_val[k][0]) * escala

    faixas: list[SankeyFaixa] = []
    for k in sorted(off_saida, key=lambda k: (nos[k[0]].coluna, nos[k[0]].y, nos[k[1]].y)):
        ori, dst = nos[k[0]], nos[k[1]]
        val, decl, esp = faixas_val[k]
        t = float(val) * escala
        faixas.append(
            SankeyFaixa(
                id=f"{k[0]}->{k[1]}",
                origem=k[0],
                destino=k[1],
                valor=val,
                valor_declarado=decl,
                valor_esperado=esp,
                x0=ori.x + ori.largura,
                y0=round(ori.y + off_saida[k] + t / 2, 2),
                x1=dst.x,
                y1=round(dst.y + off_entrada[k] + t / 2, 2),
                espessura=round(t, 2),
                situacao=dst.situacao,
                regras=[RegraRef(**r) for _, r in sorted(regras_faixa.get(k, {}).items())],
            )
        )

    return SankeyLayout(
        largura=LARGURA,
        altura=ALTURA,
        cenario=cenario,
        agrupamento=agrupamento,
        nos=sorted(nos.values(), key=lambda n: (n.coluna, n.y)),
        faixas=faixas,
        resumo=_resumo(fluxo, info),
    )


def _resumo(fluxo: pl.DataFrame, info: pl.DataFrame) -> SankeyResumo:
    def s(df: pl.DataFrame, col: str = "valor_declarado") -> Decimal:
        v = df[col].sum() if df.height else None
        return Decimal(str(v)) if v is not None else Decimal("0.00")

    trib = fluxo.filter(pl.col("situacao").is_not_null())
    por_sit = {
        sit: s(trib.filter(pl.col("situacao") == sit))
        for sit in SITUACOES
        if trib.filter(pl.col("situacao") == sit).height
    }
    menos = trib.filter(pl.col("situacao") == "a_menos")
    mais = trib.filter(pl.col("situacao") == "a_mais")
    itens = fluxo.filter(pl.col("n_item") > 0).select("chave_nfe", "n_item").unique().height
    return SankeyResumo(
        total=s(fluxo),  # cada fatia é uma parte do total: a soma fecha com a coluna 1
        tributos_declarados=s(trib),
        tributos_esperados=s(trib, "valor_esperado"),
        a_regularizar=s(menos, "valor_esperado") - s(menos),
        a_recuperar=s(mais) - s(mais, "valor_esperado"),
        por_situacao=por_sit,
        itens=itens,
        notas=fluxo.select("chave_nfe").unique().height,
        nao_explicado=s(fluxo.filter(pl.col("coluna1") == "nao_explicado")),
        informativos={
            "difal": s(info.filter(pl.col("coluna1") == "info:difal")),
            "ibs": s(info.filter(pl.col("coluna1").is_in(["info:ibs_uf", "info:ibs_mun"]))),
            "cbs": s(info.filter(pl.col("coluna1") == "info:cbs")),
        },
    )
