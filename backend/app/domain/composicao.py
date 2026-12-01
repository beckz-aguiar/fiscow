"""Componentes do valor de um documento fiscal e onde cada um está em cada fonte (Spec 0017).

Tabela declarativa usada pelo Raio-X do imposto para montar as fatias do Sankey a partir da NF-e
(colunas do leitor de XML) ou do SPED (campos do C170 e do documento pai C100). Sem I/O.

Natureza de cada componente (como entra no valor total da nota, regra W16-10 do Manual da NF-e):

* ``base``: o valor da mercadoria (``vProd``); os tributos "por dentro" estão contidos nele.
* ``por_dentro``: tributo já incluído no preço (ICMS, FCP, PIS, COFINS). Não soma ao total.
* ``por_fora``: tributo somado ao preço (IPI, ICMS-ST, FCP-ST, ICMS monofásico retido, II).
* ``acrescimo``: frete, seguro, outras despesas e serviços, somados ao total.
* ``deducao``: desconto e ICMS desonerado (este só quando ``indDeduzDeson = 1``).
* ``condicional``: PIS-ST e COFINS-ST, somados ao total só quando o indicador manda somar.
* ``informativo``: não altera o total (DIFAL, IBS/CBS no ano de teste de 2026).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Natureza = Literal[
    "base", "por_dentro", "por_fora", "acrescimo", "deducao", "condicional", "informativo"
]


@dataclass(frozen=True)
class Componente:
    id: str
    rotulo: str
    natureza: Natureza
    tributo: str | None
    #: Coluna do leitor de NF-e (``parsers/nfe_xml.py``)
    nfe: str | None
    #: Campo do item no SPED (registro C170, EFD ICMS/IPI e EFD-Contribuições)
    sped_item: str | None = None
    #: Campo do documento pai no SPED (registro C100), quando só existe no documento
    sped_doc: str | None = None


COMPONENTES: tuple[Componente, ...] = (
    Componente("mercadoria", "Mercadoria", "base", None, "v_prod", "VL_ITEM"),
    Componente("icms", "ICMS", "por_dentro", "ICMS", "v_icms", "VL_ICMS"),
    Componente("fcp", "Fundo de Combate à Pobreza", "por_dentro", "FCP", "v_fcp"),
    Componente("pis", "PIS", "por_dentro", "PIS", "v_pis", "VL_PIS"),
    Componente("cofins", "COFINS", "por_dentro", "COFINS", "v_cofins", "VL_COFINS"),
    Componente("icms_st", "ICMS-ST", "por_fora", "ICMS-ST", "v_icms_st", "VL_ICMS_ST"),
    Componente("fcp_st", "FCP-ST", "por_fora", "FCP-ST", "v_fcp_st"),
    Componente(
        "icms_mono_reten", "ICMS monofásico retido", "por_fora", "ICMS", "v_icms_mono_reten"
    ),
    Componente("ipi", "IPI", "por_fora", "IPI", "v_ipi", "VL_IPI"),
    Componente("ipi_devol", "IPI devolvido", "por_fora", "IPI", "v_ipi_devol"),
    Componente("ii", "Imposto de Importação", "por_fora", "II", "v_ii"),
    Componente("frete", "Frete", "acrescimo", None, "v_frete", sped_doc="VL_FRT"),
    Componente("seguro", "Seguro", "acrescimo", None, "v_seg", sped_doc="VL_SEG"),
    Componente("outras", "Outras despesas", "acrescimo", None, "v_outro", sped_doc="VL_OUT_DA"),
    Componente("servicos", "Serviços (ISSQN)", "acrescimo", None, "v_serv_cabecalho"),
    Componente("desconto", "Desconto", "deducao", None, "v_desc", "VL_DESC"),
    Componente("icms_deson", "ICMS desonerado", "deducao", "ICMS", "v_icms_deson"),
    Componente("pis_st", "PIS-ST", "condicional", "PIS", "v_pis_st", sped_doc="VL_PIS_ST"),
    Componente(
        "cofins_st", "COFINS-ST", "condicional", "COFINS", "v_cofins_st", sped_doc="VL_COFINS_ST"
    ),
    Componente("difal", "DIFAL (partilha do ICMS)", "informativo", "ICMS", "v_icms_uf_dest"),
    Componente("ibs_uf", "IBS (estadual)", "informativo", "IBS", "v_ibs_uf"),
    Componente("ibs_mun", "IBS (municipal)", "informativo", "IBS", "v_ibs_mun"),
    Componente("cbs", "CBS", "informativo", "CBS", "v_cbs"),
)


def componente(cid: str) -> Componente:
    for c in COMPONENTES:
        if c.id == cid:
            return c
    raise KeyError(cid)
