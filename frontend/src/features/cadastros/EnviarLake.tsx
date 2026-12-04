/**
 * "Enviar para o Data Lake" (0.3.4, Spec 0021): publica a base de cadastros como tabelas Parquet
 * (com a rota de tratamento) e consultas SQL prontas, para cruzar no SQL do Data Lake e
 * compartilhar com a equipe. CPF sempre mascarado.
 */
import React, { useEffect, useRef, useState } from 'react';
import { CheckCircle2, Database, Loader2, Lock, X } from 'lucide-react';
import { fiscowApi } from '../../services/api';
import type { EnviarLakeResposta } from '../../types/fiscow';

export const TABELAS_LAKE: { nome: string; explica: string }[] = [
  { nome: 'cadastros_produtos', explica: 'Produtos na versão mais recente, com NCM, tipo do item, competências e mudanças' },
  { nome: 'cadastros_participantes', explica: 'Clientes e fornecedores na versão mais recente (CPF mascarado)' },
  { nome: 'cadastros_estabelecimentos', explica: 'Cada CNPJ da empresa' },
  { nome: 'cadastros_produtos_por_competencia', explica: 'Cada produto, mês a mês e por escrituração' },
  { nome: 'cadastros_participantes_por_competencia', explica: 'Cada participante, mês a mês' },
  { nome: 'cadastros_mudancas', explica: 'O que mudou entre competências e o que diverge entre as escriturações' },
  {
    nome: 'cadastros_registros_consolidados',
    explica: 'Os registros escolhidos (C170, C190, D190...) numa tabela única, pronta para o Power BI (só se houver consolidação)',
  },
];

interface Props {
  lakeDir: string;
  onFechar: () => void;
  onAbrirLake?: () => void;
}

export const EnviarLake: React.FC<Props> = ({ lakeDir, onFechar, onAbrirLake }) => {
  const [enviando, setEnviando] = useState(false);
  const [resultado, setResultado] = useState<EnviarLakeResposta | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const fechar = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    fechar.current?.focus();
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && onFechar();
    window.addEventListener('keydown', esc);
    return () => window.removeEventListener('keydown', esc);
  }, [onFechar]);

  const enviar = async () => {
    setEnviando(true);
    setErro(null);
    try {
      setResultado(await fiscowApi.enviarCadastrosParaLake(lakeDir || undefined));
    } catch (e) {
      setErro(e instanceof Error ? e.message : String(e));
    } finally {
      setEnviando(false);
    }
  };

  return (
    <div className="fixed inset-0 z-40 flex justify-end bg-black/20" onClick={onFechar}>
      <aside
        role="dialog"
        aria-modal="true"
        aria-label="Enviar para o Data Lake"
        onClick={(e) => e.stopPropagation()}
        className="flex h-full w-full max-w-2xl flex-col border-l border-brand-border bg-brand-surface text-xs shadow-card"
      >
        <header className="flex items-center justify-between border-b border-brand-border px-4 py-3">
          <span className="flex items-center gap-2 text-sm font-bold text-brand-secondary">
            <Database className="h-4 w-4 text-brand-primary" aria-hidden /> Enviar para o Data Lake
          </span>
          <button ref={fechar} type="button" onClick={onFechar} aria-label="Fechar" className="rounded p-1 text-brand-muted hover:text-brand-secondary">
            <X className="h-4 w-4" />
          </button>
        </header>
        <div className="min-h-0 flex-1 space-y-4 overflow-y-auto p-4">
          <p className="text-brand-text">
            A base vira tabelas do Data Lake (Parquet). Lá você consulta e cruza os cadastros com SQL, por exemplo com as
            tabelas tratadas das notas, e compartilha com a equipe se o Lake for uma pasta da rede. Cada tabela leva a{' '}
            <b>rota de tratamento</b>: os arquivos SPED de origem, com a impressão digital (SHA-256), e o que foi feito.
          </p>
          <p className="rounded-lg bg-brand-background px-3 py-2 text-brand-muted">
            Pasta do Data Lake: <span className="font-mono text-brand-text">{lakeDir || 'pasta padrão do Fiscow'}</span>
            <span className="block text-[11px]">Para usar outra pasta (por exemplo, a da equipe), troque em Menu → Data Lake.</span>
          </p>
          <section aria-label="Tabelas que serão gravadas">
            <h3 className="mb-1 font-bold text-brand-secondary">Tabelas</h3>
            <ul className="space-y-1">
              {TABELAS_LAKE.map((t) => {
                const gravada = resultado?.tabelas.find((g) => g.table_name === t.nome);
                return (
                  <li key={t.nome} className="flex items-start gap-2 rounded-lg border border-brand-border px-2.5 py-1.5">
                    {gravada ? (
                      <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-status-approved" aria-label="Gravada" />
                    ) : (
                      <Database className="mt-0.5 h-3.5 w-3.5 shrink-0 text-brand-muted" aria-hidden />
                    )}
                    <span className="min-w-0 flex-1">
                      <span className="font-mono font-semibold text-brand-secondary">{t.nome}</span>
                      <span className="block text-brand-muted">{t.explica}</span>
                    </span>
                    {gravada && <span className="whitespace-nowrap text-brand-muted">{gravada.row_count} linha(s)</span>}
                  </li>
                );
              })}
            </ul>
          </section>
          <p className="flex items-start gap-1.5 text-[11px] text-brand-muted">
            <Lock className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />
            O CPF de participantes sai sempre mascarado no Data Lake. Cada envio substitui as tabelas anteriores pela foto
            atual da base.
          </p>
          {resultado && (
            <section aria-label="Consultas prontas" className="space-y-1 rounded-xl border border-status-approved/40 bg-status-approved-bg px-3 py-2">
              <p className="font-semibold text-status-approved">
                {resultado.tabelas.length} tabela(s) gravada(s) em {resultado.lake_dir}. Consultas prontas no Data Lake:
              </p>
              <ul className="list-disc pl-5 text-brand-text">
                {resultado.consultas.map((q) => (
                  <li key={q.query_id}>
                    <b>{q.titulo}</b> — {q.descricao}
                  </li>
                ))}
              </ul>
            </section>
          )}
          {erro && <p role="alert" className="rounded-lg bg-status-excluded-bg p-2 text-status-excluded">{erro}</p>}
        </div>
        <footer className="flex items-center justify-end gap-2 border-t border-brand-border p-3">
          {resultado && onAbrirLake && (
            <button type="button" onClick={onAbrirLake} className="rounded-lg border border-brand-border px-3 py-1.5 font-semibold text-brand-secondary hover:border-brand-primary">
              Abrir o Data Lake
            </button>
          )}
          <button
            type="button"
            onClick={() => void enviar()}
            disabled={enviando}
            className="inline-flex items-center gap-1.5 rounded-lg bg-brand-primary px-3 py-1.5 font-semibold text-brand-on-primary hover:opacity-90 disabled:opacity-50"
          >
            {enviando ? <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden /> : <Database className="h-3.5 w-3.5" aria-hidden />}
            {resultado ? 'Enviar de novo' : 'Enviar para o Data Lake'}
          </button>
        </footer>
      </aside>
    </div>
  );
};
