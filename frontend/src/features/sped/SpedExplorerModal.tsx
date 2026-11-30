/**
 * Explorador SPED (Spec 0002): três vistas ligadas — Mapa do arquivo, Árvore pai → filho e
 * Ficha do registro. Somente leitura: o arquivo original nunca é alterado.
 */
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { AlertTriangle, FileUp, Search, Sparkles, X } from 'lucide-react';
import { Term } from '../../components/Glossary/Term';
import { fiscowApi } from '../../services/api';
import type {
  SpedAlert,
  SpedBlockSummary,
  SpedFileSummary,
  SpedRecordDetail,
  SpedSearchHit,
  SpedTreeNode,
} from '../../types/fiscow';
import { useMode } from '../mode/ModeContext';
import { SpedMap } from './SpedMap';
import { SpedRecordSheet } from './SpedRecordSheet';
import { SpedTree, type ChildrenState } from './SpedTree';

const PAGE = 200;

interface SpedExplorerModalProps {
  open: boolean;
  sourcePath: string;
  revealPersonal: boolean;
  onClose: () => void;
  /** Chamado quando o usuário envia outro arquivo (para atualizar a caixa do fluxo). */
  onSourceChange?: (sourcePath: string) => void;
}

export const SpedExplorerModal: React.FC<SpedExplorerModalProps> = ({
  open,
  sourcePath,
  revealPersonal,
  onClose,
  onSourceChange,
}) => {
  const { isEssencial } = useMode();
  const showCodes = !isEssencial;
  const [summary, setSummary] = useState<SpedFileSummary | null>(null);
  const [opening, setOpening] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [childrenMap, setChildrenMap] = useState(new Map<number | null, ChildrenState>());
  const [expanded, setExpanded] = useState(new Set<number>());
  const [selected, setSelected] = useState<number | null>(null);
  const [record, setRecord] = useState<SpedRecordDetail | null>(null);
  const [recordLoading, setRecordLoading] = useState(false);
  const [alerts, setAlerts] = useState<SpedAlert[]>([]);
  const [activeBlock, setActiveBlock] = useState<string | null>(null);
  const [query, setQuery] = useState('');
  const [hits, setHits] = useState<SpedSearchHit[] | null>(null);
  const fileRef = useRef<HTMLInputElement | null>(null);
  const childrenRef = useRef(childrenMap);
  childrenRef.current = childrenMap;

  const loadChildren = useCallback(
    async (spedId: string, parent: number | null, append = false) => {
      const current = childrenRef.current.get(parent);
      const offset = append && current ? current.nodes.length : 0;
      setChildrenMap((prev) => {
        const next = new Map(prev);
        next.set(parent, {
          nodes: append && current ? current.nodes : [],
          total: current?.total ?? 0,
          loading: true,
        });
        return next;
      });
      const page = await fiscowApi.getSpedChildren(spedId, parent, offset, PAGE);
      setChildrenMap((prev) => {
        const next = new Map(prev);
        const base = append ? (prev.get(parent)?.nodes ?? []) : [];
        next.set(parent, { nodes: [...base, ...page.nos], total: page.total, loading: false });
        return next;
      });
      return page.nos;
    },
    [],
  );

  const openFile = useCallback(
    async (path: string) => {
      setOpening(true);
      setError(null);
      setSummary(null);
      setRecord(null);
      setSelected(null);
      setHits(null);
      setChildrenMap(new Map());
      setExpanded(new Set());
      try {
        const s = await fiscowApi.openSped(path);
        setSummary(s);
        const roots = await loadChildren(s.sped_id, null);
        const first = roots[0];
        if (first) {
          setExpanded(new Set([first.linha]));
          await loadChildren(s.sped_id, first.linha);
        }
        setAlerts(s.total_alertas > 0 ? await fiscowApi.getSpedAlerts(s.sped_id) : []);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Não foi possível abrir o arquivo SPED.');
      } finally {
        setOpening(false);
      }
    },
    [loadChildren],
  );

  useEffect(() => {
    if (open) void openFile(sourcePath);
  }, [open, sourcePath, openFile]);

  useEffect(() => {
    if (!summary || selected === null) return;
    let cancelled = false;
    setRecordLoading(true);
    fiscowApi
      .getSpedRecord(summary.sped_id, selected, revealPersonal)
      .then((r) => {
        if (!cancelled) setRecord(r);
      })
      .catch(() => {
        if (!cancelled) setRecord(null);
      })
      .finally(() => {
        if (!cancelled) setRecordLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [summary, selected, revealPersonal]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && !(e.target as HTMLElement).closest('[role="tooltip"]')) onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  const toggle = useCallback(
    (node: SpedTreeNode) => {
      if (!summary) return;
      setExpanded((prev) => {
        const next = new Set(prev);
        if (next.has(node.linha)) next.delete(node.linha);
        else {
          next.add(node.linha);
          if (!childrenRef.current.has(node.linha)) void loadChildren(summary.sped_id, node.linha);
        }
        return next;
      });
    },
    [summary, loadChildren],
  );

  /** Expande todos os ancestrais de uma linha e a seleciona (busca, alertas, mapa, ficha). */
  const revealLine = useCallback(
    async (linha: number) => {
      if (!summary) return;
      const detail = await fiscowApi.getSpedRecord(summary.sped_id, linha, revealPersonal);
      const ancestors = detail.caminho.slice(0, -1).map((n) => n.linha);
      for (const anc of ancestors) {
        if (!childrenRef.current.has(anc)) await loadChildren(summary.sped_id, anc);
        const kids = childrenRef.current.get(anc);
        const idx = detail.caminho.findIndex((n) => n.linha === anc);
        const nextLinha = detail.caminho[idx + 1]?.linha;
        // Se o alvo está além da página carregada, carrega mais até encontrá-lo
        let guard = 0;
        while (
          nextLinha !== undefined &&
          kids &&
          !childrenRef.current.get(anc)?.nodes.some((n) => n.linha === nextLinha) &&
          (childrenRef.current.get(anc)?.nodes.length ?? 0) < (childrenRef.current.get(anc)?.total ?? 0) &&
          guard < 50
        ) {
          await loadChildren(summary.sped_id, anc, true);
          guard += 1;
        }
      }
      setExpanded((prev) => new Set([...prev, ...ancestors]));
      setSelected(linha);
    },
    [summary, revealPersonal, loadChildren],
  );

  const handleOpenBlock = (bloco: SpedBlockSummary) => {
    setActiveBlock(bloco.bloco);
    if (bloco.linha_abertura) {
      void revealLine(bloco.linha_abertura).then(() => {
        const opening = bloco.linha_abertura as number;
        setExpanded((prev) => new Set([...prev, opening]));
        if (summary && !childrenRef.current.has(opening)) void loadChildren(summary.sped_id, opening);
      });
    }
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!summary || !query.trim()) return;
    const result = await fiscowApi.searchSped(summary.sped_id, query.trim());
    setHits(result.resultados);
    if (result.resultados[0]) void revealLine(result.resultados[0].linha);
  };

  const handleUpload = async (file: File) => {
    setOpening(true);
    setError(null);
    try {
      const up = await fiscowApi.uploadSped(file);
      onSourceChange?.(up.source_path);
      await openFile(up.source_path);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao enviar o arquivo.');
      setOpening(false);
    }
  };

  if (!open) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="sped-explorer-title"
      className="fixed inset-0 z-[60] flex items-stretch justify-center bg-black/50 p-3"
    >
      <div className="flex w-full max-w-[1400px] flex-col overflow-hidden rounded-2xl border border-brand-border bg-brand-surface shadow-2xl">
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-brand-border px-4 py-3">
          <div className="min-w-0">
            <h2 id="sped-explorer-title" className="text-sm font-extrabold text-brand-secondary">
              Explorador <Term id="sped">SPED</Term>
            </h2>
            <p className="truncate text-[11px] text-brand-muted">
              {summary
                ? `${summary.empresa || summary.arquivo} · ${summary.periodo_inicio} a ${summary.periodo_fim} · ${summary.total_linhas.toLocaleString('pt-BR')} linhas · ${summary.layout_nome}${showCodes ? ` (leiaute ${summary.cod_ver})` : ''}`
                : 'Somente leitura: o arquivo original nunca é alterado.'}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <form onSubmit={(e) => void handleSearch(e)} role="search" className="relative">
              <Search className="pointer-events-none absolute left-2 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-brand-muted" aria-hidden />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Buscar: C170, nº da nota, chave, linha 120..."
                aria-label="Buscar no arquivo SPED"
                className="w-64 rounded-md border border-brand-border bg-brand-background py-1.5 pl-7 pr-2 text-xs text-brand-text placeholder:text-brand-muted focus:border-brand-primary focus:outline-none"
              />
            </form>
            <button
              type="button"
              onClick={() => void openFile('exemplo')}
              className="inline-flex items-center gap-1 rounded-md border border-brand-border bg-brand-background px-2.5 py-1.5 text-xs font-semibold text-brand-secondary hover:border-brand-primary"
            >
              <Sparkles className="h-3.5 w-3.5 text-brand-primary" aria-hidden />
              Exemplo
            </button>
            <button
              type="button"
              onClick={() => fileRef.current?.click()}
              className="inline-flex items-center gap-1 rounded-md bg-brand-primary px-2.5 py-1.5 text-xs font-bold text-brand-background hover:opacity-95"
            >
              <FileUp className="h-3.5 w-3.5" aria-hidden />
              Abrir meu arquivo .txt
            </button>
            <input
              ref={fileRef}
              type="file"
              accept=".txt,text/plain"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) void handleUpload(f);
                e.target.value = '';
              }}
            />
            <button
              type="button"
              onClick={onClose}
              aria-label="Fechar Explorador SPED"
              className="rounded-md p-1.5 text-brand-muted hover:bg-brand-background hover:text-brand-text"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </header>

        {error && (
          <div role="alert" className="border-b border-status-excluded/40 bg-status-excluded-bg px-4 py-2 text-xs text-status-excluded">
            {error}
          </div>
        )}

        {opening && !summary ? (
          <div className="flex flex-1 items-center justify-center text-xs text-brand-muted" aria-live="polite">
            Lendo o arquivo e montando a árvore...
          </div>
        ) : summary ? (
          <div className="flex min-h-0 flex-1 flex-col">
            <div className="max-h-[38%] overflow-y-auto border-b border-brand-border bg-brand-surface px-4 py-3">
              <SpedMap blocos={summary.blocos} activeBlock={activeBlock} onOpenBlock={handleOpenBlock} />
              {alerts.length > 0 && (
                <details className="mt-2 rounded-lg border border-status-excluded/30 bg-status-excluded-bg/60 px-3 py-2 text-xs">
                  <summary className="cursor-pointer font-bold text-status-excluded">
                    <AlertTriangle className="mr-1 inline h-3.5 w-3.5" aria-hidden />
                    {summary.total_alertas} {summary.total_alertas === 1 ? 'problema encontrado' : 'problemas encontrados'} na estrutura do arquivo
                  </summary>
                  <ul className="mt-2 space-y-1">
                    {alerts.map((a) => (
                      <li key={`${a.linha}-${a.codigo}`}>
                        <button
                          type="button"
                          onClick={() => void revealLine(a.linha)}
                          className="text-left hover:underline"
                        >
                          <strong className="text-status-excluded">{a.titulo}</strong>
                          <span className="text-brand-text"> — {a.explicacao}</span>
                          <span className="ml-1 text-brand-muted">(linha {a.linha})</span>
                        </button>
                      </li>
                    ))}
                  </ul>
                </details>
              )}
              {hits && (
                <p className="mt-2 text-[11px] text-brand-muted" aria-live="polite">
                  {hits.length === 0
                    ? `Nada encontrado para "${query}".`
                    : `${hits.length} resultado(s) para "${query}". `}
                  {hits.slice(0, 12).map((h) => (
                    <button
                      key={h.linha}
                      type="button"
                      onClick={() => void revealLine(h.linha)}
                      className="mr-2 font-semibold text-brand-primary hover:underline"
                    >
                      {h.reg} · {h.rotulo}
                    </button>
                  ))}
                </p>
              )}
            </div>
            <div className="flex min-h-0 flex-1">
              <div className="w-1/2 min-w-[320px] overflow-y-auto border-r border-brand-border px-2">
                <SpedTree
                  children={childrenMap}
                  expanded={expanded}
                  selected={selected}
                  showCodes={showCodes}
                  onToggle={toggle}
                  onSelect={(node) => setSelected(node.linha)}
                  onLoadMore={(parent) => void loadChildren(summary.sped_id, parent, true)}
                />
              </div>
              <div className="min-w-0 flex-1 overflow-y-auto">
                <SpedRecordSheet
                  record={record}
                  loading={recordLoading}
                  showCodes={showCodes}
                  onNavigate={(linha) => void revealLine(linha)}
                />
              </div>
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
};
