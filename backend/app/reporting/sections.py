"""Seções configuráveis do Dossiê (Spec 0008, H9).

O catálogo lista apenas o que o Dossiê já produz; o usuário escolhe quais entram na saída (HTML,
Markdown e PDF). O cabeçalho (empresa, emissão) e o rodapé sempre aparecem.

A escolha fica salva no próprio fluxo, na configuração da caixa "Gerar relatório"
(``config["secoes"]``), e pode ser sobrescrita ao regenerar o Dossiê.
"""

from __future__ import annotations

from collections.abc import Iterable

from pydantic import BaseModel

from app.domain.models import GraphDefinition


class DossierSection(BaseModel):
    id: str
    titulo: str
    descricao: str


DOSSIER_SECTIONS: tuple[DossierSection, ...] = (
    DossierSection(
        id="indicadores",
        titulo="Indicadores principais",
        descricao="Base de cálculo, imposto destacado, esperado e diferença, em destaque no topo.",
    ),
    DossierSection(
        id="graficos",
        titulo="Gráficos",
        descricao="Resultado das conferências, onde está a diferença e caminho dos dados.",
    ),
    DossierSection(
        id="raiox",
        titulo="Caminho do dinheiro (Raio-X)",
        descricao="O valor das notas dividido em mercadoria e impostos, com a situação de cada "
        "conferência e exemplos de como está e como deveria ser.",
    ),
    DossierSection(
        id="oportunidades",
        titulo="Oportunidades fiscais",
        descricao="Oportunidades compatíveis com o perfil da empresa, com a base legal.",
    ),
    DossierSection(
        id="memoria_calculo",
        titulo="Memória de cálculo",
        descricao="A conta do imposto item a item.",
    ),
    DossierSection(
        id="etapas",
        titulo="Etapas da revisão",
        descricao="Quanto entrou, seguiu e foi separado em cada ferramenta do fluxo.",
    ),
    DossierSection(
        id="rota",
        titulo="Rota de tratamento",
        descricao="De onde vieram os dados e o que cada ferramenta fez com eles.",
    ),
    DossierSection(
        id="tabelas_tratadas",
        titulo="Tabelas tratadas",
        descricao="Tabelas salvas no Data Lake nesta análise.",
    ),
    DossierSection(
        id="glossario",
        titulo="Glossário",
        descricao="Os termos técnicos usados na análise, explicados.",
    ),
    DossierSection(
        id="exclusoes",
        titulo="Registros separados",
        descricao="Amostra da Trilha de Exclusões, com o motivo de cada registro.",
    ),
    DossierSection(
        id="integridade",
        titulo="Integridade dos documentos",
        descricao="Achados do check-up de integridade das notas.",
    ),
    DossierSection(
        id="fundamentacao",
        titulo="Fundamentação legal",
        descricao="Os dispositivos legais das regras aplicadas.",
    ),
)
SECTION_IDS: frozenset[str] = frozenset(s.id for s in DOSSIER_SECTIONS)


def validate_sections(secoes: Iterable[str]) -> list[str]:
    """Mantém a ordem do catálogo e recusa identificadores desconhecidos."""
    pedidas = set(secoes)
    desconhecidas = sorted(pedidas - SECTION_IDS)
    if desconhecidas:
        raise ValueError(f"Seções do Dossiê desconhecidas: {', '.join(desconhecidas)}.")
    return [s.id for s in DOSSIER_SECTIONS if s.id in pedidas]


def resolve_sections(
    secoes: Iterable[str] | None, graph: GraphDefinition | None = None
) -> frozenset[str]:
    """Seções que entram no Dossiê: as pedidas; senão, as salvas na caixa do fluxo; senão, todas."""
    if secoes is None and graph is not None:
        for node in graph.nodes:
            if node.type == "dossier_export" and isinstance(node.config.get("secoes"), list):
                secoes = [str(s) for s in node.config["secoes"]]
                break
    if secoes is None:
        return SECTION_IDS
    return frozenset(validate_sections(secoes))
