"""Executor do fluxo: ordem topológica determinística + etapas do registro (Spec 0016).

Cada tipo de etapa mora em ``app/engine/nodes/`` e se registra com ``@register``.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path

from app.config import ensure_runs_dir
from app.domain.models import (
    BrandTheme,
    CompanyProfile,
    EdgeDefinition,
    GraphDefinition,
    LegalCitation,
    NodeDefinition,
    NodePosition,
    RunFlowResponse,
)
from app.engine.dag import topological_sort_graph
from app.engine.manifest import build_manifest
from app.engine.nodes import RunContext, get_spec
from app.engine.nodes.base import validate_inputs
from app.engine.store import DuckDBAuditStore


def execute_graph(
    graph: GraphDefinition,
    brand_theme: BrandTheme | None = None,
    runs_dir: Path | None = None,
    run_id: str | None = None,
    lake_dir: str | None = None,
) -> RunFlowResponse:
    """Executa um grafo fiscal em ordem topológica determinística e persiste no DuckDB."""
    ordered_nodes, parents_map = topological_sort_graph(graph)
    # O Dossiê resume a análise inteira: roda por último (depois das tabelas tratadas),
    # desde que nenhuma caixa dependa dele. A ordem continua determinística.
    has_children = {edge.source for edge in graph.edges}
    final_nodes = [
        n for n in ordered_nodes if n.type == "dossier_export" and n.id not in has_children
    ]
    ordered_nodes = [n for n in ordered_nodes if n not in final_nodes] + final_nodes
    execution_order = [node.id for node in ordered_nodes]

    resolved_run_id = run_id or f"run_{uuid.uuid4().hex[:12]}"
    executed_at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    db_dir = ensure_runs_dir(runs_dir)
    db_path = db_dir / f"{resolved_run_id}.duckdb"

    validate_inputs(graph)

    with DuckDBAuditStore(db_path) as store:
        store.save_run_metadata(resolved_run_id, executed_at, graph, execution_order)
        ctx = RunContext(
            graph=graph,
            run_id=resolved_run_id,
            executed_at=executed_at,
            execution_order=execution_order,
            store=store,
            brand_theme=brand_theme,
            lake_dir=lake_dir,
        )
        for node in ordered_nodes:
            summary = get_spec(node.type).executar(node, parents_map[node.id], ctx)
            ctx.summaries[node.id] = summary
            store.save_node_summary(summary)

        manifest = build_manifest(
            graph=graph,
            run_id=resolved_run_id,
            executed_at=executed_at,
            execution_order=execution_order,
            summaries=ctx.summaries,
            entradas=ctx.entradas,
        )
        store.save_manifest(resolved_run_id, manifest.model_dump_json())

    return RunFlowResponse(
        run_id=resolved_run_id,
        executed_at=executed_at,
        graph_id=graph.graph_id,
        graph_name=graph.name,
        execution_order=execution_order,
        nodes=ctx.summaries,
        dossier=ctx.dossier,
        manifest=manifest,
    )


def build_default_example_graph() -> GraphDefinition:
    """Constrói o fluxo didático pré-carregado no MVP v0.1 para demonstração em < 1 minuto."""
    return GraphDefinition(
        graph_id="fluxo_revisao_icms_v01",
        name="Revisão Didática de ICMS em NF-e de Saída",
        description=(
            "Fluxo de exemplo pronto para demonstrar Data Quality Fiscal na entrada, "
            "Trilha de Exclusões auditável, aplicação de pacote YAML com base legal e "
            "compilação do Dossiê Didático."
        ),
        company_profile=CompanyProfile(
            razao_social="Indústria & Distribuição Paulista Exemplo Ltda",
            cnpj="12.345.678/0001-95",
            uf_sede="SP",
            ramo_atividade="industria",
            regime_tributario="lucro_real",
            caracteristicas=[
                "usa_materiais_intermediarios",
                "opera_interestadual",
                "possui_frete_insumos",
                "consome_energia_eletrica_producao",
            ],
        ),
        nodes=[
            NodeDefinition(
                id="ingestao_nfe",
                type="ingest_nfe_xml",
                label="Importar XML NF-e",
                descricao_simples=(
                    "Lê o lote de XMLs de NF-e, normaliza cabeçalho e itens em Polars e "
                    "executa o check-up automático de integridade (duplicidades, canceladas, "
                    "divergência de totais e lacunas de sequência)."
                ),
                base_legal=LegalCitation(
                    dispositivo_legal="Ajuste SINIEF nº 07/2005 (NF-e) — Leiaute XML SEFAZ",
                    vigencia_inicio="2005-10-05",
                    fonte="CONFAZ / Portal NF-e",
                ),
                config={"source_dir": "fixtures/nfe"},
                position=NodePosition(x=50, y=130),
            ),
            NodeDefinition(
                id="filtro_vendas_autorizadas",
                type="audit_filter",
                label="Filtro Vendas Autorizadas",
                descricao_simples=(
                    "Mantém apenas notas fiscais com status AUTORIZADA e CFOP de venda de "
                    "mercadoria (5102 interna ou 6102 interestadual). Notas canceladas e "
                    "remessas seguem para a Trilha de Exclusões com motivo explícito."
                ),
                base_legal=LegalCitation(
                    dispositivo_legal=(
                        "Convênio S/Nº de 1970 (Tabela CFOP) e Ajuste SINIEF nº 07/2005"
                    ),
                    vigencia_inicio="1970-12-15",
                    fonte="CONFAZ",
                ),
                config={
                    "conditions": [
                        {
                            "campo": "status_nfe",
                            "operador": "eq",
                            "valor": "AUTORIZADA",
                            "motivo_exclusao": (
                                "NF-e não autorizada (cancelada ou denegada na SEFAZ)"
                            ),
                        },
                        {
                            "campo": "cfop",
                            "operador": "in",
                            "valor": ["5102", "6102"],
                            "motivo_exclusao": (
                                "CFOP fora do escopo de vendas tributadas (exigido: 5102 ou 6102)"
                            ),
                        },
                    ]
                },
                position=NodePosition(x=300, y=130),
            ),
            NodeDefinition(
                id="regra_icms_aliquotas",
                type="legal_rule_apply",
                label="Conferência ICMS (YAML)",
                descricao_simples=(
                    "Aplica as regras declarativas do pacote exemplo_revisao_icms.yaml em "
                    "DuckDB para comparar o ICMS destacado em cada item com a alíquota legal "
                    "esperada por UF de origem/destino e CFOP."
                ),
                base_legal=LegalCitation(
                    dispositivo_legal=(
                        "RICMS/SP art. 52, I e Resolução do Senado Federal nº 22/1989"
                    ),
                    vigencia_inicio="2000-11-30",
                    fonte="rules_packs/exemplo_revisao_icms.yaml",
                ),
                config={"rule_pack": "exemplo_revisao_icms"},
                position=NodePosition(x=550, y=130),
            ),
            NodeDefinition(
                id="dossie_auditoria",
                type="dossier_export",
                label="Dossiê e Memória",
                descricao_simples=(
                    "Compila o passo a passo da revisão tributária, achados de Data Quality, "
                    "Trilha de Exclusões e memória de cálculo linha a linha em HTML e Markdown."
                ),
                base_legal=LegalCitation(
                    dispositivo_legal=(
                        "Documentação determinística de auditoria interna (CTN art. 195)"
                    ),
                    vigencia_inicio="1966-10-25",
                    fonte="Fiscow Reporting Engine",
                ),
                config={"title": "Dossiê de Revisão de ICMS — Saídas NF-e"},
                position=NodePosition(x=800, y=60),
            ),
            NodeDefinition(
                id="tabela_tratada",
                type="lake_publish",
                label="Tabela tratada no Lake",
                descricao_simples=(
                    "Grava os itens conferidos no Data Lake (Parquet) com a rota de tratamento: "
                    "de onde vieram os dados e o que foi feito em cada passo."
                ),
                config={
                    "table_name": "icms_saidas_conferido",
                    "descricao": "Itens de venda autorizados com ICMS conferido pela regra legal",
                },
                position=NodePosition(x=800, y=230),
            ),
        ],
        edges=[
            EdgeDefinition(id="e1", source="ingestao_nfe", target="filtro_vendas_autorizadas"),
            EdgeDefinition(
                id="e2", source="filtro_vendas_autorizadas", target="regra_icms_aliquotas"
            ),
            EdgeDefinition(id="e3", source="regra_icms_aliquotas", target="dossie_auditoria"),
            EdgeDefinition(id="e4", source="regra_icms_aliquotas", target="tabela_tratada"),
        ],
    )
