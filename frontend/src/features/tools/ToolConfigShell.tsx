/**
 * Padrão de configuração das ferramentas (Spec 0009, H3). Todas as ferramentas novas usam esta
 * moldura: cabeçalho (ícone, nome, descrição), colunas de entrada, parâmetros, validação e
 * Aplicar/Cancelar.
 *
 * A configuração é editada num rascunho: nada muda no fluxo até "Aplicar", e "Cancelar" volta ao
 * que estava. Ao aplicar, o backend confere o rascunho com as colunas reais; se houver erro, a
 * configuração anterior (válida) é mantida e as mensagens explicam o problema.
 */
import React, { useEffect, useMemo, useState } from 'react';
import { AlertTriangle, CheckCircle2, Loader2, RefreshCw } from 'lucide-react';
import { NODE_TEXT } from '../../content/labels';
import { useMode } from '../mode/ModeContext';
import { fiscowApi } from '../../services/api';
import type { ColumnInfo, ColumnKind, NodeDefinition } from '../../types/fiscow';
import { toolDef } from './catalog';
import type { InputColumnsState } from './useInputColumns';

export type Draft = Record<string, unknown>;

export const TIPO_ROTULO: Record<ColumnKind, string> = {
  texto: 'Texto',
  inteiro: 'Inteiro',
  decimal: 'Decimal',
  moeda: 'R$ (2 casas)',
  data: 'Data',
  logico: 'Verdadeiro/Falso',
};

export const inputCls =
  'w-full rounded-md border border-brand-border bg-brand-surface px-2 py-1 text-[11px] text-brand-text focus:border-brand-primary focus:outline-none';

interface ShellProps {
  node: NodeDefinition;
  columns: InputColumnsState;
  /** Conferência local de campos obrigatórios (antes de chamar o backend). */
  localIssues: (draft: Draft) => string[];
  onApply: (draft: Draft) => void;
  children: (draft: Draft, setDraft: (next: Draft) => void, colunas: ColumnInfo[]) => React.ReactNode;
}

export const ToolConfigShell: React.FC<ShellProps> = ({ node, columns, localIssues, onApply, children }) => {
  const { mode } = useMode();
  const [draft, setDraftState] = useState<Draft>(node.config);
  const [dirty, setDirty] = useState(false);
  const [errors, setErrors] = useState<string[]>([]);
  const [applying, setApplying] = useState(false);
  const [applied, setApplied] = useState(false);

  // Outra ferramenta selecionada, ou configuração mudou por fora (desfazer): recomeça do salvo
  useEffect(() => {
    if (!dirty) setDraftState(node.config);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [node.config]);
  useEffect(() => {
    setDraftState(node.config);
    setDirty(false);
    setErrors([]);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [node.id]);

  const setDraft = (next: Draft) => {
    setDraftState(next);
    setDirty(true);
    setApplied(false);
  };
  const issues = useMemo(() => localIssues(draft), [draft, localIssues]);
  const def = toolDef(node.type);
  const text = NODE_TEXT[node.type][mode];
  const colunas = columns.colunas ?? [];

  const apply = async () => {
    if (issues.length) {
      setErrors(issues);
      return;
    }
    setApplying(true);
    try {
      const erros = columns.colunas ? (await fiscowApi.validateTool(node.type, draft, columns.colunas)).erros : [];
      setErrors(erros);
      if (!erros.length) {
        onApply(draft);
        setDirty(false);
        setApplied(true);
      }
    } catch (err) {
      setErrors([err instanceof Error ? err.message : 'Não foi possível conferir a configuração.'])
    } finally {
      setApplying(false);
    }
  };

  return (
    <div className="space-y-3">
      {/* Cabeçalho: ícone, nome e descrição curta */}
      <div className="flex items-start gap-2 rounded-xl border border-brand-border bg-brand-background/60 p-2.5">
        <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-brand-border bg-brand-surface text-brand-primary">
          {def?.icon('h-4 w-4')}
        </span>
        <div className="min-w-0">
          <div className="text-xs font-bold text-brand-secondary">{text.titulo}</div>
          <p className="text-[11px] leading-snug text-brand-muted">{text.dica}</p>
        </div>
      </div>

      {/* Colunas de entrada */}
      <section aria-label="Colunas de entrada" className="rounded-xl border border-brand-border p-2.5">
        <div className="flex items-center justify-between gap-2">
          <span className="text-[11px] font-bold text-brand-secondary">
            Colunas que chegam {columns.colunas ? `(${columns.colunas.length})` : ''}
          </span>
          <button
            type="button"
            onClick={columns.carregar}
            disabled={columns.loading}
            className="inline-flex items-center gap-1 text-[11px] font-semibold text-brand-primary hover:underline disabled:opacity-50"
          >
            {columns.loading ? <Loader2 className="h-3 w-3 animate-spin" /> : <RefreshCw className="h-3 w-3" />}
            {columns.colunas ? 'Atualizar' : 'Carregar colunas'}
          </button>
        </div>
        {columns.colunas ? (
          <p className="mt-1 text-[10.5px] text-brand-muted">
            {columns.origem === 'ultima_execucao' ? 'Da última execução do fluxo.' : 'Lidas agora das etapas anteriores.'}{' '}
            {colunas.slice(0, 6).map((c) => c.nome).join(', ')}
            {colunas.length > 6 ? ` e mais ${colunas.length - 6}` : ''}
          </p>
        ) : (
          <p className="mt-1 text-[10.5px] leading-snug text-brand-muted">
            Clique em <b>Carregar colunas</b> para ler as colunas das etapas anteriores (executa só elas, sem
            salvar nada) ou execute o fluxo.
          </p>
        )}
        {columns.error && <p role="alert" className="mt-1 text-[11px] text-status-excluded">{columns.error}</p>}
      </section>

      {/* Parâmetros da ferramenta */}
      {children(draft, setDraft, colunas)}

      {/* Validação */}
      {errors.length > 0 && (
        <div role="alert" className="space-y-1 rounded-lg border border-status-excluded/40 bg-status-excluded-bg p-2.5">
          <div className="flex items-center gap-1 text-[11px] font-bold text-status-excluded">
            <AlertTriangle className="h-3.5 w-3.5" /> Corrija antes de aplicar
          </div>
          <ul className="list-disc space-y-0.5 pl-4 text-[11px] text-status-excluded">
            {errors.map((e) => (
              <li key={e}>{e}</li>
            ))}
          </ul>
          <p className="text-[10.5px] text-brand-muted">A configuração anterior continua valendo até você aplicar uma válida.</p>
        </div>
      )}
      {!errors.length && issues.length > 0 && dirty && (
        <p className="text-[11px] text-status-warning">Falta: {issues.join(' ')}</p>
      )}
      {!columns.colunas && dirty && (
        <p className="text-[10.5px] text-brand-muted">
          Sem as colunas carregadas, a conferência completa acontece ao executar o fluxo.
        </p>
      )}

      {/* Aplicar / Cancelar */}
      <div className="sticky bottom-0 flex items-center gap-2 border-t border-brand-border bg-brand-surface pt-2.5">
        <button
          type="button"
          onClick={() => void apply()}
          disabled={!dirty || applying}
          className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-brand-primary px-3 py-1.5 text-xs font-bold text-brand-background hover:opacity-95 disabled:opacity-40"
        >
          {applying && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
          Aplicar
        </button>
        <button
          type="button"
          onClick={() => {
            setDraftState(node.config);
            setDirty(false);
            setErrors([]);
          }}
          disabled={!dirty || applying}
          className="rounded-lg border border-brand-border px-3 py-1.5 text-xs font-semibold text-brand-secondary hover:border-brand-primary disabled:opacity-40"
        >
          Cancelar
        </button>
        {applied && !dirty && (
          <span className="inline-flex items-center gap-1 text-[11px] text-status-approved">
            <CheckCircle2 className="h-3.5 w-3.5" /> Aplicado
          </span>
        )}
        {dirty && <span className="text-[10.5px] text-brand-muted">Alterações não aplicadas</span>}
      </div>
    </div>
  );
};

/** Seleção de uma coluna (com o tipo). Aceita digitar quando as colunas ainda não foram carregadas. */
export const ColumnSelect: React.FC<{
  value: string;
  colunas: ColumnInfo[];
  onChange: (v: string) => void;
  placeholder?: string;
  ariaLabel: string;
  filtro?: (c: ColumnInfo) => boolean;
}> = ({ value, colunas, onChange, placeholder = 'Escolha a coluna', ariaLabel, filtro }) => {
  const opcoes = filtro ? colunas.filter(filtro) : colunas;
  if (!colunas.length) {
    return (
      <input value={value} onChange={(e) => onChange(e.target.value)} placeholder="Nome da coluna" aria-label={ariaLabel} className={inputCls} />
    );
  }
  return (
    <select value={value} onChange={(e) => onChange(e.target.value)} aria-label={ariaLabel} className={inputCls}>
      <option value="">{placeholder}</option>
      {value && !colunas.some((c) => c.nome === value) && <option value={value}>{value} (não chega mais)</option>}
      {opcoes.map((c) => (
        <option key={c.nome} value={c.nome}>
          {c.nome} · {TIPO_ROTULO[c.tipo]}
        </option>
      ))}
    </select>
  );
};

/** Várias colunas, como etiquetas clicáveis. */
export const ColumnChips: React.FC<{
  value: string[];
  colunas: ColumnInfo[];
  onChange: (v: string[]) => void;
  ariaLabel: string;
  filtro?: (c: ColumnInfo) => boolean;
}> = ({ value, colunas, onChange, ariaLabel, filtro }) => {
  const [digitada, setDigitada] = useState('');
  const opcoes = (filtro ? colunas.filter(filtro) : colunas).map((c) => c.nome);
  const todas = Array.from(new Set([...opcoes, ...value]));
  if (!colunas.length) {
    return (
      <div aria-label={ariaLabel} className="space-y-1">
        <div className="flex flex-wrap gap-1">
          {value.map((v) => (
            <button key={v} type="button" onClick={() => onChange(value.filter((x) => x !== v))} className="rounded border border-brand-primary bg-brand-primary/10 px-1.5 py-0.5 font-mono text-[10.5px] text-brand-primary">
              {v} ×
            </button>
          ))}
        </div>
        <input
          value={digitada}
          onChange={(e) => setDigitada(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && digitada.trim()) {
              e.preventDefault();
              onChange([...value, digitada.trim()]);
              setDigitada('');
            }
          }}
          placeholder="Digite a coluna e tecle Enter"
          className={inputCls}
        />
      </div>
    );
  }
  return (
    <div role="group" aria-label={ariaLabel} className="flex max-h-32 flex-wrap gap-1 overflow-y-auto">
      {todas.map((nome) => {
        const ativo = value.includes(nome);
        return (
          <button
            key={nome}
            type="button"
            aria-pressed={ativo}
            onClick={() => onChange(ativo ? value.filter((v) => v !== nome) : [...value, nome])}
            className={`rounded border px-1.5 py-0.5 font-mono text-[10.5px] transition ${
              ativo ? 'border-brand-primary bg-brand-primary text-brand-background' : 'border-brand-border bg-brand-background text-brand-muted hover:text-brand-text'
            }`}
          >
            {nome}
          </button>
        );
      })}
    </div>
  );
};
