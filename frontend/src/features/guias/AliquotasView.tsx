/**
 * Alíquotas e conferências (Spec 0004, H3): os pacotes usados pela caixa "Conferir impostos",
 * em cartões visuais e editáveis. A edição fica salva à parte e pode ser restaurada.
 */
import React, { useEffect, useState } from 'react';
import { Plus, RotateCcw, Save, Trash2 } from 'lucide-react';
import { fiscowApi } from '../../services/api';
import type { FilterCondition, FilterOperator, LegalRule, LegalRulePack } from '../../types/fiscow';

const OPS: { value: FilterOperator; label: string }[] = [
  { value: 'eq', label: 'igual a' },
  { value: 'neq', label: 'diferente de' },
  { value: 'in', label: 'está entre' },
  { value: 'not_in', label: 'não está entre' },
  { value: 'gt', label: 'maior que' },
  { value: 'lt', label: 'menor que' },
];

const ORIGEM: Record<LegalRulePack['origem'], string> = {
  padrao: 'Padrão do Fiscow',
  editado: 'Editado por você',
  novo: 'Criado por você',
};

function condText(c: FilterCondition): string {
  const op = OPS.find((o) => o.value === c.operador)?.label ?? c.operador;
  const v = Array.isArray(c.valor) ? (c.valor as unknown[]).join(', ') : String(c.valor ?? '');
  return `${c.campo} ${op} ${v}`;
}

export interface AliquotasViewProps {
  /** Abre direto neste pacote (endereço regras/{pack_id}/{rule_id}, Spec 0017). */
  focusPackId?: string;
  /** Rola até esta regra e a destaca. */
  focusRuleId?: string;
}

export const AliquotasView: React.FC<AliquotasViewProps> = ({ focusPackId, focusRuleId }) => {
  const [packs, setPacks] = useState<LegalRulePack[]>([]);
  const [destaque, setDestaque] = useState<string | null>(null);
  const [packId, setPackId] = useState<string>('');
  const [draft, setDraft] = useState<LegalRulePack | null>(null);
  const [dirty, setDirty] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const load = (keep?: string) =>
    fiscowApi.getRulePacks().then((list) => {
      setPacks(list);
      const id = keep && list.some((p) => p.pack_id === keep) ? keep : (list[0]?.pack_id ?? '');
      setPackId(id);
      setDraft(structuredClone(list.find((p) => p.pack_id === id) ?? null));
      setDirty(false);
    });

  useEffect(() => {
    void load(focusPackId);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- carga inicial; o foco tem efeito próprio
  }, []);

  // Link para uma regra (Sankey, "Conferir impostos"): abre o pacote e destaca a regra
  useEffect(() => {
    if (!focusPackId || !packs.length) return;
    if (focusPackId !== packId && packs.some((p) => p.pack_id === focusPackId)) select(focusPackId);
    if (!focusRuleId) return;
    setDestaque(focusRuleId);
    const timer = window.setTimeout(() => {
      document.getElementById(`regra-${focusRuleId}`)?.scrollIntoView({ block: 'center', behavior: 'smooth' });
    }, 50);
    const apaga = window.setTimeout(() => setDestaque(null), 4000);
    return () => {
      window.clearTimeout(timer);
      window.clearTimeout(apaga);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- reage só a um novo foco ou à carga
  }, [focusPackId, focusRuleId, packs]);

  const select = (id: string) => {
    if (dirty && !window.confirm('Descartar as alterações não salvas?')) return;
    setPackId(id);
    setDraft(structuredClone(packs.find((p) => p.pack_id === id) ?? null));
    setDirty(false);
    setMsg(null);
  };

  const updateRule = (idx: number, patch: Partial<LegalRule>) => {
    setDraft((d) => (d ? { ...d, regras: d.regras.map((r, i) => (i === idx ? { ...r, ...patch } : r)) } : d));
    setDirty(true);
  };

  const save = async () => {
    if (!draft) return;
    setSaving(true);
    setMsg(null);
    try {
      await fiscowApi.saveRulePack(draft);
      await load(draft.pack_id);
      setMsg('Pacote salvo. A ferramenta "Conferir impostos" usa esta versão na próxima execução.');
    } catch (err) {
      setMsg(err instanceof Error ? `Não foi possível salvar: ${err.message}` : 'Não foi possível salvar.');
    } finally {
      setSaving(false);
    }
  };

  const restore = async () => {
    if (!draft) return;
    setSaving(true);
    try {
      await fiscowApi.restoreRulePack(draft.pack_id);
      await load(draft.pack_id);
      setMsg('Pacote restaurado para o padrão do Fiscow.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="flex h-full min-h-0 text-xs">
      <ul className="w-72 shrink-0 space-y-1.5 overflow-y-auto border-r border-brand-border bg-brand-surface p-3" aria-label="Pacotes de conferência">
        {packs.map((p) => (
          <li key={p.pack_id}>
            <button
              type="button"
              onClick={() => select(p.pack_id)}
              aria-current={p.pack_id === packId ? 'true' : undefined}
              className={`w-full rounded-lg border p-2.5 text-left transition ${
                p.pack_id === packId ? 'border-brand-primary bg-brand-primary/10' : 'border-brand-border hover:border-brand-primary/60'
              }`}
            >
              <div className="flex items-center gap-1.5">
                <span className="rounded bg-brand-secondary px-1.5 py-0.5 text-[10px] font-bold text-brand-surface">{p.tributo}</span>
                {p.origem !== 'padrao' && <span className="text-[10px] font-semibold text-status-warning">{ORIGEM[p.origem]}</span>}
              </div>
              <div className="mt-1 font-semibold leading-snug text-brand-secondary">{p.nome}</div>
              <div className="mt-0.5 text-[10.5px] text-brand-muted">{p.aplica_em}</div>
            </button>
          </li>
        ))}
      </ul>

      <div className="min-w-0 flex-1 overflow-y-auto p-5">
        {!draft ? (
          <p className="text-brand-muted">Carregando pacotes...</p>
        ) : (
          <div className="mx-auto max-w-3xl space-y-4">
            <header className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="text-base font-extrabold text-brand-secondary">{draft.nome}</h2>
                <p className="mt-1 leading-snug text-brand-text">{draft.descricao}</p>
                <p className="mt-1 text-[11px] text-brand-muted">
                  Confere <code>{draft.campo_valor}</code> = <code>{draft.campo_base}</code> × alíquota · versão {draft.versao} ·{' '}
                  {ORIGEM[draft.origem]}
                </p>
              </div>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => void restore()}
                  disabled={saving || draft.origem === 'padrao'}
                  className="inline-flex items-center gap-1 rounded-lg border border-brand-border bg-brand-surface px-2.5 py-1.5 font-semibold text-brand-secondary disabled:opacity-40"
                >
                  <RotateCcw className="h-3.5 w-3.5" aria-hidden /> Restaurar
                </button>
                <button
                  type="button"
                  onClick={() => void save()}
                  disabled={saving || !dirty}
                  className="inline-flex items-center gap-1 rounded-lg bg-brand-primary px-3 py-1.5 font-bold text-brand-background disabled:opacity-40"
                >
                  <Save className="h-3.5 w-3.5" aria-hidden /> Salvar
                </button>
              </div>
            </header>
            {msg && <p role="status" className="rounded-lg bg-brand-primary/10 p-2 text-brand-secondary">{msg}</p>}

            <ol className="space-y-3">
              {draft.regras.map((rule, idx) => (
                <li
                  key={`${rule.rule_id}-${idx}`}
                  id={`regra-${rule.rule_id}`}
                  className={`rounded-xl border bg-brand-surface p-3 transition ${
                    destaque === rule.rule_id ? 'border-brand-primary ring-2 ring-brand-primary/40' : 'border-brand-border'
                  }`}
                >
                  <div className="flex items-start gap-3">
                    <div className="flex h-14 w-20 shrink-0 flex-col items-center justify-center rounded-lg bg-brand-primary/10 text-brand-primary">
                      {rule.aliquota_do_campo ? (
                        <span className="px-1 text-center text-[10px] font-semibold leading-tight">alíquota da própria linha</span>
                      ) : (
                        <>
                          <input
                            aria-label={`Alíquota da regra ${rule.titulo}`}
                            value={String(rule.aliquota_esperada ?? '').replace('.', ',')}
                            onChange={(e) => {
                              const n = Number(e.target.value.replace(',', '.'));
                              if (e.target.value === '' || Number.isFinite(n)) updateRule(idx, { aliquota_esperada: e.target.value === '' ? null : n });
                            }}
                            inputMode="decimal"
                            className="w-14 bg-transparent text-center text-lg font-extrabold focus:outline-none"
                          />
                          <span className="text-[10px] font-semibold">%</span>
                        </>
                      )}
                    </div>
                    <div className="min-w-0 flex-1 space-y-1.5">
                      <input
                        aria-label="Título da regra"
                        value={rule.titulo}
                        onChange={(e) => updateRule(idx, { titulo: e.target.value })}
                        className="w-full bg-transparent text-xs font-bold text-brand-secondary focus:outline-none"
                      />
                      <div className="flex flex-wrap gap-1">
                        <span className="text-[11px] text-brand-muted">Vale quando:</span>
                        {rule.condicoes.length === 0 && <span className="text-[11px] text-brand-muted">sempre</span>}
                        {rule.condicoes.map((c, ci) => (
                          <span key={ci} className="rounded-full bg-brand-background px-2 py-0.5 font-mono text-[10.5px] text-brand-text" title={condText(c)}>
                            {condText(c).length > 70 ? `${condText(c).slice(0, 70)}…` : condText(c)}
                          </span>
                        ))}
                      </div>
                      <label className="block text-[11px] text-brand-muted">
                        Base legal
                        <input
                          value={rule.dispositivo_legal}
                          onChange={(e) => updateRule(idx, { dispositivo_legal: e.target.value })}
                          className="mt-0.5 w-full rounded border border-brand-border bg-brand-background px-2 py-1 text-[11px] text-brand-text"
                        />
                      </label>
                      <label className="block text-[11px] text-brand-muted">
                        Fonte (publicação oficial ou endereço onde a regra pode ser conferida)
                        <input
                          value={rule.fonte ?? ''}
                          onChange={(e) => updateRule(idx, { fonte: e.target.value || null })}
                          className="mt-0.5 w-full rounded border border-brand-border bg-brand-background px-2 py-1 text-[11px] text-brand-text"
                        />
                      </label>
                      <div className="flex flex-wrap gap-3">
                        <label className="text-[11px] text-brand-muted">
                          Vigência desde
                          <input
                            type="date"
                            value={rule.vigencia_inicio}
                            onChange={(e) => updateRule(idx, { vigencia_inicio: e.target.value })}
                            className="ml-1 rounded border border-brand-border bg-brand-background px-1.5 py-0.5 text-[11px] text-brand-text"
                          />
                        </label>
                        <label
                          className="text-[11px] text-brand-muted"
                          title="Notas emitidas depois desta data não são conferidas por esta regra (vão para os Excluídos com o motivo). Deixe vazio se a regra continua valendo."
                        >
                          até
                          <input
                            type="date"
                            value={rule.vigencia_fim ?? ''}
                            min={rule.vigencia_inicio}
                            onChange={(e) => updateRule(idx, { vigencia_fim: e.target.value || null })}
                            className="ml-1 rounded border border-brand-border bg-brand-background px-1.5 py-0.5 text-[11px] text-brand-text"
                          />
                        </label>
                        <label className="text-[11px] text-brand-muted">
                          Tolerância R$
                          <input
                            value={String(rule.tolerancia_valor).replace('.', ',')}
                            onChange={(e) => {
                              const n = Number(e.target.value.replace(',', '.'));
                              if (Number.isFinite(n) && n >= 0) updateRule(idx, { tolerancia_valor: n });
                            }}
                            inputMode="decimal"
                            className="ml-1 w-16 rounded border border-brand-border bg-brand-background px-1.5 py-0.5 text-right text-[11px] text-brand-text"
                          />
                        </label>
                      </div>
                    </div>
                    <button
                      type="button"
                      aria-label={`Remover a regra ${rule.titulo}`}
                      disabled={draft.regras.length <= 1}
                      onClick={() => {
                        setDraft((d) => (d ? { ...d, regras: d.regras.filter((_, i) => i !== idx) } : d));
                        setDirty(true);
                      }}
                      className="rounded p-1 text-brand-muted hover:text-status-excluded disabled:opacity-30"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </li>
              ))}
            </ol>
            <button
              type="button"
              onClick={() => {
                const base = draft.regras[draft.regras.length - 1];
                setDraft({
                  ...draft,
                  regras: [
                    ...draft.regras,
                    { ...structuredClone(base), rule_id: `${base.rule_id}_COPIA_${draft.regras.length + 1}`, titulo: `${base.titulo} (cópia)` },
                  ],
                });
                setDirty(true);
              }}
              className="inline-flex items-center gap-1 rounded-lg border border-dashed border-brand-border px-3 py-1.5 font-semibold text-brand-primary hover:border-brand-primary"
            >
              <Plus className="h-3.5 w-3.5" aria-hidden /> Duplicar a última regra para criar outra
            </button>
            <p className="text-[11px] text-brand-muted">
              As regras são lidas de cima para baixo: cada linha é conferida pela primeira regra cujas
              condições ela atende. Linhas sem regra vão para a aba Excluídos.
            </p>
          </div>
        )}
      </div>
    </div>
  );
};
