/** Registros e campos do Guia: lista pesquisável + ficha didática do registro (Spec 0004, H1). */
import React, { useEffect, useMemo, useState } from 'react';
import { Search } from 'lucide-react';
import { fiscowApi } from '../../services/api';
import type { GuiaRegistro, GuiaRegistroResumo, RegraEdicao, SpedKind } from '../../types/fiscow';
import { RuleRow } from './RuleRow';

const OBRIG: Record<string, string> = {
  O: 'Obrigatório',
  OC: 'Se houver',
  N: 'Não informar',
  S: 'Obrigatório',
};

interface RegistrosViewProps {
  sped: SpedKind;
  initial: string | null;
  /** Campo a destacar no registro aberto (endereço guias/{sped}/{registro}/{campo}, Spec 0017). */
  campo?: string | null;
  onRulesChanged: () => void;
}

export const RegistrosView: React.FC<RegistrosViewProps> = ({ sped, initial, campo, onRulesChanged }) => {
  const [lista, setLista] = useState<GuiaRegistroResumo[]>([]);
  const [q, setQ] = useState('');
  const [codigo, setCodigo] = useState<string | null>(initial);
  const [registro, setRegistro] = useState<GuiaRegistro | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fiscowApi
      .getGuiaRegistros(sped)
      .then((r) => {
        if (cancelled) return;
        setLista(r);
        setCodigo((c) => (c && r.some((x) => x.codigo === c) ? c : r.find((x) => x.codigo === 'C100')?.codigo ?? r[0]?.codigo ?? null));
      })
      .catch(() => setLista([]));
    return () => {
      cancelled = true;
    };
  }, [sped]);

  useEffect(() => {
    if (initial) setCodigo(initial);
  }, [initial]);

  useEffect(() => {
    if (!codigo) return;
    let cancelled = false;
    setRegistro(null);
    fiscowApi
      .getGuiaRegistro(sped, codigo)
      .then((r) => {
        if (!cancelled) setRegistro(r);
      })
      .catch((err: unknown) => setError(err instanceof Error ? err.message : 'Erro ao abrir o registro.'));
    return () => {
      cancelled = true;
    };
  }, [sped, codigo]);

  // Link "o que é este campo": rola até o campo e o destaca depois que o registro carrega
  useEffect(() => {
    if (!campo || !registro) return;
    const timer = window.setTimeout(() => {
      document.getElementById(`campo-${campo}`)?.scrollIntoView({ block: 'center', behavior: 'smooth' });
    }, 50);
    return () => window.clearTimeout(timer);
  }, [campo, registro]);

  const filtrada = useMemo(() => {
    const t = q.trim().toLowerCase();
    if (!t) return lista;
    return lista.filter((r) => r.codigo.toLowerCase().includes(t) || r.titulo.toLowerCase().includes(t));
  }, [lista, q]);

  const handleRule = async (id: string, edit: RegraEdicao) => {
    setSaving(true);
    setError(null);
    try {
      await fiscowApi.saveGuiaRegras(sped, { [id]: edit });
      if (codigo) setRegistro(await fiscowApi.getGuiaRegistro(sped, codigo));
      onRulesChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Não foi possível salvar a regra.');
    } finally {
      setSaving(false);
    }
  };

  const temGrupo = Boolean(registro?.campos.some((c) => c.grupo));

  const regrasPorCampo = useMemo(() => {
    const map = new Map<string, GuiaRegistro['regras']>();
    for (const r of registro?.regras ?? []) {
      const list = map.get(r.campo) ?? [];
      list.push(r);
      map.set(r.campo, list);
    }
    return map;
  }, [registro]);

  return (
    <div className="flex h-full min-h-0">
      <div className="flex w-72 shrink-0 flex-col border-r border-brand-border bg-brand-surface">
        <div className="relative border-b border-brand-border p-2">
          <Search className="pointer-events-none absolute left-4 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-brand-muted" aria-hidden />
          <input
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Buscar: C190, nota, inventário..."
            aria-label="Buscar registro"
            className="w-full rounded-md border border-brand-border bg-brand-background py-1.5 pl-7 pr-2 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
          />
        </div>
        <ul className="flex-1 overflow-y-auto p-1" aria-label="Registros do Guia">
          {filtrada.map((r) => (
            <li key={r.codigo}>
              <button
                type="button"
                onClick={() => setCodigo(r.codigo)}
                aria-current={codigo === r.codigo ? 'true' : undefined}
                style={{ paddingLeft: `${8 + Math.max(0, (r.nivel ?? 1) - 1) * 10}px` }}
                className={`flex w-full items-start gap-2 rounded-md py-1.5 pr-2 text-left text-[11.5px] ${
                  codigo === r.codigo ? 'bg-brand-primary/10 text-brand-primary' : 'text-brand-text hover:bg-brand-background'
                }`}
              >
                <code className="shrink-0 font-mono font-bold">{r.codigo}</code>
                <span className="line-clamp-2 leading-snug">{r.titulo}</span>
              </button>
            </li>
          ))}
        </ul>
      </div>

      <article className="min-w-0 flex-1 overflow-y-auto p-5 text-xs">
        {error && <p role="alert" className="mb-3 rounded bg-status-excluded-bg p-2 text-status-excluded">{error}</p>}
        {!registro ? (
          <p className="text-brand-muted">Carregando registro...</p>
        ) : (
          <div className="mx-auto max-w-4xl space-y-4">
            <header>
              <div className="flex items-baseline gap-2">
                <code className="rounded border border-brand-border bg-brand-surface px-1.5 font-mono text-sm font-bold text-brand-secondary">
                  {registro.codigo}
                </code>
                <h2 className="text-sm font-bold text-brand-secondary">{registro.titulo}</h2>
              </div>
              {registro.nivel !== null ? (
                <p className="mt-1 text-[11px] text-brand-muted">
                  Nível hierárquico {registro.nivel} · Ocorrência: {registro.ocorrencia || '—'}
                </p>
              ) : (
                <p className="mt-1 text-[11px] text-brand-muted">Evento enviado em XML</p>
              )}
            </header>
            {registro.descricao && (
              <p className="whitespace-pre-line leading-relaxed text-brand-text">{registro.descricao.slice(0, 1400)}</p>
            )}
            {registro.validacao_registro && (
              <p className="rounded-lg border border-brand-border bg-brand-surface p-3 leading-snug text-brand-text">
                {registro.validacao_registro.slice(0, 1600)}
              </p>
            )}
            {registro.orientacoes && (
              <details className="rounded-lg border border-brand-border bg-brand-surface p-3">
                <summary className="cursor-pointer text-[11.5px] font-semibold text-brand-primary">
                  Orientações de preenchimento do manual
                </summary>
                <p className="mt-2 whitespace-pre-line leading-relaxed text-brand-text">{registro.orientacoes}</p>
              </details>
            )}

            <section aria-labelledby="campos-titulo">
              <h3 id="campos-titulo" className="mb-2 text-xs font-bold text-brand-secondary">
                Campos ({registro.campos.length})
              </h3>
              <div className="overflow-x-auto rounded-xl border border-brand-border bg-brand-surface">
                <table className="w-full text-[11.5px]">
                  <thead>
                    <tr className="border-b border-brand-border text-left text-[10px] uppercase tracking-wider text-brand-muted">
                      <th scope="col" className="px-2 py-1.5">Nº</th>
                      <th scope="col" className="px-2 py-1.5">Campo</th>
                      {temGrupo && <th scope="col" className="px-2 py-1.5">Grupo</th>}
                      <th scope="col" className="px-2 py-1.5">O que é</th>
                      <th scope="col" className="px-2 py-1.5">Entrada</th>
                      <th scope="col" className="px-2 py-1.5">Saída</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-brand-border/70">
                    {registro.campos.map((c) => (
                      <tr
                        key={c.posicao}
                        id={`campo-${c.nome}`}
                        aria-current={campo === c.nome ? 'true' : undefined}
                        className={`align-top ${campo === c.nome ? 'bg-brand-primary/10 ring-2 ring-inset ring-brand-primary/40' : ''}`}
                      >
                        <td className="px-2 py-1.5 font-mono text-brand-muted">{c.posicao}</td>
                        <td className="px-2 py-1.5 font-mono font-semibold text-brand-secondary">
                          {c.nome}
                          {regrasPorCampo.has(c.nome) && (
                            <span className="ml-1 rounded bg-brand-primary/10 px-1 font-sans text-[10px] text-brand-primary">
                              {regrasPorCampo.get(c.nome)?.length} regra(s)
                            </span>
                          )}
                        </td>
                        {temGrupo && <td className="px-2 py-1.5 font-mono text-[11px] text-brand-muted">{c.grupo || '—'}</td>}
                        <td className="px-2 py-1.5 text-brand-text">{c.descricao}</td>
                        <td className="whitespace-nowrap px-2 py-1.5 text-brand-muted">{OBRIG[c.obrig_entrada ?? ''] ?? c.obrig_entrada ?? '—'}</td>
                        <td className="whitespace-nowrap px-2 py-1.5 text-brand-muted">{OBRIG[c.obrig_saida ?? ''] ?? c.obrig_saida ?? '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            <section aria-labelledby="regras-titulo">
              <h3 id="regras-titulo" className="mb-2 text-xs font-bold text-brand-secondary">
                Regras que o Fiscow confere neste registro ({registro.regras.length})
              </h3>
              {registro.regras.length === 0 ? (
                <p className="text-brand-muted">Nenhuma regra executável reconhecida para este registro.</p>
              ) : (
                <ul className="space-y-1.5">
                  {registro.regras.map((r) => (
                    <RuleRow key={r.id} rule={r} saving={saving} onChange={(id, e) => void handleRule(id, e)} />
                  ))}
                </ul>
              )}
            </section>
          </div>
        )}
      </article>
    </div>
  );
};
