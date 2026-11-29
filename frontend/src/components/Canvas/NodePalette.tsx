import React from 'react';
import {
  Code2,
  FileSpreadsheet,
  FileText,
  FileUp,
  Filter,
  Layers,
  Scale,
  StickyNote,
  Table2,
  Trash2,
} from 'lucide-react';
import type { NodeType } from '../../types/fiscow';

interface NodePaletteProps {
  onAddNode: (type: NodeType) => void;
  onToggleDataDrawer: () => void;
  dataDrawerOpen: boolean;
  canDeleteSelected: boolean;
  onDeleteSelected: () => void;
}

const PALETTE_ITEMS: {
  type: NodeType;
  label: string;
  hint: string;
  icon: React.ReactNode;
}[] = [
  {
    type: 'ingest_nfe_xml',
    label: 'XML',
    hint: 'Importar pasta ou arquivos XML de NF-e (+ Data Quality)',
    icon: <FileUp className="h-4 w-4" />,
  },
  {
    type: 'audit_filter',
    label: 'Filtro',
    hint: 'Filtro Auditável (separa aprovados e excluídos com motivo)',
    icon: <Filter className="h-4 w-4" />,
  },
  {
    type: 'legal_rule_apply',
    label: 'Regra',
    hint: 'Aplicar pacote de regras fiscais (YAML + Base Legal)',
    icon: <Scale className="h-4 w-4" />,
  },
  {
    type: 'group_aggregate',
    label: 'Agrupar',
    hint: 'Agrupar e totalizar por CFOP, UF, NCM ou situação fiscal',
    icon: <Layers className="h-4 w-4" />,
  },
  {
    type: 'sql_transform',
    label: 'SQL',
    hint: 'Transformar tabela da caixa anterior com SQL DuckDB puro',
    icon: <Code2 className="h-4 w-4" />,
  },
  {
    type: 'export_csv',
    label: 'CSV',
    hint: 'Exportar planilha CSV (Excel PT-BR) de qualquer etapa',
    icon: <FileSpreadsheet className="h-4 w-4" />,
  },
  {
    type: 'dossier_export',
    label: 'Dossiê',
    hint: 'Compilar Dossiê Executivo e Memória de Cálculo (HTML/MD)',
    icon: <FileText className="h-4 w-4" />,
  },
  {
    type: 'note',
    label: 'Nota',
    hint: 'Adicionar anotação explicativa no canvas',
    icon: <StickyNote className="h-4 w-4" />,
  },
];

export const NodePalette: React.FC<NodePaletteProps> = ({
  onAddNode,
  onToggleDataDrawer,
  dataDrawerOpen,
  canDeleteSelected,
  onDeleteSelected,
}) => {
  const handleDragStart = (event: React.DragEvent<HTMLButtonElement>, type: NodeType) => {
    event.dataTransfer.setData('application/fiscow-node-type', type);
    event.dataTransfer.effectAllowed = 'move';
  };

  return (
    <aside className="flex w-[62px] shrink-0 flex-col items-center justify-between overflow-y-auto border-r border-brand-border bg-brand-surface py-2.5 select-none">
      <div className="flex flex-col items-center gap-1">
        <span className="mb-0.5 text-[9px] font-bold uppercase tracking-wider text-brand-muted">
          Caixas
        </span>

        {PALETTE_ITEMS.map((item) => (
          <button
            key={item.type}
            type="button"
            draggable
            onDragStart={(e) => handleDragStart(e, item.type)}
            onClick={() => onAddNode(item.type)}
            title={`${item.hint} — clique ou arraste para o canvas`}
            className="group flex w-[48px] flex-col items-center gap-0.5 rounded-lg border border-transparent py-1.5 text-brand-muted transition hover:border-brand-border hover:bg-brand-background hover:text-brand-primary active:scale-95"
          >
            {item.icon}
            <span className="text-[9px] font-semibold leading-none">{item.label}</span>
          </button>
        ))}
      </div>

      <div className="mt-2 flex flex-col items-center gap-1 border-t border-brand-border pt-2">
        <button
          type="button"
          onClick={onToggleDataDrawer}
          title="Abrir / Recolher tabela de dados e auditoria"
          className={`flex w-[48px] flex-col items-center gap-0.5 rounded-lg border py-1.5 transition ${
            dataDrawerOpen
              ? 'border-brand-primary bg-brand-background text-brand-primary'
              : 'border-transparent text-brand-muted hover:border-brand-border hover:bg-brand-background hover:text-brand-secondary'
          }`}
        >
          <Table2 className="h-4 w-4" />
          <span className="text-[9px] font-semibold leading-none">Dados</span>
        </button>

        <button
          type="button"
          onClick={onDeleteSelected}
          disabled={!canDeleteSelected}
          title="Excluir caixa selecionada (Delete)"
          className="flex w-[48px] flex-col items-center gap-0.5 rounded-lg border border-transparent py-1.5 text-brand-muted transition hover:border-status-excluded/40 hover:bg-status-excluded-bg hover:text-status-excluded disabled:opacity-30"
        >
          <Trash2 className="h-4 w-4" />
          <span className="text-[9px] font-semibold leading-none">Excluir</span>
        </button>
      </div>
    </aside>
  );
};
