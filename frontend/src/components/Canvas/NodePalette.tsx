/**
 * Barra "Ferramentas" do Estúdio (Spec 0009, H4–H5): catálogo por categoria, com busca, categorias
 * recolhíveis, dicas ao passar o mouse e rolagem interna. Pode ser recolhida a uma faixa de ícones.
 * Filtrar a lista nunca mexe nas ferramentas que já estão no fluxo.
 */
import React, { useMemo, useState } from 'react';
import { ChevronDown, ChevronRight, FolderInput, PanelLeftClose, PanelLeftOpen, Search, Table2, Trash2, X } from 'lucide-react';
import { NODE_TEXT } from '../../content/labels';
import { useMode } from '../../features/mode/ModeContext';
import { TOOL_CATALOG, TOOL_CATEGORIES, normalizar, type ToolDef } from '../../features/tools/catalog';
import { isIngest } from '../../features/input/ingest';
import type { NodeType } from '../../types/fiscow';

interface NodePaletteProps {
  onAddNode: (type: NodeType) => void;
  onToggleDataDrawer: () => void;
  dataDrawerOpen: boolean;
  canDeleteSelected: boolean;
  onDeleteSelected: () => void;
  /** Tipo da ferramenta selecionada no canvas (destaque discreto na lista). */
  selectedType?: NodeType | null;
  /** Abre a janela "Trazer vários de uma vez" (Spec 0024). */
  onTrazerVarios?: () => void;
}

const STORAGE = 'fiscow.ferramentas.v1';

function loadPrefs(): { recolhida: boolean; fechadas: string[] } {
  try {
    const raw = window.localStorage.getItem(STORAGE);
    if (raw) return JSON.parse(raw) as { recolhida: boolean; fechadas: string[] };
  } catch {
    // modo privado ou dado inválido: usa o padrão
  }
  return { recolhida: false, fechadas: [] };
}

function savePrefs(prefs: { recolhida: boolean; fechadas: string[] }) {
  try {
    window.localStorage.setItem(STORAGE, JSON.stringify(prefs));
  } catch {
    // ignora
  }
}

export const NodePalette: React.FC<NodePaletteProps> = ({
  onAddNode,
  onToggleDataDrawer,
  dataDrawerOpen,
  canDeleteSelected,
  onDeleteSelected,
  selectedType = null,
  onTrazerVarios,
}) => {
  const { mode, isEssencial } = useMode();
  const [prefs, setPrefs] = useState(loadPrefs);
  const [busca, setBusca] = useState('');
  const update = (next: typeof prefs) => {
    setPrefs(next);
    savePrefs(next);
  };

  const disponiveis = useMemo(
    () => TOOL_CATALOG.filter((t) => t.naBarra !== false && !(t.especialistaOnly && isEssencial)),
    [isEssencial],
  );
  const termo = normalizar(busca.trim());
  const encontradas = useMemo(() => {
    if (!termo) return disponiveis;
    return disponiveis.filter((t) => {
      const text = t.textos ?? NODE_TEXT[t.type][mode];
      const categoria = TOOL_CATEGORIES.find((c) => c.id === t.categoria)?.nome ?? '';
      return normalizar(`${t.nome} ${text.titulo} ${text.paleta} ${text.dica} ${categoria} ${t.busca ?? ''}`).includes(termo);
    });
  }, [termo, disponiveis, mode]);

  const handleDragStart = (event: React.DragEvent<HTMLButtonElement>, type: NodeType) => {
    event.dataTransfer.setData('application/fiscow-node-type', type);
    event.dataTransfer.effectAllowed = 'move';
  };

  const itemButton = (t: ToolDef, compact: boolean) => {
    const text = t.textos ?? NODE_TEXT[t.type][mode];
    const ativa = t.chave === 'input' ? isIngest(selectedType) : selectedType === t.type;
    return (
      <button
        key={t.chave ?? t.type}
        type="button"
        draggable
        onDragStart={(e) => handleDragStart(e, t.type)}
        onClick={() => onAddNode(t.type)}
        title={`${text.titulo}: ${text.dica} Clique ou arraste para o canvas.`}
        aria-label={`Adicionar ferramenta: ${t.nome}`}
        className={
          compact
            ? `group flex w-[48px] flex-col items-center gap-0.5 rounded-lg border py-1.5 transition active:scale-95 ${
                ativa ? 'border-brand-primary/50 bg-brand-background text-brand-primary' : 'border-transparent text-brand-muted hover:border-brand-border hover:bg-brand-background hover:text-brand-primary'
              }`
            : `group flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-xs transition active:scale-[0.98] ${
                ativa ? 'bg-brand-primary/10 text-brand-primary' : 'text-brand-text hover:bg-brand-background hover:text-brand-primary'
              }`
        }
      >
        <span className={compact ? '' : 'shrink-0 text-brand-muted group-hover:text-brand-primary'}>{t.icon('h-4 w-4')}</span>
        {compact ? (
          <span className="text-[9px] font-semibold leading-none">{text.paleta}</span>
        ) : (
          <span className="truncate font-medium">{t.nome}</span>
        )}
      </button>
    );
  };

  const rodape = (compact: boolean) => (
    <div className={`flex shrink-0 gap-1 border-t border-brand-border p-1.5 ${compact ? 'flex-col items-center' : ''}`}>
      <button
        type="button"
        onClick={onToggleDataDrawer}
        title="Abrir / recolher a tabela de dados e auditoria"
        className={`flex items-center justify-center gap-1.5 rounded-lg border py-1.5 text-[11px] font-semibold transition ${
          compact ? 'w-[48px] flex-col gap-0.5 text-[9px]' : 'flex-1'
        } ${
          dataDrawerOpen
            ? 'border-brand-primary bg-brand-background text-brand-primary'
            : 'border-transparent text-brand-muted hover:border-brand-border hover:bg-brand-background hover:text-brand-secondary'
        }`}
      >
        <Table2 className="h-4 w-4" />
        <span className="leading-none">Dados</span>
      </button>
      <button
        type="button"
        onClick={onDeleteSelected}
        disabled={!canDeleteSelected}
        title="Excluir a ferramenta selecionada (Delete)"
        className={`flex items-center justify-center gap-1.5 rounded-lg border border-transparent py-1.5 text-[11px] font-semibold text-brand-muted transition hover:border-status-excluded/40 hover:bg-status-excluded-bg hover:text-status-excluded disabled:opacity-30 ${
          compact ? 'w-[48px] flex-col gap-0.5 text-[9px]' : 'flex-1'
        }`}
      >
        <Trash2 className="h-4 w-4" />
        <span className="leading-none">Excluir</span>
      </button>
    </div>
  );

  // ── Faixa recolhida: só ícones, na mesma ordem das categorias ──
  if (prefs.recolhida) {
    return (
      <aside aria-label="Ferramentas" className="flex w-[62px] shrink-0 flex-col border-r border-brand-border bg-brand-surface select-none">
        <button
          type="button"
          onClick={() => update({ ...prefs, recolhida: false })}
          title="Mostrar a lista de ferramentas"
          aria-label="Expandir a barra de ferramentas"
          className="mx-auto mt-2 rounded-md p-1.5 text-brand-muted hover:bg-brand-background hover:text-brand-primary"
        >
          <PanelLeftOpen className="h-4 w-4" />
        </button>
        <div className="flex min-h-0 flex-1 flex-col items-center gap-1 overflow-y-auto py-1.5">
          {TOOL_CATEGORIES.map((cat) => {
            const tools = disponiveis.filter((t) => t.categoria === cat.id);
            if (!tools.length) return null;
            return (
              <div key={cat.id} className="flex flex-col items-center gap-1 border-b border-brand-border/60 pb-1 last:border-b-0" title={cat.nome}>
                {tools.map((t) => itemButton(t, true))}
                {cat.id === 'entrada' && onTrazerVarios && (
                  <button
                    type="button"
                    onClick={onTrazerVarios}
                    title="Trazer vários arquivos Parquet de uma vez: cada arquivo vira uma caixinha"
                    aria-label="Trazer vários de uma vez"
                    className="flex w-[48px] flex-col items-center gap-0.5 rounded-lg border border-dashed border-brand-border py-1.5 text-brand-muted hover:border-brand-primary hover:text-brand-primary"
                  >
                    <FolderInput className="h-4 w-4" />
                    <span className="text-[9px] font-semibold leading-none">Vários</span>
                  </button>
                )}
              </div>
            );
          })}
        </div>
        {rodape(true)}
      </aside>
    );
  }

  return (
    <aside aria-label="Ferramentas" className="flex w-[212px] shrink-0 flex-col border-r border-brand-border bg-brand-surface select-none">
      <div className="flex items-center justify-between px-3 pb-1.5 pt-2.5">
        <span className="text-[10px] font-bold uppercase tracking-wider text-brand-muted">Ferramentas</span>
        <button
          type="button"
          onClick={() => update({ ...prefs, recolhida: true })}
          title="Recolher a barra (só ícones)"
          aria-label="Recolher a barra de ferramentas"
          className="rounded-md p-1 text-brand-muted hover:bg-brand-background hover:text-brand-secondary"
        >
          <PanelLeftClose className="h-3.5 w-3.5" />
        </button>
      </div>
      <div className="relative px-2 pb-2">
        <Search className="pointer-events-none absolute left-4 top-1/2 h-3.5 w-3.5 -translate-y-[60%] text-brand-muted" aria-hidden />
        <input
          type="search"
          value={busca}
          onChange={(e) => setBusca(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Escape') setBusca('');
            if (e.key === 'Enter' && encontradas.length === 1) onAddNode(encontradas[0].type);
          }}
          placeholder="Buscar ferramenta..."
          aria-label="Buscar ferramenta"
          className="w-full rounded-lg border border-brand-border bg-brand-background py-1.5 pl-7 pr-7 text-xs text-brand-text placeholder:text-brand-muted focus:border-brand-primary focus:outline-none"
        />
        {busca && (
          <button
            type="button"
            onClick={() => setBusca('')}
            aria-label="Limpar a busca"
            className="absolute right-3.5 top-1/2 -translate-y-[60%] rounded p-0.5 text-brand-muted hover:text-brand-secondary"
          >
            <X className="h-3 w-3" />
          </button>
        )}
      </div>

      <nav aria-label="Catálogo de ferramentas" className="min-h-0 flex-1 overflow-y-auto px-1.5 pb-2">
        {TOOL_CATEGORIES.map((cat) => {
          const tools = encontradas.filter((t) => t.categoria === cat.id);
          if (!tools.length) return null; // nenhuma categoria vazia
          const fechada = !termo && prefs.fechadas.includes(cat.id);
          return (
            <section key={cat.id} className="mb-1">
              <button
                type="button"
                onClick={() =>
                  update({
                    ...prefs,
                    fechadas: fechada ? prefs.fechadas.filter((c) => c !== cat.id) : [...prefs.fechadas, cat.id],
                  })
                }
                aria-expanded={!fechada}
                title={cat.descricao}
                className="flex w-full items-center gap-1 rounded px-1.5 py-1 text-[10px] font-bold uppercase tracking-wider text-brand-muted hover:text-brand-secondary"
              >
                {fechada ? <ChevronRight className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
                {cat.nome}
                <span className="ml-auto font-mono text-[9.5px] font-normal normal-case">{tools.length}</span>
              </button>
              {!fechada && (
                <div className="mt-0.5 space-y-px">
                  {tools.map((t) => itemButton(t, false))}
                  {cat.id === 'entrada' && onTrazerVarios && (
                    <button
                      type="button"
                      onClick={onTrazerVarios}
                      title="Escolha uma pasta: cada arquivo Parquet vira uma caixinha de entrada"
                      className="mt-0.5 flex w-full items-center gap-2 rounded-md border border-dashed border-brand-border px-2 py-1.5 text-left text-xs font-medium text-brand-muted transition hover:border-brand-primary hover:text-brand-primary"
                    >
                      <FolderInput className="h-4 w-4 shrink-0" aria-hidden />
                      <span className="truncate">Trazer vários de uma vez...</span>
                    </button>
                  )}
                </div>
              )}
            </section>
          );
        })}
        {encontradas.length === 0 && (
          <p className="px-2 py-4 text-center text-[11px] text-brand-muted">
            Nenhuma ferramenta encontrada para “{busca}”.
          </p>
        )}
      </nav>
      {rodape(false)}
    </aside>
  );
};
