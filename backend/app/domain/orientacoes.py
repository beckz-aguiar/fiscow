"""Orientações didáticas por tipo de diferença do Raio-X (Spec 0017, H6.5; T-023).

Texto de apoio, com a fonte, para o usuário entender como cada situação costuma ser resolvida.
Não é parecer: cada orientação termina pedindo a confirmação com o contador. Usado pela tela
(rota ``/api/raiox/orientacoes``) e pelo Dossiê, para que os dois digam a mesma coisa.
"""

from __future__ import annotations

from pydantic import BaseModel


class Fonte(BaseModel):
    titulo: str
    url: str


class Orientacao(BaseModel):
    situacao: str
    titulo: str
    texto: str
    fontes: list[Fonte]


_CONFAZ = "https://www.confaz.fazenda.gov.br"
_NFE = "https://www.nfe.fazenda.gov.br"
_PLANALTO_CTN = "https://www.planalto.gov.br/ccivil_03/leis/l5172compilado.htm"
_RFB = "https://normas.receita.fazenda.gov.br"

ORIENTACOES: tuple[Orientacao, ...] = (
    Orientacao(
        situacao="a_menos",
        titulo="Imposto destacado a menos: como costuma ser acertado",
        texto=(
            "Em geral, a diferença é acertada com uma nota fiscal complementar do imposto "
            '(a NF-e com finalidade "complementar") e o recolhimento da diferença, com os '
            "acréscimos se estiver fora do prazo. A Carta de Correção não serve para isso: "
            "ela não pode alterar a base de cálculo, a alíquota nem o valor do imposto. "
            "Antes, confira se um benefício fiscal ou uma redução de base explica a "
            "diferença. Confirme o caso com o seu contador."
        ),
        fontes=[
            Fonte(
                titulo="Convênio SINIEF s/nº de 1970, art. 7º, § 1º-A (Carta de Correção)",
                url=_CONFAZ,
            ),
            Fonte(
                titulo="Manual de Orientação do Contribuinte da NF-e (finalidade da nota)",
                url=_NFE,
            ),
        ],
    ),
    Orientacao(
        situacao="a_mais",
        titulo="Imposto destacado a mais: o que pode ser recuperado",
        texto=(
            "Quem emitiu a nota e pagou imposto a mais pode pedir a restituição ou a "
            "compensação, dentro do prazo da lei. Nos tributos repassados no preço, como o "
            "ICMS, a restituição exige provar que o encargo não foi transferido ao comprador, "
            "ou ter a autorização dele. Para quem comprou, o crédito costuma se limitar ao "
            "valor correto. Confirme o caso com o seu contador."
        ),
        fontes=[
            Fonte(titulo="Código Tributário Nacional, arts. 165 e 166", url=_PLANALTO_CTN),
            Fonte(
                titulo="IN RFB nº 2.055/2021 (restituição e compensação de tributos federais)",
                url=_RFB,
            ),
        ],
    ),
    Orientacao(
        situacao="dados_insuficientes",
        titulo="Dados insuficientes: o que conferir",
        texto=(
            "Falta a base, a alíquota ou o valor do imposto na nota. Itens isentos ou com CST "
            "sem tributação não informam a base, e isso é esperado. Se o campo deveria estar "
            "preenchido, a nota pode precisar de correção. Confirme o caso com o seu contador."
        ),
        fontes=[Fonte(titulo="Manual de Orientação do Contribuinte da NF-e", url=_NFE)],
    ),
    Orientacao(
        situacao="fora_vigencia",
        titulo="Fora da vigência: o que conferir",
        texto=(
            "A nota é de uma data em que a regra não valia. Confira a data de emissão ou "
            "cadastre, em Regras tributárias, a regra que valia na época, com a base legal e "
            "a fonte."
        ),
        fontes=[],
    ),
)


def orientacao(situacao: str) -> Orientacao | None:
    return next((o for o in ORIENTACOES if o.situacao == situacao), None)
