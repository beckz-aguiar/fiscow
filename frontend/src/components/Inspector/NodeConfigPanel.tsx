import React, { useEffect, useRef, useState } from 'react';
import {
  BookOpen,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  FileText,
  FileUp,
  FolderOpen,
  Plus,
  Scale,
  Table2,
  Trash2,
  Upload,
  X,
} from 'lucide-react';
import { fiscowApi } from '../../services/api';
import { DossierSectionsPicker } from '../../features/dossier/DossierSectionsPicker';
import { DatabaseSourcePanel, SourceSwitch, convertIngestNode } from '../../features/database/DatabaseSource';
import type {
  DirectoryInspectResponse,
  FilterCondition,
  FilterOperator,
  LegalRulePack,
  NodeDefinition,
  NodeExecutionSummary,
} from '../../types/fiscow';

interface NodeConfigPanelProps {
  node: NodeDefinition | null;
  runId: string | null;
  summary?: NodeExecutionSummary;
  rulePacks: LegalRulePack[];
  hasDossier: boolean;
  onClose: () => void;
  onUpdateNode: (nodeId: string, updater: (prev: NodeDefinition) => NodeDefinition) => void;
  onOpenDataForNode: (nodeId: string) => void;
  onOpenDossier: () => void;
  onOpenSpedExplorer: (sourcePath: string) => void;
  onOpenGuias: () => void;
}

const SPED_REGISTERS: { value: string; label: string }[] = [
  { value: 'C100', label: 'C100 — Notas fiscais' },
  { value: 'C170', label: 'C170 — Itens das notas' },
  { value: 'C190', label: 'C190 — Resumos por CST/CFOP/alíquota' },
  { value: 'D100', label: 'D100 — Conhecimentos de transporte' },
  { value: 'D190', label: 'D190 — Resumos dos CT-e' },
  { value: 'E110', label: 'E110 — Apuração do ICMS' },
  { value: 'H010', label: 'H010 — Itens do inventário' },
  { value: '0150', label: '0150 — Participantes' },
  { value: '0200', label: '0200 — Produtos' },
  { value: '9900', label: '9900 — Contagem de registros' },
];

const SPED_FILTER_FIELDS = [
  { value: 'CFOP', label: 'CFOP (SPED)' },
  { value: 'CST_ICMS', label: 'CST_ICMS (SPED)' },
  { value: 'ALIQ_ICMS', label: 'ALIQ_ICMS (alíquota, SPED)' },
  { value: 'VL_ITEM', label: 'VL_ITEM (valor do item, C170)' },
  { value: 'VL_OPR', label: 'VL_OPR (valor da operação, C190)' },
  { value: 'VL_DOC', label: 'VL_DOC (valor da nota, C100)' },
  { value: 'IND_OPER', label: 'IND_OPER (0 entrada / 1 saída, C100)' },
  { value: 'COD_SIT', label: 'COD_SIT (situação, C100)' },
  { value: 'c100_IND_OPER', label: 'c100_IND_OPER (entrada/saída da nota pai)' },
];

const FILTER_FIELDS = [
  { value: 'status_nfe', label: 'status_nfe (AUTORIZADA / CANCELADA)' },
  { value: 'cfop', label: 'cfop (ex.: 5102, 6102)' },
  { value: 'uf_emit', label: 'uf_emit (UF Emitente)' },
  { value: 'uf_dest', label: 'uf_dest (UF Destinatário)' },
  { value: 'ncm', label: 'ncm (NCM do item)' },
  { value: 'cst_icms', label: 'cst_icms (CST/CSOSN)' },
  { value: 'v_prod', label: 'v_prod (Valor do produto)' },
  { value: 'v_bc_icms', label: 'v_bc_icms (Base ICMS)' },
  { value: 'v_icms', label: 'v_icms (Valor ICMS)' },
  { value: 'numero_nf', label: 'numero_nf (Número NF-e)' },
];

const FILTER_OPERATORS: { value: FilterOperator; label: string }[] = [
  { value: 'eq', label: 'igual a' },
  { value: 'neq', label: 'diferente de' },
  { value: 'in', label: 'está na lista' },
  { value: 'not_in', label: 'fora da lista' },
  { value: 'gt', label: 'maior que' },
  { value: 'gte', label: 'maior ou igual' },
  { value: 'lt', label: 'menor que' },
  { value: 'lte', label: 'menor ou igual' },
  { value: 'contains', label: 'contém texto' },
  { value: 'not_null', label: 'não vazio' },
];

export const NodeConfigPanel: React.FC<NodeConfigPanelProps> = ({
  node,
  runId,
  summary,
  rulePacks,
  hasDossier,
  onClose,
  onUpdateNode,
  onOpenDataForNode,
  onOpenDossier,
  onOpenSpedExplorer,
  onOpenGuias,
}) => {
  const [sourceInfo, setSourceInfo] = useState<DirectoryInspectResponse | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadMsg, setUploadMsg] = useState<string | null>(null);
  const [legalOpen, setLegalOpen] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [panelWidth, setPanelWidth] = useState<number>(() => {
    try {
      const saved = Number(window.localStorage.getItem('fiscow.inspector_width.v1'));
      if (Number.isFinite(saved) && saved >= 270 && saved <= 640) return saved;
    } catch {
      // usa largura padrão
    }
    return 340;
  });
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const spedInputRef = useRef<HTMLInputElement | null>(null);
  const panelResizeRef = useRef<{ startX: number; startW: number } | null>(null);

  useEffect(() => {
    const handleMove = (e: MouseEvent) => {
      if (!panelResizeRef.current) return;
      const delta = panelResizeRef.current.startX - e.clientX;
      const next = Math.min(640, Math.max(270, panelResizeRef.current.startW + delta));
      setPanelWidth(next);
    };
    const handleUp = () => {
      if (!panelResizeRef.current) return;
      panelResizeRef.current = null;
      try {
        window.localStorage.setItem('fiscow.inspector_width.v1', String(panelWidth));
      } catch {
        // ignora erro de armazenamento
      }
    };
    window.addEventListener('mousemove', handleMove);
    window.addEventListener('mouseup', handleUp);
    return () => {
      window.removeEventListener('mousemove', handleMove);
      window.removeEventListener('mouseup', handleUp);
    };
  }, [panelWidth]);

  const sourceDir =
    node?.type === 'ingest_nfe_xml' ? String(node.config.source_dir ?? 'fixtures/nfe') : '';

  useEffect(() => {
    if (!node || node.type !== 'ingest_nfe_xml') {
      setSourceInfo(null);
      return;
    }
    let cancelled = false;
    fiscowApi
      .inspectSourceDir(sourceDir)
      .then((info) => {
        if (!cancelled) setSourceInfo(info);
      })
      .catch(() => {
        if (!cancelled) setSourceInfo(null);
      });
    return () => {
      cancelled = true;
    };
  }, [node, sourceDir]);

  if (!node) return null;

  const setSourceDir = (nextDir: string) => {
    onUpdateNode(node.id, (prev) => ({
      ...prev,
      config: { ...prev.config, source_dir: nextDir },
    }));
  };

  const handlePickNativeFolder = async () => {
    const api = window.pywebview?.api;
    if (!api) {
      setUploadMsg('Selecione arquivos XML abaixo ou digite o caminho da pasta local.');
      return;
    }
    setUploadMsg(null);
    try {
      const result = await api.select_xml_folder();
      if (!result.cancelled && result.path) {
        setSourceDir(result.path);
        setUploadMsg(`Pasta selecionada (${result.xml_count ?? 0} XMLs encontrados).`);
      }
    } catch (err) {
      setUploadMsg(`Não foi possível abrir o seletor de pastas: ${err instanceof Error ? err.message : String(err)}`);
    }
  };

  const handlePickFilesClick = async () => {
    const api = window.pywebview?.api;
    if (api) {
      setUploading(true);
      setUploadMsg(null);
      try {
        const res = await api.select_xml_files();
        if (!res.cancelled && res.source_dir) {
          setSourceDir(res.source_dir);
          setUploadMsg(`${res.files_count ?? 0} arquivo(s) XML importados com sucesso.`);
        } else if (res.error) {
          setUploadMsg(res.error);
        }
      } catch (err) {
        setUploadMsg(`Não foi possível abrir o seletor de arquivos: ${err instanceof Error ? err.message : String(err)}`);
      } finally {
        setUploading(false);
      }
      return;
    }
    fileInputRef.current?.click();
  };

  const handleUploadFileList = async (files: FileList | File[]) => {
    if (!files.length) return;
    setUploading(true);
    setUploadMsg(null);
    try {
      const res = await fiscowApi.uploadNfeXmls(files);
      setSourceDir(res.source_dir);
      setUploadMsg(`${res.files_count} arquivo(s) XML carregados para este bloco.`);
    } catch (err) {
      setUploadMsg(err instanceof Error ? err.message : 'Erro ao enviar XMLs.');
    } finally {
      setUploading(false);
    }
  };

  // Condições do Filtro Auditável
  const conditions = (node.config.conditions as FilterCondition[] | undefined) ?? [];

  const updateConditions = (next: FilterCondition[]) => {
    onUpdateNode(node.id, (prev) => ({
      ...prev,
      config: { ...prev.config, conditions: next },
    }));
  };

  const handleConditionChange = (idx: number, patch: Partial<FilterCondition>) => {
    const next = conditions.map((c, i) => (i === idx ? { ...c, ...patch } : c));
    updateConditions(next);
  };

  const handleAddCondition = () => {
    updateConditions([
      ...conditions,
      {
        campo: 'cfop',
        operador: 'in',
        valor: ['5102', '6102'],
        motivo_exclusao: 'Registro fora da condição definida no filtro',
      },
    ]);
  };

  const handleRemoveCondition = (idx: number) => {
    updateConditions(conditions.filter((_, i) => i !== idx));
  };

  const selectedPackId = String(node.config.rule_pack ?? 'exemplo_revisao_icms');
  const activePack = rulePacks.find((p) => p.pack_id === selectedPackId);

  return (
    <aside
      style={{ width: `${panelWidth}px` }}
      className="relative flex h-full shrink-0 flex-col border-l border-brand-border bg-brand-surface"
    >
      {/* Alça de redimensionamento na borda esquerda */}
      <div
        onMouseDown={(e) => {
          e.preventDefault();
          panelResizeRef.current = { startX: e.clientX, startW: panelWidth };
        }}
        title="Arraste para ajustar a largura do painel"
        className="absolute bottom-0 left-0 top-0 z-20 w-1.5 cursor-col-resize bg-transparent transition hover:bg-brand-primary/60"
      />
      {/* Cabeçalho do Inspetor */}
      <div className="flex items-center justify-between border-b border-brand-border px-4 py-2.5">
        <div className="min-w-0">
          <div className="text-[10px] font-bold uppercase tracking-wider text-brand-primary">
            Configuração da Caixa
          </div>
          <input
            type="text"
            value={node.label}
            onChange={(e) =>
              onUpdateNode(node.id, (prev) => ({ ...prev, label: e.target.value }))
            }
            className="mt-0.5 w-full bg-transparent text-sm font-bold text-brand-secondary focus:outline-none"
          />
        </div>
        <button
          type="button"
          onClick={onClose}
          title="Recolher painel"
          className="rounded-md p-1 text-brand-muted hover:bg-brand-background hover:text-brand-text"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Corpo com scroll */}
      <div className="flex-1 space-y-4 overflow-y-auto p-4 text-xs">
        {/* === 1. INGESTÃO XML NF-e === */}
        {(node.type === 'ingest_nfe_xml' || node.type === 'ingest_database') && (
          <SourceSwitch
            value={node.type === 'ingest_database' ? 'banco' : 'arquivos'}
            onChange={(origin) => onUpdateNode(node.id, (prev) => convertIngestNode(prev, origin))}
          />
        )}

        {node.type === 'ingest_database' && (
          <DatabaseSourcePanel
            node={node}
            onChangeConfig={(patch) =>
              onUpdateNode(node.id, (prev) => ({ ...prev, config: { ...prev.config, ...patch } }))
            }
          />
        )}

        {node.type === 'ingest_nfe_xml' && (
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="font-bold text-brand-secondary">Arquivos XML de NF-e</span>
              <button
                type="button"
                onClick={() => {
                  setSourceDir('fixtures/nfe');
                  setUploadMsg('Lote didático padrão (5 XMLs) restaurado.');
                }}
                className="text-[11px] font-semibold text-brand-primary hover:underline"
              >
                Usar exemplo (5 XMLs)
              </button>
            </div>

            {/* Área Drag & Drop + Botões de pasta/arquivo */}
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragActive(false);
                if (e.dataTransfer.files?.length) {
                  void handleUploadFileList(e.dataTransfer.files);
                }
              }}
              className={`rounded-xl border border-dashed p-3.5 text-center transition ${
                dragActive
                  ? 'border-brand-primary bg-brand-primary/10'
                  : 'border-brand-border bg-brand-background'
              }`}
            >
              <Upload className="mx-auto mb-1.5 h-5 w-5 text-brand-primary" />
              <div className="text-xs font-semibold text-brand-secondary">
                Arraste arquivos .xml aqui
              </div>
              <p className="mt-0.5 text-[11px] text-brand-muted">
                ou escolha uma pasta/arquivos do seu computador
              </p>

              <div className="mt-3 grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => void handlePickFilesClick()}
                  disabled={uploading}
                  className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-brand-primary px-2.5 py-1.5 text-[11px] font-bold text-brand-background hover:opacity-95 disabled:opacity-50"
                >
                  <FileUp className="h-3.5 w-3.5" />
                  {uploading ? 'Enviando...' : 'Escolher XMLs'}
                </button>

                <button
                  type="button"
                  onClick={() => void handlePickNativeFolder()}
                  className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-brand-border bg-brand-surface px-2.5 py-1.5 text-[11px] font-semibold text-brand-secondary hover:border-brand-primary"
                >
                  <FolderOpen className="h-3.5 w-3.5 text-brand-primary" />
                  Abrir Pasta
                </button>
              </div>

              <input
                ref={fileInputRef}
                type="file"
                multiple
                accept=".xml,text/xml,application/xml"
                onChange={(e) => {
                  if (e.target.files) void handleUploadFileList(e.target.files);
                  e.target.value = '';
                }}
                className="hidden"
              />
            </div>

            {uploadMsg && (
              <div className="rounded-lg border border-brand-primary/30 bg-brand-background px-2.5 py-1.5 text-[11px] text-brand-secondary">
                {uploadMsg}
              </div>
            )}

            <div>
              <label className="mb-1 block text-[11px] font-semibold text-brand-muted">
                Caminho da pasta de XMLs
              </label>
              <input
                type="text"
                value={sourceDir}
                onChange={(e) => setSourceDir(e.target.value)}
                placeholder="Ex.: C:\Fiscal\NFes\2026-03 ou fixtures/nfe"
                className="w-full rounded-lg border border-brand-border bg-brand-background px-2.5 py-1.5 font-mono text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
              />
            </div>

            {sourceInfo && (
              <div className="rounded-xl border border-brand-border bg-brand-background p-2.5">
                <div className="flex items-center justify-between">
                  <span className="inline-flex items-center gap-1 font-semibold text-brand-secondary">
                    <CheckCircle2
                      className={`h-3.5 w-3.5 ${
                        sourceInfo.exists && sourceInfo.xml_count > 0
                          ? 'text-status-approved'
                          : 'text-status-excluded'
                      }`}
                    />
                    {sourceInfo.exists
                      ? `${sourceInfo.xml_count} arquivo(s) .xml`
                      : 'Pasta não encontrada'}
                  </span>
                </div>
                {sourceInfo.files.length > 0 && (
                  <ul className="mt-2 max-h-32 space-y-1 overflow-y-auto border-t border-brand-border pt-2 font-mono text-[10px] text-brand-muted">
                    {sourceInfo.files.map((fname) => (
                      <li key={fname} className="truncate">
                        • {fname}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </div>
        )}

        {/* === 2. FILTRO AUDITÁVEL === */}
        {/* === 1b. IMPORTAR SPED (EFD) === */}
        {node.type === 'ingest_sped' && (
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="font-bold text-brand-secondary">Arquivo SPED (EFD ICMS/IPI)</span>
              <button
                type="button"
                onClick={() => {
                  onUpdateNode(node.id, (prev) => ({
                    ...prev,
                    config: { ...prev.config, source_path: 'exemplo' },
                  }));
                  setUploadMsg('Arquivo de exemplo didático selecionado.');
                }}
                className="text-[11px] font-semibold text-brand-primary hover:underline"
              >
                Usar exemplo
              </button>
            </div>
            <div className="rounded-lg border border-brand-border bg-brand-background p-2.5">
              <div className="text-[11px] text-brand-muted">Arquivo atual</div>
              <div className="truncate font-mono text-[11px] text-brand-text">
                {String(node.config.source_path ?? 'exemplo') === 'exemplo'
                  ? 'Exemplo didático (fictício, com 3 problemas para encontrar)'
                  : String(node.config.source_path)}
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                disabled={uploading}
                onClick={() => spedInputRef.current?.click()}
                className="inline-flex items-center justify-center gap-1 rounded-lg border border-brand-border bg-brand-surface px-2 py-1.5 font-semibold text-brand-secondary hover:border-brand-primary disabled:opacity-50"
              >
                <Upload className="h-3.5 w-3.5 text-brand-primary" />
                {uploading ? 'Enviando...' : 'Enviar .txt'}
              </button>
              <button
                type="button"
                onClick={() => onOpenSpedExplorer(String(node.config.source_path ?? 'exemplo'))}
                className="inline-flex items-center justify-center gap-1 rounded-lg bg-brand-primary px-2 py-1.5 font-bold text-brand-background hover:opacity-95"
              >
                <FolderOpen className="h-3.5 w-3.5" />
                Abrir no Explorador
              </button>
            </div>
            <input
              ref={spedInputRef}
              type="file"
              accept=".txt,text/plain"
              className="hidden"
              onChange={(e) => {
                const file = e.target.files?.[0];
                e.target.value = '';
                if (!file) return;
                setUploading(true);
                setUploadMsg(null);
                fiscowApi
                  .uploadSped(file)
                  .then((res) => {
                    onUpdateNode(node.id, (prev) => ({
                      ...prev,
                      config: { ...prev.config, source_path: res.source_path },
                    }));
                    setUploadMsg('Arquivo "' + res.arquivo + '" pronto.');
                  })
                  .catch((err: unknown) =>
                    setUploadMsg(err instanceof Error ? err.message : 'Erro ao enviar o SPED.'),
                  )
                  .finally(() => setUploading(false));
              }}
            />
            {uploadMsg && <p className="text-[11px] text-brand-muted">{uploadMsg}</p>}
            <label className="block">
              <span className="mb-1 block font-semibold text-brand-secondary">
                Qual registro levar para o fluxo?
              </span>
              <select
                value={String(node.config.registro ?? 'C170')}
                onChange={(e) =>
                  onUpdateNode(node.id, (prev) => ({
                    ...prev,
                    config: { ...prev.config, registro: e.target.value },
                  }))
                }
                className="w-full rounded-md border border-brand-border bg-brand-surface px-2 py-1.5 text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
              >
                {SPED_REGISTERS.map((r) => (
                  <option key={r.value} value={r.value}>
                    {r.label}
                  </option>
                ))}
              </select>
              <span className="mt-1 block text-[11px] leading-snug text-brand-muted">
                Cada linha do registro vira uma linha da tabela, com os campos nomeados. Itens e
                resumos trazem também a chave e o número da nota pai (colunas c100_*). Linhas com
                erro de estrutura vão para a aba Excluídos.
              </span>
            </label>
          </div>
        )}

        {node.type === 'audit_filter' && (
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="font-bold text-brand-secondary">Condições do Filtro</span>
              <button
                type="button"
                onClick={handleAddCondition}
                className="inline-flex items-center gap-1 rounded-md bg-brand-primary px-2 py-1 text-[11px] font-bold text-brand-background hover:opacity-95"
              >
                <Plus className="h-3 w-3" />
                Condição
              </button>
            </div>

            {conditions.length === 0 ? (
              <div className="rounded-lg border border-dashed border-brand-border bg-brand-background p-3 text-center text-[11px] text-brand-muted">
                Nenhuma condição definida. Todos os registros passarão sem exclusões.
              </div>
            ) : (
              <div className="space-y-2.5">
                {conditions.map((cond, idx) => {
                  const isListOp = cond.operador === 'in' || cond.operador === 'not_in';
                  const displayVal = Array.isArray(cond.valor)
                    ? cond.valor.join(', ')
                    : String(cond.valor ?? '');

                  return (
                    <div
                      key={idx}
                      className="space-y-2 rounded-xl border border-brand-border bg-brand-background p-2.5"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-[10px] font-bold uppercase text-brand-muted">
                          Regra #{idx + 1}
                        </span>
                        <button
                          type="button"
                          onClick={() => handleRemoveCondition(idx)}
                          className="text-brand-muted hover:text-status-excluded"
                          title="Remover condição"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>

                      <select
                        value={cond.campo}
                        onChange={(e) => handleConditionChange(idx, { campo: e.target.value })}
                        className="w-full rounded-md border border-brand-border bg-brand-surface px-2 py-1 text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
                      >
                        {![...FILTER_FIELDS, ...SPED_FILTER_FIELDS].some(
                          (f) => f.value === cond.campo,
                        ) && <option value={cond.campo}>{cond.campo}</option>}
                        <optgroup label="Notas fiscais (XML)">
                          {FILTER_FIELDS.map((f) => (
                            <option key={f.value} value={f.value}>
                              {f.label}
                            </option>
                          ))}
                        </optgroup>
                        <optgroup label="SPED (EFD)">
                          {SPED_FILTER_FIELDS.map((f) => (
                            <option key={f.value} value={f.value}>
                              {f.label}
                            </option>
                          ))}
                        </optgroup>
                      </select>

                      <div className="grid grid-cols-2 gap-1.5">
                        <select
                          value={cond.operador}
                          onChange={(e) =>
                            handleConditionChange(idx, {
                              operador: e.target.value as FilterOperator,
                            })
                          }
                          className="rounded-md border border-brand-border bg-brand-surface px-2 py-1 text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
                        >
                          {FILTER_OPERATORS.map((op) => (
                            <option key={op.value} value={op.value}>
                              {op.label}
                            </option>
                          ))}
                        </select>

                        {cond.operador !== 'is_null' && cond.operador !== 'not_null' && (
                          <input
                            type="text"
                            value={displayVal}
                            onChange={(e) => {
                              const raw = e.target.value;
                              const parsed = isListOp
                                ? raw
                                    .split(',')
                                    .map((s) => s.trim())
                                    .filter(Boolean)
                                : raw;
                              handleConditionChange(idx, { valor: parsed });
                            }}
                            placeholder={isListOp ? '5102, 6102' : 'AUTORIZADA'}
                            className="rounded-md border border-brand-border bg-brand-surface px-2 py-1 text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
                          />
                        )}
                      </div>

                      <input
                        type="text"
                        value={cond.motivo_exclusao ?? ''}
                        onChange={(e) =>
                          handleConditionChange(idx, { motivo_exclusao: e.target.value })
                        }
                        placeholder="Motivo gravado na Trilha de Exclusões"
                        className="w-full rounded-md border border-brand-border bg-brand-surface px-2 py-1 text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
                      />
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}

        {/* === 3. REGRA FISCAL YAML === */}
        {node.type === 'legal_rule_apply' && (
          <div className="space-y-3">
            <div>
              <label className="mb-1 block font-bold text-brand-secondary">
                Pacote Declarativo de Regras (YAML)
              </label>
              <select
                value={selectedPackId}
                onChange={(e) =>
                  onUpdateNode(node.id, (prev) => ({
                    ...prev,
                    config: { ...prev.config, rule_pack: e.target.value },
                  }))
                }
                className="w-full rounded-lg border border-brand-border bg-brand-background px-2.5 py-2 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
              >
                {rulePacks.map((pack) => (
                  <option key={pack.pack_id} value={pack.pack_id}>
                    {pack.nome} (v{pack.versao})
                  </option>
                ))}
              </select>
            </div>

            {activePack && (
              <div className="space-y-2">
                <p className="text-[11px] leading-relaxed text-brand-muted">
                  {activePack.descricao}
                </p>
                <p className="text-[11px] text-brand-secondary">
                  <strong>Use com:</strong> {activePack.aplica_em}
                  {activePack.origem !== 'padrao' && (
                    <span className="ml-1 rounded bg-status-warning-bg px-1 font-semibold text-status-warning">
                      editado por você
                    </span>
                  )}
                </p>
                <button
                  type="button"
                  onClick={() => onOpenGuias()}
                  className="text-[11px] font-semibold text-brand-primary hover:underline"
                >
                  Ver ou editar estas regras na aba Guias SPED →
                </button>
                {activePack.regras.map((rule) => (
                  <div
                    key={rule.rule_id}
                    className="rounded-lg border border-brand-border bg-brand-background p-2.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-brand-secondary">{rule.titulo}</span>
                      <span className="shrink-0 rounded bg-status-approved-bg px-1.5 py-0.5 text-[10px] font-bold text-status-approved">
                        {rule.aliquota_do_campo
                          ? `alíquota de ${rule.aliquota_do_campo}`
                          : `${String(rule.aliquota_esperada).replace('.', ',')}%`}
                      </span>
                    </div>
                    <div className="mt-1 flex items-center gap-1 text-[10px] text-brand-muted">
                      <Scale className="h-3 w-3 shrink-0 text-brand-accent" />
                      <span>{rule.dispositivo_legal}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* === 3.5 AGRUPAR / TOTALIZAR === */}
        {node.type === 'group_aggregate' && (
          <div className="space-y-3">
            <div className="font-bold text-brand-secondary">Agrupar registros por:</div>
            <p className="text-[11px] text-brand-muted">
              Totaliza automaticamente quantidade de itens, valor dos produtos, base ICMS, ICMS
              destacado, ICMS esperado e diferença.
            </p>
            <div className="flex flex-wrap gap-1.5">
              {['cfop', 'uf_emit', 'uf_dest', 'ncm', 'cst_icms', 'status_nfe', 'situacao_fiscal'].map(
                (col) => {
                  const current =
                    (node.config.group_by as string[] | undefined) ?? ['cfop', 'uf_dest'];
                  const active = current.includes(col);
                  return (
                    <button
                      key={col}
                      type="button"
                      onClick={() => {
                        const next = active
                          ? current.filter((c) => c !== col)
                          : [...current, col];
                        onUpdateNode(node.id, (prev) => ({
                          ...prev,
                          config: { ...prev.config, group_by: next },
                        }));
                      }}
                      className={`rounded-md border px-2.5 py-1 font-mono text-[11px] font-semibold transition ${
                        active
                          ? 'border-brand-primary bg-brand-primary text-brand-background'
                          : 'border-brand-border bg-brand-background text-brand-muted hover:text-brand-text'
                      }`}
                    >
                      {col}
                    </button>
                  );
                },
              )}
            </div>
          </div>
        )}

        {/* === 3.6 CONSULTA SQL === */}
        {node.type === 'sql_transform' && (
          <div className="space-y-2.5">
            <label className="block font-bold text-brand-secondary">
              Consulta SQL DuckDB (tabela <code>input</code>)
            </label>
            <textarea
              rows={7}
              value={String(
                node.config.sql ??
                  'SELECT cfop, uf_dest, COUNT(*) AS itens, ROUND(SUM(v_icms), 2) AS total_icms FROM input GROUP BY cfop, uf_dest ORDER BY cfop',
              )}
              onChange={(e) =>
                onUpdateNode(node.id, (prev) => ({
                  ...prev,
                  config: { ...prev.config, sql: e.target.value },
                }))
              }
              className="w-full rounded-lg border border-brand-border bg-brand-background p-2.5 font-mono text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
            />
            <p className="text-[11px] text-brand-muted">
              Somente leitura (<code>SELECT</code> / <code>WITH</code>). Os dados da caixa conectada
              ficam disponíveis na tabela <code>input</code>.
            </p>
          </div>
        )}

        {/* === 3.7 EXPORTAR CSV === */}
        {node.type === 'export_csv' && (
          <div className="space-y-3">
            <div>
              <label className="mb-1 block font-bold text-brand-secondary">Nome do arquivo</label>
              <input
                type="text"
                value={String(node.config.filename ?? 'revisao_fiscal.csv')}
                onChange={(e) =>
                  onUpdateNode(node.id, (prev) => ({
                    ...prev,
                    config: { ...prev.config, filename: e.target.value },
                  }))
                }
                className="w-full rounded-lg border border-brand-border bg-brand-background px-2.5 py-2 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
              />
            </div>

            <div>
              <label className="mb-1 block font-bold text-brand-secondary">Separador CSV</label>
              <select
                value={String(node.config.delimiter ?? ';')}
                onChange={(e) =>
                  onUpdateNode(node.id, (prev) => ({
                    ...prev,
                    config: { ...prev.config, delimiter: e.target.value },
                  }))
                }
                className="w-full rounded-lg border border-brand-border bg-brand-background px-2.5 py-2 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
              >
                <option value=";">Ponto e vírgula ( ; ) — Excel Brasil</option>
                <option value=",">Vírgula ( , ) — Padrão internacional</option>
              </select>
            </div>

            <button
              type="button"
              disabled={!runId || !summary}
              onClick={async () => {
                if (!runId) return;
                const sep = String(node.config.delimiter ?? ';');
                const fname = String(node.config.filename ?? 'revisao_fiscal.csv');
                const csvText = await fiscowApi.exportNodeCsvText(runId, node.id, 'approved', sep);
                const api = window.pywebview?.api;
                if (api) {
                  const res = await api.save_text_file(fname, csvText, 'csv');
                  if (res.saved && res.path) setUploadMsg(`CSV salvo em: ${res.path}`);
                  return;
                }
                const blob = new Blob([csvText], { type: 'text/csv;charset=utf-8' });
                const url = URL.createObjectURL(blob);
                const link = document.createElement('a');
                link.href = url;
                link.download = fname;
                link.click();
                URL.revokeObjectURL(url);
              }}
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-brand-primary px-3 py-2 text-xs font-bold text-brand-background hover:opacity-95 disabled:opacity-40"
            >
              {runId && summary ? 'Salvar Planilha CSV' : 'Execute o fluxo para exportar CSV'}
            </button>
            {uploadMsg && (
              <div className="rounded-lg border border-brand-primary/30 bg-brand-background px-2.5 py-1.5 text-[11px] text-brand-secondary">
                {uploadMsg}
              </div>
            )}
          </div>
        )}

        {/* === 4. DOSSIÊ DIDÁTICO === */}
        {/* === SALVAR TABELA TRATADA NO LAKE (Spec 0005) === */}
        {node.type === 'lake_publish' && (
          <div className="space-y-3">
            <p className="leading-snug text-brand-text">
              Guarda o resultado da etapa anterior no <strong>Data Lake</strong> (Parquet, com CPF
              mascarado) junto com a <strong>rota de tratamento</strong>: arquivos de origem com
              código de integridade, cada caixa percorrida, regras e contagens.
            </p>
            <label className="block">
              <span className="mb-1 block font-semibold text-brand-secondary">Nome da tabela</span>
              <input
                type="text"
                value={String(node.config.table_name ?? '')}
                onChange={(e) =>
                  onUpdateNode(node.id, (prev) => ({
                    ...prev,
                    config: {
                      ...prev.config,
                      table_name: e.target.value.toLowerCase().replace(/[^a-z0-9_]/g, '_'),
                    },
                  }))
                }
                className="w-full rounded-md border border-brand-border bg-brand-background px-2 py-1.5 font-mono text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
              />
              <span className="mt-1 block text-[11px] text-brand-muted">
                Só letras minúsculas, números e "_". Executar de novo substitui a tabela.
              </span>
            </label>
            <label className="block">
              <span className="mb-1 block font-semibold text-brand-secondary">Descrição</span>
              <textarea
                rows={2}
                value={String(node.config.descricao ?? '')}
                onChange={(e) =>
                  onUpdateNode(node.id, (prev) => ({
                    ...prev,
                    config: { ...prev.config, descricao: e.target.value },
                  }))
                }
                placeholder="Ex.: Itens de saída de jan/2026 com ICMS conferido"
                className="w-full rounded-md border border-brand-border bg-brand-background p-2 text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
              />
            </label>
            <p className="text-[11px] text-brand-muted">
              A pasta usada é a do Data Lake configurada em Menu → Data Lake.
            </p>
          </div>
        )}

        {node.type === 'dossier_export' && (
          <div className="space-y-3">
            <div>
              <label className="mb-1 block font-bold text-brand-secondary">
                Título do Dossiê Exportado
              </label>
              <input
                type="text"
                value={String(node.config.title ?? 'Dossiê de Revisão Fiscal')}
                onChange={(e) =>
                  onUpdateNode(node.id, (prev) => ({
                    ...prev,
                    config: { ...prev.config, title: e.target.value },
                  }))
                }
                className="w-full rounded-lg border border-brand-border bg-brand-background px-2.5 py-2 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
              />
            </div>

            <div className="rounded-xl border border-brand-border bg-brand-background/60 p-2.5">
              <div className="mb-1 font-bold text-brand-secondary">Conteúdo do Dossiê</div>
              <p className="mb-2 text-[11px] leading-snug text-brand-muted">
                Escolha o que entra no relatório (HTML, Markdown e PDF). A escolha fica salva neste fluxo.
              </p>
              <DossierSectionsPicker
                value={Array.isArray(node.config.secoes) ? (node.config.secoes as string[]) : null}
                onChange={(secoes) =>
                  onUpdateNode(node.id, (prev) => ({ ...prev, config: { ...prev.config, secoes } }))
                }
              />
            </div>

            <button
              type="button"
              onClick={onOpenDossier}
              disabled={!hasDossier}
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-brand-primary px-3 py-2 text-xs font-bold text-brand-background hover:opacity-95 disabled:opacity-40"
            >
              <FileText className="h-4 w-4" />
              {hasDossier ? 'Abrir Dossiê Compilado' : 'Execute o fluxo para compilar'}
            </button>
          </div>
        )}

        {/* === 5. ANOTAÇÃO (STICKY NOTE) === */}
        {node.type === 'note' && (
          <div className="space-y-2.5">
            <label className="block font-bold text-brand-secondary">Texto da Anotação</label>
            <textarea
              rows={6}
              value={node.descricao_simples}
              onChange={(e) =>
                onUpdateNode(node.id, (prev) => ({
                  ...prev,
                  descricao_simples: e.target.value,
                }))
              }
              placeholder="Documente premissas fiscais, pareceres ou lembretes sobre este trecho do fluxo..."
              className="w-full rounded-lg border border-brand-border bg-brand-background p-2.5 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
            />
          </div>
        )}

        {/* === SEÇÃO RECOLHÍVEL: BASE LEGAL & DOCUMENTAÇÃO === */}
        {node.type !== 'note' && (
          <div className="border-t border-brand-border pt-3">
            <button
              type="button"
              onClick={() => setLegalOpen((v) => !v)}
              className="flex w-full items-center justify-between text-left font-bold text-brand-secondary"
            >
              <span className="inline-flex items-center gap-1.5">
                <BookOpen className="h-3.5 w-3.5 text-brand-primary" />
                Cartão Didático &amp; Base Legal
              </span>
              {legalOpen ? (
                <ChevronDown className="h-4 w-4 text-brand-muted" />
              ) : (
                <ChevronRight className="h-4 w-4 text-brand-muted" />
              )}
            </button>

            {legalOpen && (
              <div className="mt-2.5 space-y-2.5">
                <div>
                  <label className="mb-1 block text-[11px] font-semibold text-brand-muted">
                    Descrição em Linguagem Simples
                  </label>
                  <textarea
                    rows={3}
                    value={node.descricao_simples}
                    onChange={(e) =>
                      onUpdateNode(node.id, (prev) => ({
                        ...prev,
                        descricao_simples: e.target.value,
                      }))
                    }
                    className="w-full rounded-lg border border-brand-border bg-brand-background p-2 text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] font-semibold text-brand-muted">
                    Dispositivo Legal
                  </label>
                  <input
                    type="text"
                    value={node.base_legal.dispositivo_legal}
                    onChange={(e) =>
                      onUpdateNode(node.id, (prev) => ({
                        ...prev,
                        base_legal: { ...prev.base_legal, dispositivo_legal: e.target.value },
                      }))
                    }
                    className="w-full rounded-lg border border-brand-border bg-brand-background px-2 py-1.5 text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="mb-1 block text-[11px] font-semibold text-brand-muted">
                      Vigência
                    </label>
                    <input
                      type="text"
                      value={node.base_legal.vigencia_inicio ?? ''}
                      onChange={(e) =>
                        onUpdateNode(node.id, (prev) => ({
                          ...prev,
                          base_legal: { ...prev.base_legal, vigencia_inicio: e.target.value },
                        }))
                      }
                      placeholder="AAAA-MM-DD"
                      className="w-full rounded-lg border border-brand-border bg-brand-background px-2 py-1.5 text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-[11px] font-semibold text-brand-muted">
                      Fonte
                    </label>
                    <input
                      type="text"
                      value={node.base_legal.fonte ?? ''}
                      onChange={(e) =>
                        onUpdateNode(node.id, (prev) => ({
                          ...prev,
                          base_legal: { ...prev.base_legal, fonte: e.target.value },
                        }))
                      }
                      className="w-full rounded-lg border border-brand-border bg-brand-background px-2 py-1.5 text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
                    />
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Rodapé de ação rápida para ver dados da caixa */}
      {node.type !== 'note' && summary && (
        <div className="border-t border-brand-border bg-brand-background px-4 py-2.5">
          <button
            type="button"
            onClick={() => onOpenDataForNode(node.id)}
            className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-brand-border bg-brand-surface px-3 py-1.5 text-xs font-semibold text-brand-secondary hover:border-brand-primary"
          >
            <Table2 className="h-3.5 w-3.5 text-brand-primary" />
            Inspecionar Dados ({summary.approved_count} ✓ · {summary.excluded_count} ✕)
          </button>
        </div>
      )}
    </aside>
  );
};
