/**
 * Entrada de dados por banco de dados (Spec 0008, H8), na mesma área de importação dos arquivos.
 *
 * - `SourceSwitch`: escolhe a origem da caixa de entrada — arquivos XML ou banco de dados.
 * - `DatabaseSourcePanel`: conecta (somente leitura) a um banco SQLite e escolhe a tabela.
 *
 * Nesta versão o conector é SQLite (biblioteca padrão do Python, sem dependência nova). Outros
 * bancos dependem de decisão técnica sobre driver e autenticação e aparecem como pendentes.
 */
import React, { useState } from 'react';
import { Database, FileUp, FolderOpen, Loader2, PlugZap, Table2 } from 'lucide-react';
import { fiscowApi } from '../../services/api';
import type { NodeDefinition, SqliteInspectResponse } from '../../types/fiscow';

export type DataOrigin = 'arquivos' | 'banco';

export const SourceSwitch: React.FC<{ value: DataOrigin; onChange: (next: DataOrigin) => void }> = ({
  value,
  onChange,
}) => (
  <div role="radiogroup" aria-label="Origem dos dados" className="grid grid-cols-2 gap-1 rounded-lg border border-brand-border bg-brand-background p-0.5">
    {(
      [
        { id: 'arquivos', label: 'Arquivos XML', icon: <FileUp className="h-3.5 w-3.5" aria-hidden /> },
        { id: 'banco', label: 'Banco de dados', icon: <Database className="h-3.5 w-3.5" aria-hidden /> },
      ] as const
    ).map((o) => (
      <button
        key={o.id}
        type="button"
        role="radio"
        aria-checked={value === o.id}
        onClick={() => value !== o.id && onChange(o.id)}
        className={`inline-flex items-center justify-center gap-1.5 rounded-md px-2 py-1.5 text-[11px] font-semibold transition ${
          value === o.id ? 'bg-brand-surface text-brand-primary shadow-sm' : 'text-brand-muted hover:text-brand-secondary'
        }`}
      >
        {o.icon}
        {o.label}
      </button>
    ))}
  </div>
);

/** Converte a caixa de entrada entre "Notas (XML)" e "Banco de dados", mantendo id, posição e ligações. */
export function convertIngestNode(node: NodeDefinition, origin: DataOrigin): NodeDefinition {
  if (origin === 'banco') {
    return {
      ...node,
      type: 'ingest_database',
      label: 'Banco de dados',
      descricao_simples: 'Lê uma tabela de um banco de dados SQLite, somente leitura.',
      base_legal: { dispositivo_legal: '' },
      config: { engine: 'sqlite', db_path: '', table: '' },
    };
  }
  return {
    ...node,
    type: 'ingest_nfe_xml',
    label: 'Importar XML',
    descricao_simples: 'Ingestão de XMLs de NF-e com check-up automático de Data Quality.',
    base_legal: { dispositivo_legal: 'Ajuste SINIEF nº 07/2005 (NF-e)' },
    config: { source_dir: 'fixtures/nfe' },
  };
}

interface DatabaseSourcePanelProps {
  node: NodeDefinition;
  onChangeConfig: (patch: Record<string, unknown>) => void;
}

export const DatabaseSourcePanel: React.FC<DatabaseSourcePanelProps> = ({ node, onChangeConfig }) => {
  const dbPath = String(node.config.db_path ?? '');
  const table = String(node.config.table ?? '');
  const [info, setInfo] = useState<SqliteInspectResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const connect = async (path = dbPath) => {
    if (!path.trim()) {
      setError('Informe o caminho do arquivo do banco SQLite.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const res = await fiscowApi.inspectSqlite(path.trim());
      setInfo(res);
      if (!res.tabelas.some((t) => t.nome === table)) onChangeConfig({ table: res.tabelas[0]?.nome ?? '' });
    } catch (err) {
      setInfo(null);
      setError(err instanceof Error ? err.message : 'Não foi possível conectar ao banco.');
    } finally {
      setBusy(false);
    }
  };

  const pickFile = async () => {
    const api = window.pywebview?.api;
    if (!api?.select_database_file) return;
    try {
      const res = await api.select_database_file();
      if (!res.cancelled && res.path) {
        onChangeConfig({ db_path: res.path });
        void connect(res.path);
      }
    } catch (err) {
      setError(`Não foi possível abrir o seletor de arquivos: ${err instanceof Error ? err.message : String(err)}`);
    }
  };

  const escolhida = info?.tabelas.find((t) => t.nome === table);

  return (
    <div className="space-y-3">
      <label className="block">
        <span className="mb-1 block font-bold text-brand-secondary">Tipo de banco</span>
        <select
          value="sqlite"
          onChange={() => undefined}
          className="w-full rounded-lg border border-brand-border bg-brand-background px-2.5 py-2 text-xs text-brand-text"
        >
          <option value="sqlite">SQLite (arquivo .db / .sqlite)</option>
          <option value="outros" disabled>
            SQL Server, PostgreSQL e outros: aguardando decisão técnica
          </option>
        </select>
      </label>

      <div>
        <span className="mb-1 block font-bold text-brand-secondary">Arquivo do banco</span>
        <div className="flex gap-1.5">
          <input
            type="text"
            value={dbPath}
            onChange={(e) => onChangeConfig({ db_path: e.target.value })}
            placeholder="C:\\dados\\erp.db"
            aria-label="Caminho do arquivo do banco SQLite"
            className="min-w-0 flex-1 rounded-lg border border-brand-border bg-brand-background px-2.5 py-2 font-mono text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
          />
          {window.pywebview?.api && (
            <button
              type="button"
              onClick={() => void pickFile()}
              title="Escolher arquivo"
              aria-label="Escolher arquivo do banco"
              className="rounded-lg border border-brand-border bg-brand-surface px-2 text-brand-secondary hover:border-brand-primary"
            >
              <FolderOpen className="h-3.5 w-3.5 text-brand-primary" />
            </button>
          )}
        </div>
      </div>

      <button
        type="button"
        onClick={() => void connect()}
        disabled={busy}
        className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-brand-primary px-3 py-2 text-xs font-bold text-brand-on-primary hover:opacity-95 disabled:opacity-50"
      >
        {busy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <PlugZap className="h-3.5 w-3.5" />}
        {busy ? 'Conectando...' : 'Conectar'}
      </button>

      {error && (
        <p role="alert" className="rounded-lg bg-status-excluded-bg p-2 text-[11px] text-status-excluded">
          {error}
        </p>
      )}

      {info && (
        <div className="space-y-2 rounded-xl border border-brand-border bg-brand-background/60 p-2.5">
          <div className="text-[11px] text-status-approved">
            Conectado a <b>{info.arquivo}</b> · {info.tabelas.length} tabela(s) e view(s)
          </div>
          <label className="block">
            <span className="mb-1 block font-bold text-brand-secondary">Tabela a importar</span>
            <select
              value={table}
              onChange={(e) => onChangeConfig({ table: e.target.value })}
              className="w-full rounded-lg border border-brand-border bg-brand-surface px-2.5 py-2 text-xs text-brand-text"
            >
              {info.tabelas.map((t) => (
                <option key={t.nome} value={t.nome}>
                  {t.nome} ({t.tipo === 'view' ? 'view' : 'tabela'}, {t.linhas.toLocaleString('pt-BR')} linhas)
                </option>
              ))}
            </select>
          </label>
          {escolhida && (
            <div className="text-[11px] text-brand-muted">
              <Table2 className="mr-1 inline h-3 w-3" aria-hidden />
              {escolhida.colunas.length} colunas: {escolhida.colunas.map((c) => c.nome).join(', ')}
            </div>
          )}
        </div>
      )}

      {!info && table && (
        <p className="text-[11px] text-brand-muted">
          Tabela configurada: <b className="text-brand-secondary">{table}</b>. Clique em Conectar para conferir.
        </p>
      )}

      <p className="text-[10.5px] leading-snug text-brand-muted">
        🔒 O banco é aberto somente para leitura e nunca é alterado. A tabela entra no fluxo como qualquer
        outra entrada e pode seguir para filtros, resumos e planilhas.
      </p>
    </div>
  );
};
