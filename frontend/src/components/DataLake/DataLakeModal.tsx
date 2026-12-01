import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  Database,
  Download,
  FolderOpen,
  Play,
  RefreshCw,
  Route,
  Save,
  Share2,
  Table2,
  Trash2,
  Upload,
  X,
} from 'lucide-react';
import { RouteTimeline } from '../../features/lake/RouteTimeline';
import { fiscowApi } from '../../services/api';
import type {
  LakeCatalogResponse,
  RunLakeQueryResponse,
  SavedQuery,
} from '../../types/fiscow';

interface DataLakeModalProps {
  open: boolean;
  lakeDir: string;
  companyName: string;
  onChangeLakeDir: (nextDir: string) => void;
  onClose: () => void;
}

export const DataLakeModal: React.FC<DataLakeModalProps> = ({
  open,
  lakeDir,
  companyName,
  onChangeLakeDir,
  onClose,
}) => {
  const [catalog, setCatalog] = useState<LakeCatalogResponse | null>(null);
  const [loadingCatalog, setLoadingCatalog] = useState(false);

  const [queryId, setQueryId] = useState<string | undefined>(undefined);
  const [titulo, setTitulo] = useState('Nova consulta fiscal');
  const [autor, setAutor] = useState('Equipe Fiscal');
  const [descricao, setDescricao] = useState('');
  const [sql, setSql] = useState('');
  const [routeTable, setRouteTable] = useState<string | null>(null);

  const [runningSql, setRunningSql] = useState(false);
  const [savingQuery, setSavingQuery] = useState(false);
  const [result, setResult] = useState<RunLakeQueryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const importInputRef = useRef<HTMLInputElement | null>(null);

  const refreshCatalog = useCallback(async () => {
    setLoadingCatalog(true);
    setError(null);
    try {
      const cat = await fiscowApi.getLakeCatalog(lakeDir);
      setCatalog(cat);
      if (!sql && cat.tables.length > 0) {
        setSql(`SELECT * FROM ${cat.tables[0].table_name} LIMIT 100`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao abrir catálogo do Data Lake.');
    } finally {
      setLoadingCatalog(false);
    }
  }, [lakeDir, sql]);

  useEffect(() => {
    if (open) {
      void refreshCatalog();
    }
  }, [open, refreshCatalog]);

  if (!open) return null;

  const handleChooseLakeFolder = async () => {
    const api = window.pywebview?.api;
    if (!api) {
      setNotice('Digite o caminho de uma pasta local ou compartilhada (OneDrive / rede) acima.');
      return;
    }
    const res = await api.select_xml_folder();
    if (!res.cancelled && res.path) {
      onChangeLakeDir(res.path);
      setNotice(`Data Lake conectado em: ${res.path}`);
    }
  };

  const handleRunSql = async () => {
    if (!sql.trim()) return;
    setRunningSql(true);
    setError(null);
    try {
      const res = await fiscowApi.runLakeQuery(sql, lakeDir, 200);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao executar consulta SQL.');
    } finally {
      setRunningSql(false);
    }
  };

  const handleSaveQuery = async () => {
    if (!titulo.trim() || !sql.trim()) {
      setError('Informe um título e uma consulta SQL SELECT para salvar.');
      return;
    }
    setSavingQuery(true);
    setError(null);
    setNotice(null);
    try {
      const saved = await fiscowApi.saveLakeQuery({
        query_id: queryId,
        titulo,
        descricao,
        autor,
        empresa_ref: companyName,
        sql,
        lake_dir: lakeDir || undefined,
      });
      setQueryId(saved.query_id);
      setNotice(
        `Consulta "${saved.titulo}" salva em ${catalog?.lake_dir ?? 'Data Lake'}\\queries (compartilhada com quem acessa este lake).`,
      );
      await refreshCatalog();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao salvar consulta.');
    } finally {
      setSavingQuery(false);
    }
  };

  const handleSelectSavedQuery = (q: SavedQuery) => {
    setQueryId(q.query_id);
    setTitulo(q.titulo);
    setAutor(q.autor);
    setDescricao(q.descricao);
    setSql(q.sql);
    setNotice(`Consulta "${q.titulo}" carregada.`);
  };

  const handleExportQuery = async (q: SavedQuery) => {
    const content = JSON.stringify(q, null, 2);
    const filename = `${q.query_id}.query.json`;
    const api = window.pywebview?.api;
    if (api) {
      const res = await api.save_text_file(filename, content, 'query');
      if (res.saved && res.path) setNotice(`Consulta exportada para compartilhamento: ${res.path}`);
      return;
    }
    const blob = new Blob([content], { type: 'application/json;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.click();
    URL.revokeObjectURL(url);
  };

  const handleImportQueryText = async (raw: string) => {
    try {
      const parsed = JSON.parse(raw) as Partial<SavedQuery>;
      if (!parsed.titulo || !parsed.sql) {
        throw new Error('Arquivo inválido: precisa conter "titulo" e "sql".');
      }
      const saved = await fiscowApi.saveLakeQuery({
        query_id: parsed.query_id,
        titulo: parsed.titulo,
        descricao: parsed.descricao ?? '',
        autor: parsed.autor ?? 'Compartilhada',
        empresa_ref: parsed.empresa_ref ?? companyName,
        sql: parsed.sql,
        tags: parsed.tags ?? [],
        lake_dir: lakeDir || undefined,
      });
      handleSelectSavedQuery(saved);
      setNotice(`Consulta compartilhada "${saved.titulo}" importada para o Data Lake!`);
      await refreshCatalog();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao importar arquivo .query.json.');
    }
  };

  const handleDeleteQuery = async (id: string) => {
    await fiscowApi.deleteLakeQuery(id, lakeDir || undefined);
    if (queryId === id) setQueryId(undefined);
    await refreshCatalog();
  };

  const handleDeleteTable = async (tableName: string) => {
    await fiscowApi.deleteLakeTable(tableName, lakeDir || undefined);
    await refreshCatalog();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-brand-background/80 p-3 backdrop-blur-xs">
      <div className="flex h-[92vh] w-[95vw] max-w-[1560px] flex-col overflow-hidden rounded-xl border border-brand-border bg-brand-surface shadow-2xl">
        {/* Cabeçalho do Data Lake */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-brand-border px-4 py-3">
          <div className="flex items-center gap-2">
            <Database className="h-4 w-4 text-brand-primary" />
            <div>
              <h2 className="text-sm font-bold text-brand-secondary">
                Data Lake (Apache Parquet) &amp; Consultas Compartilháveis
              </h2>
              <p className="text-[11px] text-brand-muted">
                Publique tabelas fiscais em Parquet e compartilhe queries SQL DuckDB com toda a
                equipe que acessa a mesma pasta da empresa (rede, OneDrive ou SharePoint).
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <input
              type="text"
              value={lakeDir}
              onChange={(e) => onChangeLakeDir(e.target.value)}
              placeholder={catalog?.lake_dir ?? 'Pasta padrão local do Data Lake'}
              className="w-72 rounded-lg border border-brand-border bg-brand-background px-2.5 py-1.5 font-mono text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
            />
            <button
              type="button"
              onClick={() => void handleChooseLakeFolder()}
              className="inline-flex items-center gap-1 rounded-lg border border-brand-border bg-brand-background px-2.5 py-1.5 text-xs font-semibold text-brand-secondary hover:border-brand-primary"
            >
              <FolderOpen className="h-3.5 w-3.5 text-brand-primary" />
              Pasta do Lake
            </button>
            <button
              type="button"
              onClick={() => void refreshCatalog()}
              className="rounded-lg border border-brand-border bg-brand-background p-1.5 text-brand-muted hover:border-brand-primary hover:text-brand-secondary"
              title="Atualizar catálogo"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loadingCatalog ? 'animate-spin' : ''}`} />
            </button>
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg p-1.5 text-brand-muted hover:bg-brand-background"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {error && (
          <div className="border-b border-status-excluded/40 bg-status-excluded-bg px-4 py-1.5 text-xs text-status-excluded">
            {error}
          </div>
        )}
        {notice && (
          <div className="border-b border-brand-primary/30 bg-brand-background px-4 py-1.5 text-xs text-brand-secondary">
            {notice}
          </div>
        )}

        {/* Corpo dividido: Catálogo à Esquerda + Editor SQL & Resultado à Direita */}
        <div className="flex min-h-0 flex-1">
          {/* Catálogo: Tabelas Parquet + Queries Salvas */}
          <aside className="flex w-[320px] shrink-0 flex-col border-r border-brand-border bg-brand-background overflow-y-auto">
            {/* Tabelas no Data Lake */}
            <div className="border-b border-brand-border p-3">
              <div className="mb-2 flex items-center justify-between">
                <span className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-brand-secondary">
                  <Table2 className="h-3.5 w-3.5 text-brand-primary" />
                  Tabelas no Lake ({catalog?.tables.length ?? 0})
                </span>
              </div>

              {catalog && catalog.tables.length > 0 ? (
                <div className="space-y-1.5">
                  {catalog.tables.map((tbl) => (
                    <div
                      key={tbl.table_name}
                      className="rounded-lg border border-brand-border bg-brand-surface p-2 text-xs"
                    >
                      <div className="flex items-center justify-between gap-1">
                        <button
                          type="button"
                          onClick={() => setSql(`SELECT * FROM ${tbl.table_name} LIMIT 100`)}
                          className="truncate font-mono text-[11px] font-bold text-brand-primary hover:underline"
                          title="Clique para gerar SELECT desta tabela"
                        >
                          {tbl.table_name}
                        </button>
                        <button
                          type="button"
                          onClick={() => void handleDeleteTable(tbl.table_name)}
                          className="text-brand-muted hover:text-status-excluded"
                          title="Remover tabela do Data Lake"
                        >
                          <Trash2 className="h-3 w-3" />
                        </button>
                      </div>
                      <div className="mt-0.5 text-[10px] text-brand-muted">
                        {tbl.row_count} linhas · {tbl.columns.length} colunas
                        {tbl.empresa_ref ? ` · ${tbl.empresa_ref}` : ''}
                      </div>
                      {tbl.tem_rota && (
                        <button
                          type="button"
                          onClick={() => setRouteTable(tbl.table_name)}
                          className="mt-1 inline-flex items-center gap-1 text-[10.5px] font-semibold text-brand-primary hover:underline"
                        >
                          <Route className="h-3 w-3" aria-hidden />
                          Ver rota de tratamento
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="rounded-lg border border-dashed border-brand-border p-3 text-[11px] text-brand-muted">
                  Nenhuma tabela Parquet publicada ainda. Execute um fluxo e clique em{' '}
                  <strong>Publicar no Lake</strong> na gaveta de dados de qualquer ferramenta.
                </p>
              )}
            </div>

            {/* Biblioteca de Queries Compartilháveis */}
            <div className="flex-1 p-3">
              <div className="mb-2 flex items-center justify-between">
                <span className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-brand-secondary">
                  <Share2 className="h-3.5 w-3.5 text-brand-primary" />
                  Queries da Equipe ({catalog?.queries.length ?? 0})
                </span>

                <button
                  type="button"
                  onClick={() => importInputRef.current?.click()}
                  className="inline-flex items-center gap-1 rounded border border-brand-border bg-brand-surface px-2 py-0.5 text-[10px] font-semibold text-brand-secondary hover:border-brand-primary"
                >
                  <Upload className="h-3 w-3" />
                  Importar
                </button>
                <input
                  ref={importInputRef}
                  type="file"
                  accept=".json,.query.json,application/json"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) void f.text().then(handleImportQueryText);
                    e.target.value = '';
                  }}
                  className="hidden"
                />
              </div>

              {catalog && catalog.queries.length > 0 ? (
                <div className="space-y-1.5">
                  {catalog.queries.map((q) => (
                    <div
                      key={q.query_id}
                      className={`rounded-lg border p-2 text-xs transition ${
                        queryId === q.query_id
                          ? 'border-brand-primary bg-brand-surface'
                          : 'border-brand-border bg-brand-surface/70 hover:border-brand-accent'
                      }`}
                    >
                      <div className="flex items-start justify-between gap-1">
                        <button
                          type="button"
                          onClick={() => handleSelectSavedQuery(q)}
                          className="text-left text-[11px] font-bold text-brand-secondary hover:text-brand-primary"
                        >
                          {q.titulo}
                        </button>
                        <div className="flex shrink-0 items-center gap-1">
                          <button
                            type="button"
                            onClick={() => void handleExportQuery(q)}
                            title="Exportar arquivo .query.json para compartilhar"
                            className="text-brand-muted hover:text-brand-primary"
                          >
                            <Download className="h-3 w-3" />
                          </button>
                          <button
                            type="button"
                            onClick={() => void handleDeleteQuery(q.query_id)}
                            title="Excluir consulta"
                            className="text-brand-muted hover:text-status-excluded"
                          >
                            <Trash2 className="h-3 w-3" />
                          </button>
                        </div>
                      </div>
                      {q.descricao && (
                        <p className="mt-0.5 line-clamp-2 text-[10px] text-brand-muted">
                          {q.descricao}
                        </p>
                      )}
                      <div className="mt-1 text-[10px] text-brand-muted">
                        Por <strong>{q.autor}</strong>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="rounded-lg border border-dashed border-brand-border p-3 text-[11px] text-brand-muted">
                  Salve consultas SQL abaixo para montar a biblioteca compartilhada da empresa.
                </p>
              )}
            </div>
          </aside>

          {routeTable ? (
            <main className="min-w-0 flex-1 overflow-y-auto p-4">
              <RouteTimeline
                tableName={routeTable}
                lakeDir={lakeDir || undefined}
                onClose={() => setRouteTable(null)}
              />
            </main>
          ) : (
          /* Editor SQL + Grade de Resultado */
          <main className="flex min-w-0 flex-1 flex-col">
            <div className="space-y-2 border-b border-brand-border p-3">
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                <input
                  type="text"
                  value={titulo}
                  onChange={(e) => setTitulo(e.target.value)}
                  placeholder="Título da consulta (ex.: Divergências ICMS por CFOP)"
                  className="rounded-lg border border-brand-border bg-brand-background px-2.5 py-1.5 text-xs font-semibold text-brand-text focus:border-brand-primary focus:outline-none"
                />
                <input
                  type="text"
                  value={autor}
                  onChange={(e) => setAutor(e.target.value)}
                  placeholder="Autor / Equipe"
                  className="rounded-lg border border-brand-border bg-brand-background px-2.5 py-1.5 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
                />
                <input
                  type="text"
                  value={descricao}
                  onChange={(e) => setDescricao(e.target.value)}
                  placeholder="Descrição rápida do objetivo fiscal"
                  className="rounded-lg border border-brand-border bg-brand-background px-2.5 py-1.5 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
                />
              </div>

              <textarea
                rows={5}
                value={sql}
                onChange={(e) => setSql(e.target.value)}
                placeholder="SELECT cfop, COUNT(*) AS itens, SUM(v_icms) AS total_icms FROM sua_tabela GROUP BY cfop"
                className="w-full rounded-lg border border-brand-border bg-brand-background p-3 font-mono text-xs text-brand-text focus:border-brand-primary focus:outline-none"
              />

              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-[11px] text-brand-muted">
                  SQL DuckDB puro somente-leitura (<code>SELECT</code> / <code>WITH</code>) sobre os
                  Parquets do Data Lake.
                </span>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      setQueryId(undefined);
                      setTitulo('Nova consulta fiscal');
                      setDescricao('');
                    }}
                    className="rounded-lg border border-brand-border bg-brand-background px-2.5 py-1.5 text-xs font-semibold text-brand-muted hover:text-brand-secondary"
                  >
                    Nova Query
                  </button>

                  <button
                    type="button"
                    onClick={() => void handleSaveQuery()}
                    disabled={savingQuery || !sql.trim()}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-brand-primary/60 bg-brand-background px-3 py-1.5 text-xs font-semibold text-brand-primary hover:bg-brand-primary hover:text-brand-on-primary disabled:opacity-40"
                  >
                    <Save className="h-3.5 w-3.5" />
                    {savingQuery ? 'Salvando...' : 'Salvar / Compartilhar'}
                  </button>

                  <button
                    type="button"
                    onClick={() => void handleRunSql()}
                    disabled={runningSql || !sql.trim()}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-brand-primary px-3.5 py-1.5 text-xs font-bold text-brand-on-primary hover:opacity-95 disabled:opacity-40"
                  >
                    <Play className="h-3.5 w-3.5 fill-current" />
                    {runningSql ? 'Consultando...' : 'Executar SQL'}
                  </button>
                </div>
              </div>
            </div>

            {/* Resultado SQL */}
            <div className="flex-1 overflow-auto">
              {result ? (
                <table className="min-w-full divide-y divide-brand-border text-[11px]">
                  <thead className="sticky top-0 bg-brand-background">
                    <tr>
                      {result.columns.map((col) => (
                        <th
                          key={col}
                          className="whitespace-nowrap px-3 py-1.5 text-left font-semibold uppercase text-brand-muted"
                        >
                          {col}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-brand-border bg-brand-surface">
                    {result.rows.map((row, idx) => (
                      <tr key={idx} className="hover:bg-brand-background/70">
                        {result.columns.map((col) => (
                          <td key={col} className="whitespace-nowrap px-3 py-1.5 text-brand-text">
                            {row[col] === null || row[col] === undefined ? '—' : String(row[col])}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <div className="flex h-full items-center justify-center p-6 text-xs text-brand-muted">
                  Clique em uma tabela Parquet à esquerda ou escreva uma consulta SQL e clique em{' '}
                  <strong className="mx-1 text-brand-secondary">Executar SQL</strong>.
                </div>
              )}
            </div>

            <div className="flex items-center justify-between border-t border-brand-border bg-brand-background px-3 py-1.5 text-[11px] text-brand-muted">
              <span>
                {result
                  ? `${result.row_count} linha(s) retornada(s)${result.truncated ? ' (limite de prévia)' : ''} · ${result.duration_ms} ms`
                  : `Lake ativo: ${catalog?.lake_dir ?? 'padrão local'}`}
              </span>
              <span>Formato: Apache Parquet + .query.json compartilhável</span>
            </div>
          </main>
          )}
        </div>
      </div>
    </div>
  );
};
