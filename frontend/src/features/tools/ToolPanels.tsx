/**
 * Painéis de configuração das ferramentas genéricas (Spec 0009). Todos usam o ToolConfigShell:
 * rascunho → Aplicar/Cancelar → validação com as colunas reais.
 *
 * Nenhum painel contém regra fiscal: são operações genéricas sobre colunas.
 */
import React, { useEffect, useMemo, useRef, useState } from 'react';
import { ArrowDown, ArrowUp, Plus, Trash2 } from 'lucide-react';
import { fiscowApi } from '../../services/api';
import type { ColumnInfo, ColumnKind, FormulaFunction, NodeDefinition } from '../../types/fiscow';
import { ColumnChips, ColumnSelect, TIPO_ROTULO, ToolConfigShell, inputCls, type Draft } from './ToolConfigShell';
import type { InputColumnsState } from './useInputColumns';

type Cfg = Record<string, unknown>;
const list = <T extends Cfg>(v: unknown): T[] => (Array.isArray(v) ? (v as T[]) : []);
const str = (v: unknown): string => (typeof v === 'string' ? v : v == null ? '' : String(v));
const move = <T,>(arr: T[], i: number, d: -1 | 1): T[] => {
  const j = i + d;
  if (j < 0 || j >= arr.length) return arr;
  const next = [...arr];
  [next[i], next[j]] = [next[j], next[i]];
  return next;
};
const NUMERICOS: ColumnKind[] = ['inteiro', 'decimal', 'moeda'];

export interface ToolPanelProps {
  node: NodeDefinition;
  columns: InputColumnsState;
  onApply: (config: Draft) => void;
}

const Label: React.FC<{ children: React.ReactNode; hint?: string }> = ({ children, hint }) => (
  <div className="mb-1">
    <span className="text-[11px] font-bold text-brand-secondary">{children}</span>
    {hint && <p className="text-[10.5px] leading-snug text-brand-muted">{hint}</p>}
  </div>
);

const IconBtn: React.FC<{ onClick: () => void; title: string; children: React.ReactNode; danger?: boolean; disabled?: boolean }> = ({
  onClick,
  title,
  children,
  danger,
  disabled,
}) => (
  <button
    type="button"
    onClick={onClick}
    title={title}
    aria-label={title}
    disabled={disabled}
    className={`rounded p-0.5 text-brand-muted disabled:opacity-30 ${danger ? 'hover:text-status-excluded' : 'hover:text-brand-primary'}`}
  >
    {children}
  </button>
);

const AddBtn: React.FC<{ onClick: () => void; children: React.ReactNode }> = ({ onClick, children }) => (
  <button
    type="button"
    onClick={onClick}
    className="inline-flex items-center gap-1 rounded-md border border-dashed border-brand-border px-2 py-1 text-[11px] font-semibold text-brand-primary hover:border-brand-primary"
  >
    <Plus className="h-3 w-3" />
    {children}
  </button>
);

const Card: React.FC<{ titulo: string; acoes?: React.ReactNode; children: React.ReactNode }> = ({ titulo, acoes, children }) => (
  <div className="space-y-1.5 rounded-xl border border-brand-border bg-brand-background p-2.5">
    <div className="flex items-center justify-between">
      <span className="text-[10px] font-bold uppercase text-brand-muted">{titulo}</span>
      <div className="flex items-center gap-0.5">{acoes}</div>
    </div>
    {children}
  </div>
);

// ============================================================================ Fórmula

interface Formula extends Cfg {
  coluna: string;
  tipo: string;
  expressao: string;
}

const EXEMPLOS_FORMULA: { titulo: string; expressao: string }[] = [
  { titulo: 'Valor fixo', expressao: '"Revisado"' },
  { titulo: 'Conta entre colunas', expressao: '[v_prod] - [v_desc]' },
  { titulo: 'Condição', expressao: 'SE([v_prod] > 1000; "Alto"; "Normal")' },
  { titulo: 'Juntar textos', expressao: 'CONCATENAR([uf_emit]; "-"; [uf_dest])' },
];

export const FormulaPanel: React.FC<ToolPanelProps> = ({ node, columns, onApply }) => {
  const [funcoes, setFuncoes] = useState<FormulaFunction[]>([]);
  useEffect(() => {
    fiscowApi.getFormulaFunctions().then(setFuncoes).catch(() => setFuncoes([]));
  }, []);
  const localIssues = (d: Draft) => {
    const fs = list<Formula>(d.formulas);
    if (!fs.length) return ['Adicione pelo menos uma fórmula.'];
    return fs.flatMap((f, i) => [
      ...(str(f.coluna).trim() ? [] : [`Fórmula ${i + 1}: informe o nome da coluna.`]),
      ...(str(f.expressao).trim() ? [] : [`Fórmula ${i + 1}: escreva a expressão.`]),
    ]);
  };
  return (
    <ToolConfigShell node={node} columns={columns} localIssues={localIssues} onApply={onApply}>
      {(draft, setDraft, colunas) => {
        const fs = list<Formula>(draft.formulas);
        const set = (next: Formula[]) => setDraft({ ...draft, formulas: next });
        const patch = (i: number, p: Partial<Formula>) => set(fs.map((f, k) => (k === i ? { ...f, ...p } : f)));
        const inserir = (i: number, trecho: string) => {
          const atual = fs[i].expressao;
          patch(i, { expressao: atual ? `${atual} ${trecho}` : trecho });
        };
        return (
          <section aria-label="Fórmulas" className="space-y-2">
            <Label hint="Cada fórmula cria (ou substitui) uma coluna. Use [coluna] para citar colunas e ; para separar argumentos. Decimais com vírgula: 0,18.">
              Fórmulas
            </Label>
            {fs.map((f, i) => (
              <Card
                key={i}
                titulo={`Fórmula ${i + 1}`}
                acoes={
                  <>
                    <IconBtn title="Subir" onClick={() => set(move(fs, i, -1))} disabled={i === 0}>
                      <ArrowUp className="h-3.5 w-3.5" />
                    </IconBtn>
                    <IconBtn title="Descer" onClick={() => set(move(fs, i, 1))} disabled={i === fs.length - 1}>
                      <ArrowDown className="h-3.5 w-3.5" />
                    </IconBtn>
                    <IconBtn title="Remover fórmula" danger onClick={() => set(fs.filter((_, k) => k !== i))}>
                      <Trash2 className="h-3.5 w-3.5" />
                    </IconBtn>
                  </>
                }
              >
                <div className="grid grid-cols-[1fr_auto] gap-1.5">
                  <input value={f.coluna} onChange={(e) => patch(i, { coluna: e.target.value })} placeholder="Nome da nova coluna" aria-label={`Nome da coluna da fórmula ${i + 1}`} className={inputCls} />
                  <select value={f.tipo || 'automatico'} onChange={(e) => patch(i, { tipo: e.target.value })} aria-label={`Tipo da fórmula ${i + 1}`} className={`${inputCls} w-auto`}>
                    <option value="automatico">Tipo automático</option>
                    {(Object.keys(TIPO_ROTULO) as ColumnKind[]).map((t) => (
                      <option key={t} value={t}>
                        {TIPO_ROTULO[t]}
                      </option>
                    ))}
                  </select>
                </div>
                <textarea
                  value={f.expressao}
                  onChange={(e) => patch(i, { expressao: e.target.value })}
                  rows={3}
                  spellCheck={false}
                  placeholder='Ex.: SE([v_prod] > 1000; "Alto"; "Normal")'
                  aria-label={`Expressão da fórmula ${i + 1}`}
                  className={`${inputCls} font-mono`}
                />
                <div className="grid grid-cols-2 gap-1.5">
                  <select value="" onChange={(e) => e.target.value && inserir(i, `[${e.target.value}]`)} aria-label="Inserir coluna" className={inputCls}>
                    <option value="">+ Coluna…</option>
                    {colunas.map((c) => (
                      <option key={c.nome} value={c.nome}>
                        {c.nome} · {TIPO_ROTULO[c.tipo]}
                      </option>
                    ))}
                  </select>
                  <select value="" onChange={(e) => e.target.value && inserir(i, e.target.value)} aria-label="Inserir função" className={inputCls}>
                    <option value="">+ Função…</option>
                    {funcoes.map((fn) => (
                      <option key={fn.nome} value={fn.modelo} title={fn.descricao}>
                        {fn.nome} — {fn.descricao}
                      </option>
                    ))}
                  </select>
                </div>
              </Card>
            ))}
            <AddBtn onClick={() => set([...fs, { coluna: '', tipo: 'automatico', expressao: '' }])}>Fórmula</AddBtn>
            <details className="rounded-lg border border-brand-border p-2 text-[11px]">
              <summary className="cursor-pointer font-semibold text-brand-secondary">Exemplos (clique para usar)</summary>
              <ul className="mt-1.5 space-y-1">
                {EXEMPLOS_FORMULA.map((ex) => (
                  <li key={ex.titulo}>
                    <button
                      type="button"
                      onClick={() => set([...fs, { coluna: ex.titulo.toLowerCase().replace(/\s+/g, '_'), tipo: 'automatico', expressao: ex.expressao }])}
                      className="text-left hover:text-brand-primary"
                    >
                      <b>{ex.titulo}:</b> <code className="font-mono text-[10.5px]">{ex.expressao}</code>
                    </button>
                  </li>
                ))}
              </ul>
              <p className="mt-1.5 text-[10.5px] text-brand-muted">
                Os exemplos citam colunas de notas fiscais; troque pelas colunas que chegam aqui. Divisão por zero
                resulta em valor ausente.
              </p>
            </details>
          </section>
        );
      }}
    </ToolConfigShell>
  );
};

// ============================================================================ Selecionar colunas

interface SelCol extends Cfg {
  nome: string;
  manter: boolean;
  renomear: string;
  tipo: string;
}

/** Junta o que está salvo com as colunas que chegam: salvas na ordem salva; novas ao final. */
export function mergeSelect(salvas: SelCol[], colunas: ColumnInfo[]): SelCol[] {
  if (!colunas.length) return salvas;
  const conhecidas = new Set(salvas.map((c) => c.nome));
  return [...salvas, ...colunas.filter((c) => !conhecidas.has(c.nome)).map((c) => ({ nome: c.nome, manter: true, renomear: '', tipo: '' }))];
}

export const SelectPanel: React.FC<ToolPanelProps> = ({ node, columns, onApply }) => {
  const [busca, setBusca] = useState('');
  const localIssues = (d: Draft) => (list(d.colunas).length ? [] : ['Carregue as colunas e escolha quais manter.']);
  return (
    <ToolConfigShell node={node} columns={columns} localIssues={localIssues} onApply={onApply}>
      {(draft, setDraft, colunas) => {
        const rows = mergeSelect(list<SelCol>(draft.colunas), colunas);
        const tipos = new Map(colunas.map((c) => [c.nome, c.tipo]));
        const set = (next: SelCol[]) => setDraft({ ...draft, colunas: next });
        const patch = (nome: string, p: Partial<SelCol>) => set(rows.map((r) => (r.nome === nome ? { ...r, ...p } : r)));
        const termo = busca.trim().toLowerCase();
        const visiveis = rows.map((r, i) => ({ r, i })).filter(({ r }) => !termo || r.nome.toLowerCase().includes(termo) || r.renomear.toLowerCase().includes(termo));
        const mantidas = rows.filter((r) => r.manter).length;
        if (!rows.length) {
          return <p className="text-[11px] text-brand-muted">Carregue as colunas acima para escolher quais manter.</p>;
        }
        return (
          <section aria-label="Colunas" className="space-y-2">
            <Label hint="Desmarque para remover. Use as setas para mudar a ordem; renomeie e troque o tipo se precisar.">
              Colunas ({mantidas} de {rows.length} mantidas)
            </Label>
            <div className="flex gap-1.5">
              <input value={busca} onChange={(e) => setBusca(e.target.value)} placeholder="Buscar coluna…" aria-label="Buscar coluna" className={inputCls} />
              <button type="button" onClick={() => set(rows.map((r) => (visiveis.some((v) => v.r.nome === r.nome) ? { ...r, manter: true } : r)))} className="shrink-0 text-[11px] font-semibold text-brand-primary hover:underline">
                Todas
              </button>
              <button type="button" onClick={() => set(rows.map((r) => (visiveis.some((v) => v.r.nome === r.nome) ? { ...r, manter: false } : r)))} className="shrink-0 text-[11px] font-semibold text-brand-primary hover:underline">
                Nenhuma
              </button>
            </div>
            <div className="max-h-80 space-y-1 overflow-y-auto pr-0.5">
              {visiveis.map(({ r, i }) => {
                const ausente = colunas.length > 0 && !tipos.has(r.nome);
                return (
                  <div key={r.nome} className={`rounded-lg border p-1.5 ${r.manter ? 'border-brand-border bg-brand-background' : 'border-dashed border-brand-border opacity-60'}`}>
                    <div className="flex items-center gap-1.5">
                      <input type="checkbox" checked={r.manter} onChange={(e) => patch(r.nome, { manter: e.target.checked })} aria-label={`Manter ${r.nome}`} />
                      <span className="min-w-0 flex-1 truncate font-mono text-[11px]" title={r.nome}>
                        {r.nome}
                      </span>
                      {ausente ? (
                        <span className="text-[10px] text-status-excluded">não chega mais</span>
                      ) : (
                        <span className="text-[10px] text-brand-muted">{tipos.get(r.nome) ? TIPO_ROTULO[tipos.get(r.nome)!] : ''}</span>
                      )}
                      <IconBtn title={`Subir ${r.nome}`} onClick={() => set(move(rows, i, -1))} disabled={i === 0 || !!termo}>
                        <ArrowUp className="h-3 w-3" />
                      </IconBtn>
                      <IconBtn title={`Descer ${r.nome}`} onClick={() => set(move(rows, i, 1))} disabled={i === rows.length - 1 || !!termo}>
                        <ArrowDown className="h-3 w-3" />
                      </IconBtn>
                    </div>
                    {r.manter && (
                      <div className="mt-1 grid grid-cols-[1fr_auto] gap-1">
                        <input value={r.renomear} onChange={(e) => patch(r.nome, { renomear: e.target.value })} placeholder="Novo nome (opcional)" aria-label={`Renomear ${r.nome}`} className={inputCls} />
                        <select value={r.tipo} onChange={(e) => patch(r.nome, { tipo: e.target.value })} aria-label={`Tipo de ${r.nome}`} className={`${inputCls} w-auto`}>
                          <option value="">Manter tipo</option>
                          {(Object.keys(TIPO_ROTULO) as ColumnKind[]).map((t) => (
                            <option key={t} value={t}>
                              {TIPO_ROTULO[t]}
                            </option>
                          ))}
                        </select>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
            {termo && <p className="text-[10.5px] text-brand-muted">Limpe a busca para reordenar.</p>}
            <label className="flex items-start gap-1.5 text-[11px] text-brand-text">
              <input type="checkbox" checked={draft.manter_novas !== false} onChange={(e) => setDraft({ ...draft, colunas: rows, manter_novas: e.target.checked })} />
              <span>Manter colunas novas que surgirem depois (ao final). Desmarcado, só as colunas desta lista passam.</span>
            </label>
            <p className="text-[10.5px] text-brand-muted">
              Trocar o tipo nunca apaga valores: se algum valor não puder ser convertido, a execução para e mostra
              exemplos.
            </p>
          </section>
        );
      }}
    </ToolConfigShell>
  );
};

// ============================================================================ Ordenar

interface Criterio extends Cfg {
  coluna: string;
  direcao: 'asc' | 'desc';
}

export const SortPanel: React.FC<ToolPanelProps> = ({ node, columns, onApply }) => {
  const localIssues = (d: Draft) => {
    const cs = list<Criterio>(d.ordenacao);
    if (!cs.length) return ['Escolha pelo menos uma coluna para ordenar.'];
    return cs.some((c) => !str(c.coluna)) ? ['Há um critério de ordenação sem coluna.'] : [];
  };
  return (
    <ToolConfigShell node={node} columns={columns} localIssues={localIssues} onApply={onApply}>
      {(draft, setDraft, colunas) => {
        const cs = list<Criterio>(draft.ordenacao);
        const set = (next: Criterio[]) => setDraft({ ...draft, ordenacao: next });
        const patch = (i: number, p: Partial<Criterio>) => set(cs.map((c, k) => (k === i ? { ...c, ...p } : c)));
        return (
          <section aria-label="Ordenação" className="space-y-2">
            <Label hint="O 1º critério manda; os seguintes desempatam. Valores ausentes ficam no fim. Linhas empatadas mantêm a ordem em que chegaram.">
              Ordenar por
            </Label>
            {cs.map((c, i) => (
              <div key={i} className="flex items-center gap-1">
                <span className="w-4 shrink-0 text-center font-mono text-[10.5px] text-brand-muted">{i + 1}º</span>
                <div className="min-w-0 flex-1">
                  <ColumnSelect value={c.coluna} colunas={colunas} onChange={(v) => patch(i, { coluna: v })} ariaLabel={`Coluna do critério ${i + 1}`} />
                </div>
                <select value={c.direcao} onChange={(e) => patch(i, { direcao: e.target.value as Criterio['direcao'] })} aria-label={`Direção do critério ${i + 1}`} className={`${inputCls} w-auto`}>
                  <option value="asc">Crescente (A→Z, 0→9)</option>
                  <option value="desc">Decrescente (Z→A, 9→0)</option>
                </select>
                <IconBtn title="Subir" onClick={() => set(move(cs, i, -1))} disabled={i === 0}>
                  <ArrowUp className="h-3 w-3" />
                </IconBtn>
                <IconBtn title="Remover critério" danger onClick={() => set(cs.filter((_, k) => k !== i))}>
                  <Trash2 className="h-3 w-3" />
                </IconBtn>
              </div>
            ))}
            <AddBtn onClick={() => set([...cs, { coluna: '', direcao: 'asc' }])}>Critério</AddBtn>
          </section>
        );
      }}
    </ToolConfigShell>
  );
};

// ============================================================================ Ranking

const EMPATES: { value: string; nome: string; exemplo: string; explica: string }[] = [
  { value: 'competicao', nome: 'Competição (padrão)', exemplo: '1, 2, 2, 4', explica: 'empatados dividem a posição e a seguinte é pulada' },
  { value: 'densa', nome: 'Densa', exemplo: '1, 2, 2, 3', explica: 'empatados dividem a posição, sem pular' },
  { value: 'sequencial', nome: 'Sequencial', exemplo: '1, 2, 3, 4', explica: 'cada linha ganha uma posição; no empate vale a ordem de chegada' },
];

export const RankPanel: React.FC<ToolPanelProps> = ({ node, columns, onApply }) => {
  const localIssues = (d: Draft) => [
    ...(str(d.coluna) ? [] : ['Escolha a coluna de classificação.']),
    ...(str(d.nome_coluna).trim() ? [] : ['Informe o nome da coluna de posição.']),
  ];
  return (
    <ToolConfigShell node={node} columns={columns} localIssues={localIssues} onApply={onApply}>
      {(draft, setDraft, colunas) => (
        <section aria-label="Ranking" className="space-y-3">
          <div>
            <Label>Classificar pela coluna</Label>
            <ColumnSelect value={str(draft.coluna)} colunas={colunas} onChange={(v) => setDraft({ ...draft, coluna: v })} ariaLabel="Coluna de classificação" />
          </div>
          <div className="grid grid-cols-2 gap-1.5">
            <div>
              <Label>Posição 1 para</Label>
              <select value={str(draft.direcao) || 'desc'} onChange={(e) => setDraft({ ...draft, direcao: e.target.value })} aria-label="Direção do ranking" className={inputCls}>
                <option value="desc">o maior valor</option>
                <option value="asc">o menor valor</option>
              </select>
            </div>
            <div>
              <Label>Nome da coluna</Label>
              <input value={str(draft.nome_coluna)} onChange={(e) => setDraft({ ...draft, nome_coluna: e.target.value })} aria-label="Nome da coluna de posição" className={inputCls} />
            </div>
          </div>
          <div>
            <Label hint="Sem grupos, o ranking é geral. Com grupos, a contagem recomeça em cada grupo (ex.: por UF).">Ranking por grupo (opcional)</Label>
            <ColumnChips value={Array.isArray(draft.grupos) ? (draft.grupos as string[]) : []} colunas={colunas} onChange={(v) => setDraft({ ...draft, grupos: v })} ariaLabel="Colunas de grupo" />
          </div>
          <fieldset>
            <legend className="mb-1 text-[11px] font-bold text-brand-secondary">Empates — valores 100, 90, 90, 80 ficam:</legend>
            <div className="space-y-1">
              {EMPATES.map((e) => (
                <label key={e.value} className="flex items-start gap-1.5 text-[11px]">
                  <input type="radio" name={`empate-${node.id}`} checked={(str(draft.empate) || 'competicao') === e.value} onChange={() => setDraft({ ...draft, empate: e.value })} />
                  <span>
                    <b>{e.nome}</b> <code className="font-mono">{e.exemplo}</code> — {e.explica}.
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
          <p className="text-[10.5px] text-brand-muted">Valores ausentes ficam sem posição. A ordem das linhas não muda.</p>
        </section>
      )}
    </ToolConfigShell>
  );
};

// ============================================================================ Limpeza de dados

interface OpLimpeza extends Cfg {
  tipo: string;
  colunas?: string[];
  modo?: string;
  de?: string;
  para?: string;
  valor?: string;
}

const OPS_LIMPEZA: { tipo: string; nome: string; usaColunas: boolean }[] = [
  { tipo: 'aparar_espacos', nome: 'Remover espaços sobrando', usaColunas: true },
  { tipo: 'caixa', nome: 'Padronizar maiúsculas/minúsculas', usaColunas: true },
  { tipo: 'substituir', nome: 'Substituir valores', usaColunas: true },
  { tipo: 'vazio_para_nulo', nome: 'Texto vazio vira valor ausente', usaColunas: true },
  { tipo: 'preencher_ausentes', nome: 'Preencher valores ausentes', usaColunas: true },
  { tipo: 'remover_linhas_vazias', nome: 'Remover linhas totalmente vazias', usaColunas: false },
  { tipo: 'remover_duplicadas', nome: 'Remover linhas duplicadas', usaColunas: true },
];

/** Frase em linguagem simples do que o tratamento fará (transparência). */
export function descreverLimpeza(op: OpLimpeza): string {
  const cols = op.colunas?.length ? op.colunas.join(', ') : 'todas as colunas de texto';
  switch (op.tipo) {
    case 'aparar_espacos':
      return `Tirar espaços do início, do fim e repetidos em: ${cols}.`;
    case 'caixa':
      return `Escrever ${op.modo === 'minusculas' ? 'em minúsculas' : op.modo === 'titulo' ? 'com Iniciais Maiúsculas' : 'EM MAIÚSCULAS'}: ${cols}.`;
    case 'substituir':
      return `Trocar ${op.modo === 'contem' ? 'o trecho' : 'o valor exato'} “${op.de ?? ''}” por “${op.para ?? ''}” em: ${cols}.`;
    case 'vazio_para_nulo':
      return `Texto vazio (ou só espaços) passa a ser valor ausente em: ${cols}.`;
    case 'preencher_ausentes':
      return `Valores ausentes recebem “${op.valor ?? ''}” em: ${op.colunas?.length ? op.colunas.join(', ') : 'todas as colunas'}.`;
    case 'remover_linhas_vazias':
      return 'Linhas com todas as colunas vazias saem e vão para Excluídos, com o motivo.';
    case 'remover_duplicadas':
      return `Linhas repetidas (comparando ${op.colunas?.length ? op.colunas.join(', ') : 'todas as colunas'}) saem — fica a 1ª ocorrência; as demais vão para Excluídos.`;
    default:
      return op.tipo;
  }
}

export const CleaningPanel: React.FC<ToolPanelProps> = ({ node, columns, onApply }) => {
  const localIssues = (d: Draft) => {
    const ops = list<OpLimpeza>(d.operacoes);
    if (!ops.length) return ['Adicione pelo menos um tratamento.'];
    return ops.flatMap((o, i) => [
      ...(o.tipo === 'substituir' && !str(o.de) ? [`Tratamento ${i + 1}: informe o valor a substituir.`] : []),
      ...(o.tipo === 'preencher_ausentes' && !str(o.valor) ? [`Tratamento ${i + 1}: informe o valor de preenchimento.`] : []),
    ]);
  };
  return (
    <ToolConfigShell node={node} columns={columns} localIssues={localIssues} onApply={onApply}>
      {(draft, setDraft, colunas) => {
        const ops = list<OpLimpeza>(draft.operacoes);
        const set = (next: OpLimpeza[]) => setDraft({ ...draft, operacoes: next });
        const patch = (i: number, p: Partial<OpLimpeza>) => set(ops.map((o, k) => (k === i ? { ...o, ...p } : o)));
        const textoOuTodas = (c: ColumnInfo) => c.tipo === 'texto';
        return (
          <section aria-label="Tratamentos" className="space-y-2">
            <Label hint="Nada é feito automaticamente: só os tratamentos que você adicionar, na ordem da lista. Sem colunas marcadas, vale para todas as colunas de texto.">
              Tratamentos
            </Label>
            {ops.map((o, i) => {
              const def = OPS_LIMPEZA.find((d) => d.tipo === o.tipo);
              return (
                <Card
                  key={i}
                  titulo={`${i + 1}. ${def?.nome ?? o.tipo}`}
                  acoes={
                    <>
                      <IconBtn title="Subir" onClick={() => set(move(ops, i, -1))} disabled={i === 0}>
                        <ArrowUp className="h-3.5 w-3.5" />
                      </IconBtn>
                      <IconBtn title="Remover tratamento" danger onClick={() => set(ops.filter((_, k) => k !== i))}>
                        <Trash2 className="h-3.5 w-3.5" />
                      </IconBtn>
                    </>
                  }
                >
                  {def?.usaColunas && (
                    <ColumnChips
                      value={o.colunas ?? []}
                      colunas={colunas}
                      onChange={(v) => patch(i, { colunas: v })}
                      ariaLabel={`Colunas do tratamento ${i + 1}`}
                      filtro={o.tipo === 'preencher_ausentes' || o.tipo === 'remover_duplicadas' ? undefined : textoOuTodas}
                    />
                  )}
                  {o.tipo === 'caixa' && (
                    <select value={o.modo ?? 'maiusculas'} onChange={(e) => patch(i, { modo: e.target.value })} aria-label="Modo de caixa" className={inputCls}>
                      <option value="maiusculas">MAIÚSCULAS</option>
                      <option value="minusculas">minúsculas</option>
                      <option value="titulo">Iniciais Maiúsculas</option>
                    </select>
                  )}
                  {o.tipo === 'substituir' && (
                    <div className="grid grid-cols-2 gap-1">
                      <input value={o.de ?? ''} onChange={(e) => patch(i, { de: e.target.value })} placeholder="Trocar…" aria-label="Valor a substituir" className={inputCls} />
                      <input value={o.para ?? ''} onChange={(e) => patch(i, { para: e.target.value })} placeholder="…por (vazio = apagar)" aria-label="Novo valor" className={inputCls} />
                      <select value={o.modo ?? 'exato'} onChange={(e) => patch(i, { modo: e.target.value })} aria-label="Modo de substituição" className={`${inputCls} col-span-2`}>
                        <option value="exato">Só quando a célula for exatamente esse valor</option>
                        <option value="contem">Esse trecho onde aparecer dentro do texto</option>
                      </select>
                    </div>
                  )}
                  {o.tipo === 'preencher_ausentes' && (
                    <input value={o.valor ?? ''} onChange={(e) => patch(i, { valor: e.target.value })} placeholder="Valor de preenchimento (ex.: 0 ou N/D)" aria-label="Valor de preenchimento" className={inputCls} />
                  )}
                  <p className="text-[10.5px] text-brand-muted">→ {descreverLimpeza(o)}</p>
                </Card>
              );
            })}
            <select
              value=""
              onChange={(e) => {
                if (!e.target.value) return;
                const base: OpLimpeza = { tipo: e.target.value, colunas: [] };
                if (e.target.value === 'caixa') base.modo = 'maiusculas';
                if (e.target.value === 'substituir') Object.assign(base, { de: '', para: '', modo: 'exato' });
                if (e.target.value === 'preencher_ausentes') base.valor = '';
                set([...ops, base]);
              }}
              aria-label="Adicionar tratamento"
              className={inputCls}
            >
              <option value="">+ Adicionar tratamento…</option>
              {OPS_LIMPEZA.map((d) => (
                <option key={d.tipo} value={d.tipo}>
                  {d.nome}
                </option>
              ))}
            </select>
          </section>
        );
      }}
    </ToolConfigShell>
  );
};

// ============================================================================ Agregação

interface Calculo extends Cfg {
  coluna: string;
  operacao: string;
  nome: string;
}

const OPS_AGREGACAO: { value: string; nome: string; numerica: boolean }[] = [
  { value: 'soma', nome: 'Soma', numerica: true },
  { value: 'contagem', nome: 'Contagem de linhas', numerica: false },
  { value: 'contagem_distinta', nome: 'Contagem de distintos', numerica: false },
  { value: 'media', nome: 'Média', numerica: true },
  { value: 'minimo', nome: 'Mínimo', numerica: false },
  { value: 'maximo', nome: 'Máximo', numerica: false },
];

const sugerirNome = (op: string, coluna: string) => (coluna ? `${op}_${coluna}` : op === 'contagem' ? 'quantidade' : op);

export const AggregatePanel: React.FC<ToolPanelProps> = ({ node, columns, onApply }) => {
  const localIssues = (d: Draft) => {
    if (!Array.isArray(d.agregacoes)) return [];
    const aggs = list<Calculo>(d.agregacoes);
    if (!aggs.length) return ['Adicione pelo menos um cálculo.'];
    return aggs.some((a) => !str(a.nome).trim() || !str(a.operacao) || (a.operacao !== 'contagem' && !str(a.coluna))) ? ['Há um cálculo incompleto.'] : [];
  };
  return (
    <ToolConfigShell node={node} columns={columns} localIssues={localIssues} onApply={onApply}>
      {(draft, setDraft, colunas) => {
        const grupos = Array.isArray(draft.group_by) ? (draft.group_by as string[]) : ['cfop', 'uf_dest'];
        const personalizado = Array.isArray(draft.agregacoes);
        const aggs = list<Calculo>(draft.agregacoes);
        const set = (next: Calculo[]) => setDraft({ ...draft, group_by: grupos, agregacoes: next });
        const patch = (i: number, p: Partial<Calculo>) =>
          set(
            aggs.map((a, k) => {
              if (k !== i) return a;
              const novo = { ...a, ...p };
              // Nome sugerido acompanha a escolha enquanto o usuário não digitou um próprio
              if (('operacao' in p || 'coluna' in p) && (!a.nome || a.nome === sugerirNome(a.operacao, a.coluna))) {
                novo.nome = sugerirNome(novo.operacao, novo.coluna);
              }
              return novo;
            }),
          );
        const numerica = (c: ColumnInfo) => NUMERICOS.includes(c.tipo);
        return (
          <section aria-label="Agrupar e calcular" className="space-y-3">
            <div>
              <Label hint="Uma linha por combinação dessas colunas. Sem nenhuma, o resultado é uma única linha com o total geral.">Agrupar por</Label>
              <ColumnChips value={grupos} colunas={colunas} onChange={(v) => setDraft({ ...draft, group_by: v })} ariaLabel="Colunas de agrupamento" />
            </div>
            <fieldset className="space-y-1 text-[11px]">
              <legend className="mb-1 font-bold text-brand-secondary">Cálculos</legend>
              <label className="flex items-start gap-1.5">
                <input
                  type="radio"
                  name={`agg-modo-${node.id}`}
                  checked={!personalizado}
                  onChange={() => {
                    const rest: Draft = { ...draft, group_by: grupos };
                    delete rest.agregacoes;
                    setDraft(rest);
                  }}
                />
                <span>
                  <b>Totais padrão das notas</b> — quantidade de itens e soma das colunas de valor (como nas versões
                  anteriores).
                </span>
              </label>
              <label className="flex items-start gap-1.5">
                <input
                  type="radio"
                  name={`agg-modo-${node.id}`}
                  checked={personalizado}
                  onChange={() => setDraft({ ...draft, group_by: grupos, agregacoes: [{ coluna: '', operacao: 'contagem', nome: 'quantidade' }] })}
                />
                <span>
                  <b>Escolher os cálculos</b> — soma, contagem, média, mínimo e máximo, com o nome de cada resultado.
                </span>
              </label>
            </fieldset>
            {personalizado && (
              <div className="space-y-1.5">
                {aggs.map((a, i) => {
                  const op = OPS_AGREGACAO.find((o) => o.value === a.operacao);
                  return (
                    <Card
                      key={i}
                      titulo={`Cálculo ${i + 1}`}
                      acoes={
                        <IconBtn title="Remover cálculo" danger onClick={() => set(aggs.filter((_, k) => k !== i))}>
                          <Trash2 className="h-3.5 w-3.5" />
                        </IconBtn>
                      }
                    >
                      <div className="grid grid-cols-2 gap-1">
                        <select value={a.operacao} onChange={(e) => patch(i, { operacao: e.target.value })} aria-label={`Operação do cálculo ${i + 1}`} className={inputCls}>
                          {OPS_AGREGACAO.map((o) => (
                            <option key={o.value} value={o.value}>
                              {o.nome}
                            </option>
                          ))}
                        </select>
                        {a.operacao === 'contagem' ? (
                          <span className="self-center text-[10.5px] text-brand-muted">conta todas as linhas do grupo</span>
                        ) : (
                          <ColumnSelect value={a.coluna} colunas={colunas} onChange={(v) => patch(i, { coluna: v })} ariaLabel={`Coluna do cálculo ${i + 1}`} filtro={op?.numerica ? numerica : undefined} />
                        )}
                      </div>
                      <input value={a.nome} onChange={(e) => patch(i, { nome: e.target.value })} placeholder="Nome da coluna de resultado" aria-label={`Nome do resultado ${i + 1}`} className={inputCls} />
                    </Card>
                  );
                })}
                <AddBtn onClick={() => set([...aggs, { coluna: '', operacao: 'soma', nome: '' }])}>Cálculo</AddBtn>
              </div>
            )}
          </section>
        );
      }}
    </ToolConfigShell>
  );
};

// ============================================================================ Filtro (ampliado)

interface Condicao extends Cfg {
  campo: string;
  operador: string;
  valor?: unknown;
  motivo_exclusao?: string | null;
}

const OPERADORES: { value: string; label: string; familias: string[] }[] = [
  { value: 'eq', label: 'igual a', familias: ['texto', 'numero', 'data', 'logico'] },
  { value: 'neq', label: 'diferente de', familias: ['texto', 'numero', 'data', 'logico'] },
  { value: 'in', label: 'está na lista', familias: ['texto', 'numero'] },
  { value: 'not_in', label: 'fora da lista', familias: ['texto', 'numero'] },
  { value: 'gt', label: 'maior que', familias: ['texto', 'numero', 'data'] },
  { value: 'gte', label: 'maior ou igual', familias: ['texto', 'numero', 'data'] },
  { value: 'lt', label: 'menor que', familias: ['texto', 'numero', 'data'] },
  { value: 'lte', label: 'menor ou igual', familias: ['texto', 'numero', 'data'] },
  { value: 'contains', label: 'contém texto', familias: ['texto'] },
  { value: 'is_null', label: 'está vazio', familias: ['texto', 'numero', 'data', 'logico'] },
  { value: 'not_null', label: 'não está vazio', familias: ['texto', 'numero', 'data', 'logico'] },
];

export const familiaDe = (tipo: ColumnKind | undefined): string =>
  !tipo ? '' : tipo === 'logico' ? 'logico' : tipo === 'data' ? 'data' : NUMERICOS.includes(tipo) ? 'numero' : 'texto';

const PLACEHOLDER: Record<string, string> = { numero: '1500 ou 1.500,50', data: '31/12/2024', logico: 'Verdadeiro ou Falso', texto: 'AUTORIZADA' };

/** Sugestões de campos usuais quando as colunas ainda não foram carregadas (mantém o comportamento anterior). */
export interface CampoSugerido {
  value: string;
  label: string;
}

export const FilterPanel: React.FC<ToolPanelProps & { sugestoes: { grupo: string; campos: CampoSugerido[] }[] }> = ({
  node,
  columns,
  onApply,
  sugestoes,
}) => {
  const localIssues = (d: Draft) =>
    list<Condicao>(d.conditions).flatMap((c, i) => [
      ...(str(c.campo) ? [] : [`Condição ${i + 1}: escolha a coluna.`]),
      ...(c.operador !== 'is_null' && c.operador !== 'not_null' && (c.valor == null || c.valor === '' || (Array.isArray(c.valor) && !c.valor.length))
        ? [`Condição ${i + 1}: informe o valor.`]
        : []),
    ]);
  return (
    <ToolConfigShell node={node} columns={columns} localIssues={localIssues} onApply={onApply}>
      {(draft, setDraft, colunas) => (
        <FilterBody draft={draft} setDraft={setDraft} colunas={colunas} sugestoes={sugestoes} />
      )}
    </ToolConfigShell>
  );
};

const FilterBody: React.FC<{
  draft: Draft;
  setDraft: (d: Draft) => void;
  colunas: ColumnInfo[];
  sugestoes: { grupo: string; campos: CampoSugerido[] }[];
}> = ({ draft, setDraft, colunas, sugestoes }) => {
  const conds = list<Condicao>(draft.conditions);
  const logica = draft.logica === 'ou' ? 'ou' : 'e';
  const tipos = useMemo(() => new Map(colunas.map((c) => [c.nome, c.tipo])), [colunas]);
  const set = (next: Condicao[]) => setDraft({ ...draft, conditions: next });
  const patch = (i: number, p: Partial<Condicao>) => set(conds.map((c, k) => (k === i ? { ...c, ...p } : c)));
  return (
    <section aria-label="Condições do filtro" className="space-y-2">
      <div className="flex items-center justify-between gap-2">
        <span className="text-[11px] font-bold text-brand-secondary">Condições</span>
        <div role="radiogroup" aria-label="Combinar condições" className="flex overflow-hidden rounded-md border border-brand-border text-[11px] font-bold">
          {(['e', 'ou'] as const).map((l) => (
            <button
              key={l}
              type="button"
              role="radio"
              aria-checked={logica === l}
              onClick={() => setDraft({ ...draft, logica: l })}
              className={`px-2.5 py-0.5 ${logica === l ? 'bg-brand-primary text-brand-background' : 'text-brand-muted hover:text-brand-text'}`}
            >
              {l === 'e' ? 'E' : 'OU'}
            </button>
          ))}
        </div>
      </div>
      <p className="text-[10.5px] leading-snug text-brand-muted">
        {logica === 'e'
          ? 'E: a linha passa só se atender a todas as condições.'
          : 'OU: a linha passa se atender a pelo menos uma condição.'}{' '}
        Quem não passa vai para Excluídos, com o motivo.
      </p>
      {conds.length === 0 && (
        <div className="rounded-lg border border-dashed border-brand-border bg-brand-background p-3 text-center text-[11px] text-brand-muted">
          Nenhuma condição definida. Todos os registros passarão sem exclusões.
        </div>
      )}
      {conds.map((c, i) => {
        const familia = familiaDe(tipos.get(c.campo));
        const ops = familia ? OPERADORES.filter((o) => o.familias.includes(familia)) : OPERADORES;
        const opInvalido = familia && !ops.some((o) => o.value === c.operador);
        const lista = c.operador === 'in' || c.operador === 'not_in';
        const semValor = c.operador === 'is_null' || c.operador === 'not_null';
        return (
          <React.Fragment key={i}>
            {i > 0 && <div className="text-center text-[10px] font-bold uppercase text-brand-primary">{logica === 'e' ? 'e' : 'ou'}</div>}
            <Card
              titulo={`Condição ${i + 1}`}
              acoes={
                <IconBtn title="Remover condição" danger onClick={() => set(conds.filter((_, k) => k !== i))}>
                  <Trash2 className="h-3.5 w-3.5" />
                </IconBtn>
              }
            >
              {colunas.length ? (
                <ColumnSelect value={c.campo} colunas={colunas} onChange={(v) => patch(i, { campo: v })} ariaLabel={`Coluna da condição ${i + 1}`} />
              ) : (
                <select value={c.campo} onChange={(e) => patch(i, { campo: e.target.value })} aria-label={`Coluna da condição ${i + 1}`} className={inputCls}>
                  {!sugestoes.some((g) => g.campos.some((f) => f.value === c.campo)) && <option value={c.campo}>{c.campo || 'Escolha a coluna'}</option>}
                  {sugestoes.map((g) => (
                    <optgroup key={g.grupo} label={g.grupo}>
                      {g.campos.map((f) => (
                        <option key={f.value} value={f.value}>
                          {f.label}
                        </option>
                      ))}
                    </optgroup>
                  ))}
                </select>
              )}
              <div className="grid grid-cols-2 gap-1.5">
                <select value={c.operador} onChange={(e) => patch(i, { operador: e.target.value })} aria-label={`Operador da condição ${i + 1}`} className={inputCls}>
                  {opInvalido && <option value={c.operador}>(não vale para este tipo)</option>}
                  {ops.map((o) => (
                    <option key={o.value} value={o.value}>
                      {o.label}
                    </option>
                  ))}
                </select>
                {!semValor && (
                  <ValueInput
                    value={c.valor}
                    lista={lista}
                    onChange={(v) => patch(i, { valor: v })}
                    placeholder={lista ? 'valor1, valor2' : PLACEHOLDER[familia || 'texto']}
                    ariaLabel={`Valor da condição ${i + 1}`}
                  />
                )}
              </div>
              <input
                value={c.motivo_exclusao ?? ''}
                onChange={(e) => patch(i, { motivo_exclusao: e.target.value })}
                placeholder="Motivo gravado na Trilha de Exclusões"
                aria-label={`Motivo da condição ${i + 1}`}
                className={inputCls}
              />
            </Card>
          </React.Fragment>
        );
      })}
      <AddBtn
        onClick={() =>
          set([...conds, { campo: colunas[0]?.nome ?? 'cfop', operador: colunas.length ? 'eq' : 'in', valor: colunas.length ? '' : ['5102', '6102'], motivo_exclusao: 'Registro fora da condição definida no filtro' }])
        }
      >
        Condição
      </AddBtn>
    </section>
  );
};

/** Separa a lista por ";" quando houver (permite vírgula decimal), senão por ",". */
export function parseLista(raw: string): string[] {
  const sep = raw.includes(';') ? ';' : ',';
  return raw
    .split(sep)
    .map((s) => s.trim())
    .filter(Boolean);
}

/** Campo de valor que guarda o texto digitado (vírgulas e espaços não somem no meio da digitação). */
const ValueInput: React.FC<{
  value: unknown;
  lista: boolean;
  onChange: (v: unknown) => void;
  placeholder: string;
  ariaLabel: string;
}> = ({ value, lista, onChange, placeholder, ariaLabel }) => {
  const formatar = (v: unknown) => (Array.isArray(v) ? (v as unknown[]).join(', ') : str(v));
  const [texto, setTexto] = useState(() => formatar(value));
  const emitido = useRef<string>(JSON.stringify(value ?? null));
  useEffect(() => {
    // Valor mudou por fora (ex.: Cancelar ou outra condição): mostra o novo
    if (JSON.stringify(value ?? null) !== emitido.current) {
      emitido.current = JSON.stringify(value ?? null);
      setTexto(formatar(value));
    }
     
  }, [value]);
  return (
    <input
      value={texto}
      onChange={(e) => {
        const v = lista ? parseLista(e.target.value) : e.target.value;
        emitido.current = JSON.stringify(v);
        setTexto(e.target.value);
        onChange(v);
      }}
      placeholder={placeholder}
      aria-label={ariaLabel}
      className={inputCls}
    />
  );
};
