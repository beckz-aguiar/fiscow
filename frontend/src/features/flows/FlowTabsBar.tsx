/**
 * Guias de fluxo do Estúdio (Spec 0008, H7): vários fluxos abertos ao mesmo tempo, cada um na sua
 * guia, como em ferramentas de fluxo de dados (Alteryx, KNIME). Trocar de guia não perde o estado
 * das outras: grafo, execução, resultados, Dossiê, seleção e histórico de desfazer.
 */
import React from 'react';
import { Plus, Workflow, X } from 'lucide-react';
import type { DossierResult, GraphDefinition, NodeExecutionSummary } from '../../types/fiscow';

/** Tudo o que pertence a um fluxo aberto. */
export interface FlowSnapshot {
  graph: GraphDefinition | null;
  runId: string | null;
  summaries: Record<string, NodeExecutionSummary>;
  dossier: DossierResult | null;
  dossierThemePreset: string | null;
  selectedNodeId: string | null;
  dataDrawerOpen: boolean;
}

export interface FlowTab {
  id: string;
  /** Estado guardado quando a guia não está ativa (a guia ativa usa o estado vivo do Estúdio). */
  snapshot: FlowSnapshot | null;
}

interface FlowTabsBarProps {
  tabs: FlowTab[];
  activeId: string;
  /** Nome do fluxo da guia ativa (vivo, acompanha a edição do nome). */
  activeName: string;
  /** Guias ficam travadas enquanto um fluxo executa (o resultado precisa voltar para a guia certa). */
  locked: boolean;
  onSelect: (id: string) => void;
  onNew: () => void;
  onClose: (id: string) => void;
}

export const FlowTabsBar: React.FC<FlowTabsBarProps> = ({
  tabs,
  activeId,
  activeName,
  locked,
  onSelect,
  onNew,
  onClose,
}) => (
  <div className="flex h-9 shrink-0 items-end gap-0.5 overflow-x-auto border-b border-brand-border bg-brand-background px-2 pt-1">
    <div role="tablist" aria-label="Fluxos abertos" className="flex min-w-0 items-end gap-0.5">
      {tabs.map((tab) => {
        const ativa = tab.id === activeId;
        const nome = (ativa ? activeName : tab.snapshot?.graph?.name) || 'Fluxo sem nome';
        return (
          <div
            key={tab.id}
            className={`group flex max-w-[220px] items-center rounded-t-lg border border-b-0 text-xs transition ${
              ativa
                ? 'border-brand-border bg-brand-surface text-brand-secondary'
                : 'border-transparent text-brand-muted hover:bg-brand-surface/60 hover:text-brand-secondary'
            }`}
          >
            <button
              type="button"
              role="tab"
              aria-selected={ativa}
              disabled={locked && !ativa}
              title={locked && !ativa ? 'Aguarde a execução terminar para trocar de fluxo' : nome}
              onClick={() => onSelect(tab.id)}
              className="flex min-w-0 items-center gap-1.5 py-1.5 pl-2.5 pr-1 font-semibold disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Workflow className={`h-3.5 w-3.5 shrink-0 ${ativa ? 'text-brand-primary' : ''}`} aria-hidden />
              <span className="truncate">{nome}</span>
            </button>
            {tabs.length > 1 && (
              <button
                type="button"
                disabled={locked}
                onClick={() => onClose(tab.id)}
                aria-label={`Fechar o fluxo "${nome}"`}
                title="Fechar este fluxo"
                className="mr-1 rounded p-0.5 opacity-60 hover:bg-brand-background hover:opacity-100 disabled:cursor-not-allowed disabled:opacity-30"
              >
                <X className="h-3 w-3" aria-hidden />
              </button>
            )}
          </div>
        );
      })}
    </div>
    <button
      type="button"
      onClick={onNew}
      disabled={locked}
      aria-label="Novo fluxo"
      title="Novo fluxo em outra guia"
      className="mb-1 ml-1 inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-md text-brand-muted hover:bg-brand-surface hover:text-brand-primary disabled:opacity-40"
    >
      <Plus className="h-4 w-4" aria-hidden />
    </button>
  </div>
);
