/**
 * Entrada Parquet (Spec 0024).
 *
 * - `ParquetSourcePanel`: painel da caixa "Arquivos Parquet": um arquivo ou uma pasta (uma tabela só),
 *   com "Conferir" (arquivos, linhas e colunas pelos metadados, sem ler os dados).
 * - `VariasEntradas`: janela "Trazer vários de uma vez": escolhe uma pasta ou vários arquivos, lista
 *   as entradas (cada arquivo do primeiro nível e cada subpasta) e cria uma caixa por entrada.
 */
import React, { useEffect, useRef, useState } from 'react';
import { AlertTriangle, CheckCircle2, FileStack, FolderInput, FolderOpen, Loader2, X } from 'lucide-react';
import { fiscowApi } from '../../services/api';
import type { NodeDefinition, ParquetConjunto, ParquetListagem } from '../../types/fiscow';

const int = (n: number) => n.toLocaleString('pt-BR');

export function tamanho(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toLocaleString('pt-BR', { maximumFractionDigits: 0 })} KB`;
  if (bytes < 1024 ** 3) return `${(bytes / 1024 ** 2).toLocaleString('pt-BR', { maximumFractionDigits: 1 })} MB`;
  return `${(bytes / 1024 ** 3).toLocaleString('pt-BR', { maximumFractionDigits: 1 })} GB`;
}

const TIPO_ROTULO: Record<string, string> = {
  texto: 'texto',
  inteiro: 'inteiro',
  decimal: 'decimal',
  moeda: 'R$',
  data: 'data',
  logico: 'sim/não',
};

function mensagem(err: unknown): string {
  return err instanceof Error ? err.message : String(err);
}

/* ─────────────────────────── Painel da caixa ─────────────────────────── */

interface PanelProps {
  node: NodeDefinition;
  onChangeConfig: (patch: Record<string, unknown>) => void;
}

export const ParquetSourcePanel: React.FC<PanelProps> = ({ node, onChangeConfig }) => {
  const caminho = String(node.config.source_path ?? '');
  const [info, setInfo] = useState<ParquetConjunto | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const api = typeof window !== 'undefined' ? window.pywebview?.api : undefined;

  const conferir = async (path = caminho) => {
    if (!path.trim()) {
      setError('Informe o caminho de um arquivo .parquet ou de uma pasta com Parquets.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      setInfo(await fiscowApi.inspectParquet(path.trim()));
    } catch (err) {
      setInfo(null);
      setError(mensagem(err));
    } finally {
      setBusy(false);
    }
  };

  const escolher = async (tipo: 'arquivo' | 'pasta') => {
    try {
      let path: string | undefined;
      if (tipo === 'pasta') {
        const res = await api?.select_parquet_folder?.();
        path = res && !res.cancelled ? res.path : undefined;
      } else {
        const res = await api?.select_parquet_files?.(false);
        path = res && !res.cancelled ? res.paths?.[0] : undefined;
      }
      if (path) {
        onChangeConfig({ source_path: path });
        void conferir(path);
      }
    } catch (err) {
      setError(`Não foi possível abrir o seletor: ${mensagem(err)}`);
    }
  };

  return (
    <div className="space-y-3">
      <p className="text-brand-muted">
        Um arquivo <b>.parquet</b> ou uma <b>pasta</b>: todos os Parquets dela (e das subpastas) viram uma tabela só, em
        ordem de nome. Nada é alterado nos arquivos.
      </p>
      <label className="block">
        <span className="mb-1 block font-bold text-brand-secondary">Arquivo ou pasta</span>
        <input
          type="text"
          value={caminho}
          onChange={(e) => {
            onChangeConfig({ source_path: e.target.value });
            setInfo(null);
          }}
          onKeyDown={(e) => e.key === 'Enter' && void conferir()}
          placeholder="C:\dados\sped\C170.parquet"
          aria-label="Caminho do arquivo ou da pasta Parquet"
          className="w-full rounded-lg border border-brand-border bg-brand-background px-2.5 py-1.5 font-mono text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
        />
      </label>
      <div className="flex flex-wrap gap-1.5">
        {api?.select_parquet_files && (
          <button
            type="button"
            onClick={() => void escolher('arquivo')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border px-2.5 py-1.5 font-semibold text-brand-secondary hover:border-brand-primary"
          >
            <FileStack className="h-3.5 w-3.5" aria-hidden /> Escolher arquivo
          </button>
        )}
        {api?.select_parquet_folder && (
          <button
            type="button"
            onClick={() => void escolher('pasta')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border px-2.5 py-1.5 font-semibold text-brand-secondary hover:border-brand-primary"
          >
            <FolderOpen className="h-3.5 w-3.5" aria-hidden /> Escolher pasta
          </button>
        )}
        <button
          type="button"
          onClick={() => void conferir()}
          disabled={busy}
          className="inline-flex items-center gap-1.5 rounded-lg bg-brand-primary px-2.5 py-1.5 font-semibold text-brand-on-primary hover:opacity-90 disabled:opacity-50"
        >
          {busy ? <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden /> : <CheckCircle2 className="h-3.5 w-3.5" aria-hidden />}
          Conferir
        </button>
      </div>
      {error && (
        <p role="alert" className="rounded-lg bg-status-excluded-bg p-2 text-status-excluded">
          {error}
        </p>
      )}
      {info && (
        <section aria-label="Conteúdo do Parquet" className="space-y-2 rounded-lg border border-brand-border p-2.5">
          <p className="text-brand-text">
            <b>{int(info.linhas)}</b> linha(s) em <b>{int(info.arquivos)}</b> arquivo(s) · {tamanho(info.bytes)} ·{' '}
            {info.colunas.length} coluna(s)
          </p>
          <ul className="flex max-h-48 flex-wrap gap-1 overflow-y-auto">
            {info.colunas.map((c) => (
              <li key={c.nome} className="rounded border border-brand-border bg-brand-background px-1.5 py-0.5 font-mono text-[10.5px]">
                {c.nome} <span className="text-brand-muted">· {TIPO_ROTULO[c.tipo] ?? c.tipo}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
};

/* ─────────────────────── Janela "Trazer vários de uma vez" ─────────────────────── */

interface VariasProps {
  onFechar: () => void;
  /** Cria uma caixa "Arquivos Parquet" por entrada escolhida. */
  onCriar: (entradas: ParquetConjunto[]) => void;
}

export const VariasEntradas: React.FC<VariasProps> = ({ onFechar, onCriar }) => {
  const api = typeof window !== 'undefined' ? window.pywebview?.api : undefined;
  const [pasta, setPasta] = useState('');
  const [listagem, setListagem] = useState<ParquetListagem | null>(null);
  const [marcadas, setMarcadas] = useState<Set<string>>(new Set());
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fechar = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    fechar.current?.focus();
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && onFechar();
    window.addEventListener('keydown', esc);
    return () => window.removeEventListener('keydown', esc);
  }, [onFechar]);

  const listar = async (origem: { pasta?: string; arquivos?: string[] }) => {
    setBusy(true);
    setError(null);
    try {
      const res = await fiscowApi.listarParquet(origem);
      setListagem(res);
      setMarcadas(new Set(res.entradas.filter((e) => !e.erro).map((e) => e.caminho)));
      if (res.entradas.length === 0) setError('Nenhum arquivo .parquet encontrado aqui.');
    } catch (err) {
      setListagem(null);
      setError(mensagem(err));
    } finally {
      setBusy(false);
    }
  };

  const escolherPasta = async () => {
    try {
      const res = await api?.select_parquet_folder?.();
      if (res && !res.cancelled && res.path) {
        setPasta(res.path);
        void listar({ pasta: res.path });
      }
    } catch (err) {
      setError(`Não foi possível abrir o seletor: ${mensagem(err)}`);
    }
  };

  const escolherArquivos = async () => {
    try {
      const res = await api?.select_parquet_files?.(true);
      if (res && !res.cancelled && res.paths?.length) void listar({ arquivos: res.paths });
    } catch (err) {
      setError(`Não foi possível abrir o seletor: ${mensagem(err)}`);
    }
  };

  const validas = listagem?.entradas.filter((e) => !e.erro) ?? [];
  const escolhidas = validas.filter((e) => marcadas.has(e.caminho));
  const todas = validas.length > 0 && escolhidas.length === validas.length;

  const alternar = (caminho: string) =>
    setMarcadas((prev) => {
      const next = new Set(prev);
      if (next.has(caminho)) next.delete(caminho);
      else next.add(caminho);
      return next;
    });

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 p-3" onClick={onFechar}>
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="varias-titulo"
        onClick={(e) => e.stopPropagation()}
        className="flex max-h-[calc(100vh-1.5rem)] w-full max-w-2xl flex-col overflow-hidden rounded-2xl border border-brand-border bg-brand-surface text-xs shadow-2xl"
      >
        <header className="flex items-center justify-between gap-2 border-b border-brand-border px-4 py-3">
          <h2 id="varias-titulo" className="flex items-center gap-2 text-sm font-bold text-brand-secondary">
            <FolderInput className="h-4 w-4 text-brand-primary" aria-hidden /> Trazer vários de uma vez
          </h2>
          <button ref={fechar} type="button" onClick={onFechar} aria-label="Fechar" className="rounded p-1 text-brand-muted hover:text-brand-secondary">
            <X className="h-4 w-4" />
          </button>
        </header>

        <div className="min-h-0 flex-1 space-y-3 overflow-y-auto p-4">
          <p className="text-brand-text">
            Escolha a pasta onde estão os arquivos <b>Parquet</b> (por exemplo, os blocos do SPED baixados em arquivos
            separados). Cada arquivo e cada subpasta vira uma <b>caixinha de entrada</b> no fluxo, com o nome dele.
          </p>
          <div className="flex flex-wrap items-end gap-2">
            <label className="min-w-[220px] flex-1">
              <span className="mb-1 block font-bold text-brand-secondary">Pasta</span>
              <input
                type="text"
                value={pasta}
                onChange={(e) => setPasta(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && pasta.trim() && void listar({ pasta: pasta.trim() })}
                placeholder="C:\dados\sped_parquet"
                aria-label="Caminho da pasta com os Parquets"
                className="w-full rounded-lg border border-brand-border bg-brand-background px-2.5 py-1.5 font-mono text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
              />
            </label>
            <button
              type="button"
              onClick={() => pasta.trim() && void listar({ pasta: pasta.trim() })}
              disabled={busy || !pasta.trim()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border px-2.5 py-1.5 font-semibold text-brand-secondary hover:border-brand-primary disabled:opacity-50"
            >
              {busy ? <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden /> : null}
              Ler pasta
            </button>
            {api?.select_parquet_folder && (
              <button
                type="button"
                onClick={() => void escolherPasta()}
                className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border px-2.5 py-1.5 font-semibold text-brand-secondary hover:border-brand-primary"
              >
                <FolderOpen className="h-3.5 w-3.5" aria-hidden /> Escolher pasta
              </button>
            )}
            {api?.select_parquet_files && (
              <button
                type="button"
                onClick={() => void escolherArquivos()}
                className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border px-2.5 py-1.5 font-semibold text-brand-secondary hover:border-brand-primary"
              >
                <FileStack className="h-3.5 w-3.5" aria-hidden /> Escolher arquivos
              </button>
            )}
          </div>

          {error && (
            <p role="alert" className="rounded-lg bg-status-excluded-bg p-2 text-status-excluded">
              {error}
            </p>
          )}

          {listagem && listagem.entradas.length > 0 && (
            <section aria-label="Entradas encontradas" className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <span className="font-bold text-brand-secondary">
                  {listagem.entradas.length} entrada(s) em <span className="font-mono font-normal">{listagem.pasta}</span>
                </span>
                {validas.length > 1 && (
                  <button
                    type="button"
                    onClick={() => setMarcadas(todas ? new Set() : new Set(validas.map((e) => e.caminho)))}
                    className="shrink-0 whitespace-nowrap font-semibold text-brand-primary hover:underline"
                  >
                    {todas ? 'Desmarcar todas' : 'Marcar todas'}
                  </button>
                )}
              </div>
              {listagem.limitado && (
                <p className="flex items-center gap-1.5 text-status-warning">
                  <AlertTriangle className="h-3.5 w-3.5" aria-hidden />
                  A pasta tem {int(listagem.total_encontradas)} entradas; aparecem as {int(listagem.entradas.length)}{' '}
                  primeiras. Escolha uma pasta menor para ver o resto.
                </p>
              )}
              <ul className="divide-y divide-brand-border rounded-lg border border-brand-border">
                {listagem.entradas.map((e) => (
                  <li key={e.caminho}>
                    <label className={`flex items-start gap-2.5 px-3 py-2 ${e.erro ? 'opacity-70' : 'cursor-pointer hover:bg-brand-background'}`}>
                      <input
                        type="checkbox"
                        checked={marcadas.has(e.caminho)}
                        disabled={Boolean(e.erro)}
                        onChange={() => alternar(e.caminho)}
                        className="mt-0.5"
                        aria-label={`Trazer ${e.nome}`}
                      />
                      <span className="min-w-0 flex-1">
                        <span className="block font-semibold text-brand-text">
                          {e.nome}{' '}
                          <span className="font-normal text-brand-muted">
                            {e.tipo === 'pasta' ? `· pasta com ${int(e.arquivos)} arquivo(s)` : '· arquivo'}
                          </span>
                        </span>
                        {e.erro ? (
                          <span className="block text-status-excluded">{e.erro}</span>
                        ) : (
                          <span className="block text-brand-muted">
                            {int(e.linhas)} linha(s) · {e.colunas.length} coluna(s) · {tamanho(e.bytes)}
                          </span>
                        )}
                      </span>
                    </label>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>

        <footer className="flex flex-wrap items-center justify-end gap-2 border-t border-brand-border p-3">
          <button type="button" onClick={onFechar} className="rounded-lg border border-brand-border px-3 py-1.5 font-semibold text-brand-secondary hover:border-brand-primary">
            Cancelar
          </button>
          <button
            type="button"
            disabled={escolhidas.length === 0}
            onClick={() => onCriar(escolhidas)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-brand-primary px-3 py-1.5 font-semibold text-brand-on-primary hover:opacity-90 disabled:opacity-50"
          >
            <FileStack className="h-3.5 w-3.5" aria-hidden />
            {escolhidas.length === 1 ? 'Criar 1 caixinha' : `Criar ${escolhidas.length} caixinhas`}
          </button>
        </footer>
      </div>
    </div>
  );
};
