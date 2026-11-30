/** Todas as regras de validação de um SPED, agrupadas por tipo e editáveis (Spec 0004, H2). */
import React, { useEffect, useMemo, useState } from 'react';
import { RotateCcw, Search } from 'lucide-react';
import { fiscowApi } from '../../services/api';
import type { GuiaRegra, RegraEdicao, SpedKind } from '../../types/fiscow';
import { RuleRow } from './RuleRow';

const TIPOS: Record<string, { nome: string; explica: string }> = {
  estrutura: { nome: 'Estrutura do arquivo', explica: 'Pais e filhos, contagens dos blocos e do arquivo, linhas fora do padrão.' },
  soma_filhos: { nome: 'Somas que precisam fechar', explica: 'O total do registro pai deve ser a soma dos filhos (ex.: ICMS do C100 = soma dos C190).' },
  referencia: { nome: 'Códigos que precisam estar cadastrados', explica: 'Participantes, produtos e unidades citados precisam existir no Bloco 0.' },
  valores_validos: { nome: 'Valores da tabela do Guia', explica: 'Campos com lista fechada de códigos (ex.: 0 = entrada, 1 = saída).' },
  maior_que_zero: { nome: 'Valores que não podem ser zero', explica: 'Números de documento e quantidades que precisam ser positivos.' },
  ate_fim_periodo: { nome: 'Datas dentro do período', explica: 'Datas não podem passar do fim do período do arquivo.' },
};

const groupOf = (r: GuiaRegra) =>
  ['pai_obrigatorio', 'contagem_9900', 'contagem_bloco', 'total_linhas', 'linha_malformada'].includes(r.tipo)
    ? 'estrutura'
    : r.tipo;

export const RegrasView: React.FC<{ sped: SpedKind; onChanged: () => void }> = ({ sped, onChanged }) => {
  const [regras, setRegras] = useState<GuiaRegra[]>([]);
  const [q, setQ] = useState('');
  const [grupo, setGrupo] = useState<string>('estrutura');
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  useEffect(() => {
    fiscowApi.getGuiaRegras(sped).then(setRegras).catch(() => setRegras([]));
  }, [sped]);

  const grupos = useMemo(() => {
    const map = new Map<string, GuiaRegra[]>();
    for (const r of regras) {
      const g = groupOf(r);
      map.set(g, [...(map.get(g) ?? []), r]);
    }
    return map;
  }, [regras]);

  const visiveis = useMemo(() => {
    const t = q.trim().toLowerCase();
    return (grupos.get(grupo) ?? []).filter(
      (r) => !t || r.id.toLowerCase().includes(t) || r.titulo.toLowerCase().includes(t),
    );
  }, [grupos, grupo, q]);

  const handle = async (id: string, edit: RegraEdicao) => {
    setSaving(true);
    setMsg(null);
    try {
      setRegras(await fiscowApi.saveGuiaRegras(sped, { [id]: edit }));
      setMsg('Salvo. Vale na próxima vez que um arquivo SPED for aberto ou o fluxo for executado.');
      onChanged();
    } catch (err) {
      setMsg(err instanceof Error ? err.message : 'Não foi possível salvar.');
    } finally {
      setSaving(false);
    }
  };

  const restore = async () => {
    setSaving(true);
    try {
      await fiscowApi.restoreGuiaRegras(sped);
      setRegras(await fiscowApi.getGuiaRegras(sped));
      setMsg('Regras restauradas para o padrão do Guia.');
      onChanged();
    } finally {
      setSaving(false);
    }
  };

  const editadas = regras.filter((r) => r.editada).length;

  return (
    <div className="mx-auto max-w-5xl space-y-4 p-6 text-xs">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-base font-extrabold text-brand-secondary">Regras de validação</h2>
          <p className="mt-1 max-w-2xl text-brand-muted">
            Extraídas automaticamente do Guia Prático oficial. Desligue, mude a severidade ou a tolerância:
            o Explorador SPED e a ferramenta "Trazer arquivo SPED" passam a usar a sua versão.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void restore()}
          disabled={saving || editadas === 0}
          className="inline-flex items-center gap-1 rounded-lg border border-brand-border bg-brand-surface px-2.5 py-1.5 font-semibold text-brand-secondary hover:border-brand-primary disabled:opacity-40"
        >
          <RotateCcw className="h-3.5 w-3.5" aria-hidden />
          Restaurar padrão do Guia{editadas ? ` (${editadas})` : ''}
        </button>
      </header>
      {msg && <p role="status" className="rounded-lg bg-brand-primary/10 p-2 text-brand-secondary">{msg}</p>}

      <div className="grid gap-2 sm:grid-cols-3">
        {Object.entries(TIPOS).map(([id, t]) => {
          const lista = grupos.get(id) ?? [];
          const ativas = lista.filter((r) => r.ativa).length;
          return (
            <button
              key={id}
              type="button"
              onClick={() => setGrupo(id)}
              aria-pressed={grupo === id}
              className={`rounded-xl border p-3 text-left transition ${
                grupo === id ? 'border-brand-primary bg-brand-primary/10' : 'border-brand-border bg-brand-surface hover:border-brand-primary/60'
              }`}
            >
              <div className="flex items-baseline justify-between gap-2">
                <span className="font-bold text-brand-secondary">{t.nome}</span>
                <span className="font-mono text-[11px] text-brand-muted">
                  {ativas}/{lista.length}
                </span>
              </div>
              <p className="mt-1 text-[11px] leading-snug text-brand-muted">{t.explica}</p>
            </button>
          );
        })}
      </div>

      <div className="relative">
        <Search className="pointer-events-none absolute left-2 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-brand-muted" aria-hidden />
        <input
          type="search"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Filtrar por registro ou campo (ex.: C170, CFOP)"
          aria-label="Filtrar regras"
          className="w-full rounded-md border border-brand-border bg-brand-surface py-1.5 pl-7 pr-2 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
        />
      </div>
      <ul className="space-y-1.5" aria-label={TIPOS[grupo]?.nome}>
        {visiveis.slice(0, 300).map((r) => (
          <RuleRow key={r.id} rule={r} saving={saving} onChange={(id, e) => void handle(id, e)} />
        ))}
      </ul>
      {visiveis.length > 300 && (
        <p className="text-brand-muted">Mostrando 300 de {visiveis.length}. Use o filtro para encontrar uma regra.</p>
      )}
    </div>
  );
};
