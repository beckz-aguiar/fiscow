/**
 * Aba "Cadastros SPED" (0.3.1, Spec 0018): junta os cadastros do bloco 0 de vários arquivos SPED
 * numa base só, para consultar estabelecimentos, participantes e produtos ao longo das
 * competências e ver o que mudou (ex.: NCM ou tipo do item) e o que diverge entre escriturações.
 *
 * Leiaute: entrada guiada (arrastar, escolher arquivos ou pasta, ou o exemplo) → painel com as
 * competências de cada estabelecimento (as que faltam ficam marcadas) → abas com busca e filtros →
 * histórico do cadastro por competência, com as mudanças destacadas.
 */
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  Building2,
  CheckCircle2,
  Database,
  Download,
  Eye,
  EyeOff,
  FileText,
  FolderOpen,
  GitCompare,
  History,
  Loader2,
  Package,
  Search,
  Sparkles,
  Table2,
  Trash2,
  Upload,
  Users,
  X,
} from 'lucide-react';
import { Term } from '../../components/Glossary/Term';
import { fiscowApi } from '../../services/api';
import { EnviarLake } from './EnviarLake';
import { RegistrosView } from './RegistrosConsolidados';
import type {
  AdicionarCadastrosResposta,
  CadastroHistorico,
  CadastroLinha,
  CadastroMudanca,
  CadastrosPagina,
  CadastrosResumo,
  EntidadeCadastro,
} from '../../types/fiscow';
import {
  cnpj,
  COLUNAS,
  ENTIDADES,
  intervaloCompetencias,
  mesAno,
  nomeCadastro,
  TIPO_SPED,
  TIPO_SPED_CURTO,
  valorCampo,
} from './format';

type Aba = EntidadeCadastro | 'mudancas' | 'registros';

const ICONE: Record<EntidadeCadastro, React.ReactNode> = {
  produtos: <Package className="h-3.5 w-3.5" aria-hidden />,
  participantes: <Users className="h-3.5 w-3.5" aria-hidden />,
  estabelecimentos: <Building2 className="h-3.5 w-3.5" aria-hidden />,
};

function mensagemResultado(r: AdicionarCadastrosResposta): string {
  const partes: string[] = [];
  if (r.adicionados.length) partes.push(`${r.adicionados.length} arquivo(s) juntado(s) à base`);
  if (r.atualizados?.length) partes.push(`${r.atualizados.length} já estava(m) na base e teve(tiveram) os registros lidos agora`);
  if (r.repetidos.length) partes.push(`${r.repetidos.length} já estava(m) na base`);
  if (r.erros.length) partes.push(`${r.erros.length} não pôde(puderam) ser lido(s)`);
  return partes.join(' · ') || 'Nenhum arquivo novo.';
}

/* ------------------------------------------------------------------------------------------ */
/* Entrada: como trazer os arquivos                                                            */
/* ------------------------------------------------------------------------------------------ */

const Entrada: React.FC<{
  compacta?: boolean;
  ocupado: boolean;
  onFontes: (fontes: string[]) => void;
  onPasta: (pasta: string) => void;
  onArquivos: (arquivos: File[]) => void;
  onExemplo?: () => void;
}> = ({ compacta, ocupado, onFontes, onPasta, onArquivos, onExemplo }) => {
  const [arrastando, setArrastando] = useState(false);
  const [pasta, setPasta] = useState('');
  const input = useRef<HTMLInputElement>(null);
  const desktop = window.pywebview?.api;

  const escolherArquivos = async () => {
    if (desktop?.select_sped_files) {
      const r = await desktop.select_sped_files();
      if (!r.cancelled && r.paths?.length) onFontes(r.paths);
    } else input.current?.click();
  };
  const escolherPasta = async () => {
    if (desktop?.select_sped_folder) {
      const r = await desktop.select_sped_folder();
      if (!r.cancelled && r.path) onPasta(r.path);
    }
  };

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setArrastando(true);
      }}
      onDragLeave={() => setArrastando(false)}
      onDrop={(e) => {
        e.preventDefault();
        setArrastando(false);
        const arquivos = Array.from(e.dataTransfer.files).filter((f) => f.name.toLowerCase().endsWith('.txt'));
        if (arquivos.length) onArquivos(arquivos);
      }}
      className={`rounded-2xl border-2 border-dashed p-5 text-center transition ${
        arrastando ? 'border-brand-primary bg-brand-primary/5' : 'border-brand-border bg-brand-surface'
      }`}
    >
      <input
        ref={input}
        type="file"
        accept=".txt"
        multiple
        className="hidden"
        aria-label="Arquivos SPED"
        onChange={(e) => {
          const arquivos = Array.from(e.target.files ?? []);
          if (arquivos.length) onArquivos(arquivos);
          e.target.value = '';
        }}
      />
      {ocupado ? (
        <p className="flex items-center justify-center gap-2 py-4 text-sm font-semibold text-brand-secondary">
          <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> Lendo os arquivos...
        </p>
      ) : (
        <>
          {!compacta && <Upload className="mx-auto mb-2 h-7 w-7 text-brand-primary" aria-hidden />}
          <p className="text-sm font-semibold text-brand-secondary">
            Arraste aqui os arquivos SPED ({TIPO_SPED.efd_icms_ipi} e {TIPO_SPED.efd_contribuicoes})
          </p>
          <p className="mt-0.5 text-[11px] text-brand-muted">
            De vários meses e estabelecimentos, de uma vez. O Fiscow lê os cadastros e os registros de cada arquivo e nunca altera os
            arquivos. Depois, você escolhe quais registros juntar numa tabela única.
          </p>
          <div className="mt-3 flex flex-wrap items-center justify-center gap-2">
            <button type="button" onClick={() => void escolherArquivos()} className="inline-flex items-center gap-1.5 rounded-lg bg-brand-primary px-3 py-1.5 text-xs font-semibold text-brand-on-primary hover:opacity-90">
              <FileText className="h-3.5 w-3.5" aria-hidden /> Escolher arquivos
            </button>
            {desktop?.select_sped_folder ? (
              <button type="button" onClick={() => void escolherPasta()} className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border px-3 py-1.5 text-xs font-semibold text-brand-secondary hover:border-brand-primary">
                <FolderOpen className="h-3.5 w-3.5" aria-hidden /> Escolher uma pasta
              </button>
            ) : (
              <form
                className="flex items-center gap-1"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (pasta.trim()) onPasta(pasta.trim());
                }}
              >
                <input
                  value={pasta}
                  onChange={(e) => setPasta(e.target.value)}
                  placeholder="ou o caminho de uma pasta"
                  aria-label="Caminho de uma pasta com arquivos SPED"
                  className="w-56 rounded-lg border border-brand-border bg-brand-background px-2 py-1.5 text-xs"
                />
                <button type="submit" className="rounded-lg border border-brand-border px-2.5 py-1.5 text-xs font-semibold text-brand-secondary hover:border-brand-primary">
                  Ler pasta
                </button>
              </form>
            )}
            {onExemplo && (
              <button type="button" onClick={onExemplo} className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold text-brand-primary hover:bg-brand-primary/10">
                <Sparkles className="h-3.5 w-3.5" aria-hidden /> Experimentar com o exemplo
              </button>
            )}
          </div>
        </>
      )}
    </div>
  );
};

const Apresentacao: React.FC<{ entrada: React.ReactNode }> = ({ entrada }) => (
  <div className="mx-auto max-w-4xl space-y-5 p-6 text-xs">
    <header className="space-y-1.5">
      <h2 className="text-lg font-bold text-brand-secondary">Cadastros SPED</h2>
      <p className="max-w-2xl text-sm text-brand-text">
        Junte os cadastros de vários arquivos SPED numa base só e veja, mês a mês, os estabelecimentos, os
        participantes e os produtos com a classificação fiscal, além do que mudou de uma{' '}
        <Term id="competencia">competência</Term> para outra.
      </p>
    </header>
    {entrada}
    <ol className="grid gap-3 sm:grid-cols-3" aria-label="Como funciona">
      {[
        {
          t: '1. Junte',
          d: 'Cada arquivo entra uma vez. Se chegar uma retificadora, ela vale no lugar da original.',
          i: <Upload className="h-4 w-4" aria-hidden />,
        },
        {
          t: '2. Consulte',
          d: 'A versão mais recente de cada cadastro, com a primeira e a última competência em que aparece.',
          i: <Search className="h-4 w-4" aria-hidden />,
        },
        {
          t: '3. Veja o que mudou',
          d: 'NCM, tipo do item, nome, IE... e o que está diferente entre a EFD ICMS/IPI e a EFD-Contribuições.',
          i: <GitCompare className="h-4 w-4" aria-hidden />,
        },
      ].map((p) => (
        <li key={p.t} className="rounded-xl border border-brand-border bg-brand-surface p-3">
          <span className="flex items-center gap-1.5 font-bold text-brand-secondary">
            <span className="text-brand-primary">{p.i}</span> {p.t}
          </span>
          <p className="mt-1 text-brand-muted">{p.d}</p>
        </li>
      ))}
    </ol>
    <p className="text-[11px] text-brand-muted">
      Registros lidos: 0000 e 0140 (estabelecimentos), 0150 (participantes), 0190 (unidades), 0200 e 0205
      (produtos e alterações). A leitura para no fim do bloco 0, então até arquivos grandes entram em segundos.
    </p>
  </div>
);

/* ------------------------------------------------------------------------------------------ */
/* Competências por estabelecimento                                                           */
/* ------------------------------------------------------------------------------------------ */

const MatrizCompetencias: React.FC<{ resumo: CadastrosResumo }> = ({ resumo }) => {
  const meses = intervaloCompetencias(resumo.competencias);
  const estabs = useMemo(() => {
    const mapa = new Map<string, { nome: string; meses: Map<string, string[]> }>();
    for (const c of resumo.cobertura) {
      const e = mapa.get(c.cnpj) ?? { nome: c.nome, meses: new Map() };
      e.meses.set(c.competencia, c.tipos);
      mapa.set(c.cnpj, e);
    }
    return [...mapa.entries()];
  }, [resumo.cobertura]);
  const faltas = estabs.reduce((n, [, e]) => n + meses.filter((m) => !e.meses.has(m)).length, 0);

  return (
    <section aria-label="Competências por estabelecimento" className="rounded-xl border border-brand-border bg-brand-surface p-3">
      <header className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-xs font-bold text-brand-secondary">
          <Term id="competencia">Competências</Term> por <Term id="estabelecimento">estabelecimento</Term>
        </h3>
        <span className={`text-[11px] font-semibold ${faltas ? 'text-status-warning' : 'text-status-approved'}`}>
          {faltas ? (
            <span className="inline-flex items-center gap-1">
              <AlertTriangle className="h-3.5 w-3.5" aria-hidden /> {faltas} competência(s) faltando no período
            </span>
          ) : (
            <span className="inline-flex items-center gap-1">
              <CheckCircle2 className="h-3.5 w-3.5" aria-hidden /> Nenhum mês faltando no período
            </span>
          )}
        </span>
      </header>
      <div className="overflow-x-auto">
        <table className="w-full border-separate border-spacing-1 text-[11px]">
          <thead>
            <tr>
              <th scope="col" className="min-w-52 text-left font-semibold text-brand-muted">Estabelecimento</th>
              {meses.map((m) => (
                <th key={m} scope="col" className="min-w-20 font-semibold text-brand-muted">
                  {mesAno(m)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {estabs.map(([doc, e]) => (
              <tr key={doc}>
                <th scope="row" className="text-left font-normal">
                  <span className="block max-w-72 truncate font-semibold text-brand-secondary" title={e.nome}>
                    {e.nome}
                  </span>
                  <span className="font-mono text-[10px] text-brand-muted">{cnpj(doc)}</span>
                </th>
                {meses.map((m) => {
                  const tipos = e.meses.get(m);
                  return tipos ? (
                    <td key={m} className="rounded-md bg-status-approved-bg px-1.5 py-1 text-center text-status-approved" title={tipos.map((t) => TIPO_SPED[t] ?? t).join(' e ')}>
                      <CheckCircle2 className="mx-auto h-3.5 w-3.5" aria-hidden />
                      <span className="block text-[9.5px] leading-tight">{tipos.map((t) => TIPO_SPED_CURTO[t] ?? t).join(' + ')}</span>
                    </td>
                  ) : (
                    <td key={m} className="rounded-md border border-dashed border-status-warning/60 px-1.5 py-1 text-center text-status-warning">
                      <AlertTriangle className="mx-auto h-3.5 w-3.5" aria-hidden />
                      <span className="block text-[9.5px] leading-tight">falta</span>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
};

/* ------------------------------------------------------------------------------------------ */
/* Histórico de um cadastro                                                                   */
/* ------------------------------------------------------------------------------------------ */

const Historico: React.FC<{
  entidade: EntidadeCadastro;
  linha: Pick<CadastroLinha, '_chave'> & Partial<CadastroLinha>;
  resumo: CadastrosResumo;
  revelar: boolean;
  onFechar: () => void;
}> = ({ entidade, linha, resumo, revelar, onFechar }) => {
  const [dados, setDados] = useState<CadastroHistorico | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const fechar = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    let cancelado = false;
    fiscowApi
      .historicoCadastro(entidade, linha._chave, revelar)
      .then((h) => !cancelado && setDados(h))
      .catch((e: unknown) => !cancelado && setErro(e instanceof Error ? e.message : String(e)));
    return () => {
      cancelado = true;
    };
  }, [entidade, linha._chave, revelar]);

  useEffect(() => {
    fechar.current?.focus();
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && onFechar();
    window.addEventListener('keydown', esc);
    return () => window.removeEventListener('keydown', esc);
  }, [onFechar]);

  const colunas = COLUNAS[entidade].filter((c) => !(entidade !== 'estabelecimentos' && c.campo === 'cod_item') && c.campo !== 'cod_part');
  // Célula que mudou em relação à competência anterior (mesma escrituração)
  const mudou = (v: Record<string, unknown>, campo: string) =>
    dados?.mudancas.some(
      (m) => m.natureza === 'mudanca' && m.campo === campo && m.competencia === v.competencia && m.tipo === v.tipo,
    );
  const ultima = dados?.versoes[dados.versoes.length - 1] as Partial<CadastroLinha> | undefined;
  const titulo = linha.descr_item || linha.nome ? nomeCadastro(entidade, linha) : ultima ? nomeCadastro(entidade, ultima) : linha._chave;

  return (
    <div className="fixed inset-0 z-40 flex justify-end bg-black/20" onClick={onFechar}>
      <aside
        role="dialog"
        aria-modal="true"
        aria-label={`Histórico de ${titulo}`}
        onClick={(e) => e.stopPropagation()}
        className="flex h-full w-full max-w-4xl flex-col border-l border-brand-border bg-brand-surface text-xs shadow-card"
      >
        <header className="flex items-start justify-between gap-2 border-b border-brand-border px-4 py-3">
          <span>
            <span className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-brand-muted">
              <History className="h-3.5 w-3.5" aria-hidden /> Histórico por competência
            </span>
            <span className="block text-sm font-bold text-brand-secondary">{titulo}</span>
          </span>
          <button ref={fechar} type="button" onClick={onFechar} aria-label="Fechar" className="rounded p-1 text-brand-muted hover:text-brand-secondary">
            <X className="h-4 w-4" />
          </button>
        </header>
        <div className="min-h-0 flex-1 space-y-4 overflow-y-auto p-4">
          {erro && <p role="alert" className="rounded-lg bg-status-excluded-bg p-2 text-status-excluded">{erro}</p>}
          {!dados && !erro && <p className="text-brand-muted">Carregando o histórico...</p>}
          {dados && (
            <>
              {dados.mudancas.length > 0 ? (
                <ul aria-label="O que mudou" className="space-y-1.5">
                  {dados.mudancas.map((m, i) => (
                    <LinhaMudanca key={i} m={m} resumo={resumo} semNome />
                  ))}
                </ul>
              ) : (
                <p className="flex items-center gap-1.5 text-status-approved">
                  <CheckCircle2 className="h-3.5 w-3.5" aria-hidden /> Nenhuma mudança entre as competências da base.
                </p>
              )}
              <div className="overflow-x-auto rounded-xl border border-brand-border">
                <table className="w-full border-collapse text-left">
                  <caption className="sr-only">Valores do cadastro em cada competência e escrituração</caption>
                  <thead>
                    <tr className="text-[10.5px] uppercase tracking-wide text-brand-muted">
                      <th scope="col" className="border-b border-brand-border px-2 py-1.5">Competência</th>
                      <th scope="col" className="border-b border-brand-border px-2 py-1.5">Escrituração</th>
                      {colunas.map((c) => (
                        <th key={c.campo} scope="col" className="border-b border-brand-border px-2 py-1.5">{c.titulo}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {dados.versoes.map((v, i) => (
                      <tr key={i} className={v.vigente ? '' : 'opacity-50'}>
                        <td className="border-b border-brand-border px-2 py-1.5 font-semibold">{mesAno(String(v.competencia))}</td>
                        <td className="border-b border-brand-border px-2 py-1.5 text-brand-muted">
                          {TIPO_SPED[String(v.tipo)] ?? String(v.tipo)}
                          {!v.vigente && <span className="block text-[10px]">substituído por retificadora</span>}
                        </td>
                        {colunas.map((c) => {
                          const destaque = mudou(v, c.campo);
                          return (
                            <td key={c.campo} className={`border-b border-brand-border px-2 py-1.5 ${destaque ? 'bg-status-warning-bg font-bold text-status-warning' : ''}`}>
                              {destaque && <span className="sr-only">Mudou: </span>}
                              {valorCampo(c.campo, v[c.campo], resumo.tipos_item)}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {dados.alteracoes_0205.length > 0 && (
                <section aria-label="Alterações informadas no registro 0205">
                  <h4 className="mb-1 font-bold text-brand-secondary">Alterações informadas pela própria empresa (registro 0205)</h4>
                  <ul className="space-y-1">
                    {dados.alteracoes_0205.map((a, i) => (
                      <li key={i} className="rounded-lg border border-brand-border px-2 py-1.5">
                        Até {a.dt_fim ? `${a.dt_fim.slice(0, 2)}/${a.dt_fim.slice(2, 4)}/${a.dt_fim.slice(4)}` : '—'} a
                        descrição era <b>{a.descr_ant_item || '—'}</b>
                        {a.cod_ant_item ? <> e o código era <b>{a.cod_ant_item}</b></> : null} (informado na competência{' '}
                        {mesAno(a.competencia)}).
                      </li>
                    ))}
                  </ul>
                </section>
              )}
            </>
          )}
        </div>
      </aside>
    </div>
  );
};

/* ------------------------------------------------------------------------------------------ */
/* Mudanças                                                                                    */
/* ------------------------------------------------------------------------------------------ */

const LinhaMudanca: React.FC<{
  m: CadastroMudanca;
  resumo: CadastrosResumo;
  semNome?: boolean;
  onAbrir?: () => void;
}> = ({ m, resumo, semNome, onAbrir }) => {
  const campo = resumo.rotulos[m.campo] ?? m.campo;
  const divergencia = m.natureza === 'divergencia';
  const codigo = m.chave.split('|').pop();
  const conteudo = (
    <>
      <span className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2 py-0.5 text-[10.5px] font-semibold ${
        divergencia ? 'bg-status-excluded-bg text-status-excluded' : m.fiscal ? 'bg-status-warning-bg text-status-warning' : 'bg-brand-background text-brand-muted'
      }`}>
        {divergencia ? <GitCompare className="h-3 w-3" aria-hidden /> : <AlertTriangle className="h-3 w-3" aria-hidden />}
        {divergencia ? 'Diverge' : m.fiscal ? 'Mudança fiscal' : 'Mudança'}
      </span>
      <span className="min-w-0 flex-1">
        {!semNome && (
          <span className="font-semibold text-brand-secondary">
            {m.rotulo || codigo} <span className="font-normal text-brand-muted">({codigo}) · </span>
          </span>
        )}
        <b>{campo}</b>{' '}
        {divergencia ? (
          <>
            em {mesAno(m.competencia)}: <b>{valorCampo(m.campo, m.valor_anterior, resumo.tipos_item)}</b> na EFD ICMS/IPI e{' '}
            <b>{valorCampo(m.campo, m.valor_novo, resumo.tipos_item)}</b> na EFD-Contribuições
          </>
        ) : (
          <>
            de <b>{valorCampo(m.campo, m.valor_anterior, resumo.tipos_item)}</b> ({mesAno(m.competencia_anterior)}) para{' '}
            <b>{valorCampo(m.campo, m.valor_novo, resumo.tipos_item)}</b> ({mesAno(m.competencia)})
          </>
        )}
        {!semNome && m.cnpj_estab && <span className="text-brand-muted"> · estabelecimento {cnpj(m.cnpj_estab)}</span>}
      </span>
      {onAbrir && <ArrowRight className="h-3.5 w-3.5 shrink-0 text-brand-muted" aria-hidden />}
    </>
  );
  return (
    <li>
      {onAbrir ? (
        <button type="button" onClick={onAbrir} className="flex w-full items-start gap-2 rounded-lg border border-brand-border bg-brand-surface px-2.5 py-2 text-left hover:border-brand-primary">
          {conteudo}
        </button>
      ) : (
        <div className="flex items-start gap-2 rounded-lg border border-brand-border px-2.5 py-2">{conteudo}</div>
      )}
    </li>
  );
};

const Mudancas: React.FC<{
  resumo: CadastrosResumo;
  estab: string;
  revelar: boolean;
  onAbrir: (entidade: EntidadeCadastro, chave: string) => void;
}> = ({ resumo, estab, revelar, onAbrir }) => {
  const [natureza, setNatureza] = useState<'' | 'mudanca' | 'divergencia'>('');
  const [soFiscais, setSoFiscais] = useState(false);
  const [itens, setItens] = useState<CadastroMudanca[] | null>(null);
  const [total, setTotal] = useState(0);

  useEffect(() => {
    let cancelado = false;
    fiscowApi
      .mudancasCadastros({ cnpj_estab: estab, natureza, so_fiscais: soFiscais, revelar })
      .then((p) => {
        if (cancelado) return;
        setItens(p.itens);
        setTotal(p.total);
      })
      .catch(() => !cancelado && setItens([]));
    return () => {
      cancelado = true;
    };
  }, [estab, natureza, soFiscais, revelar, resumo]);

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        {(
          [
            ['', 'Tudo'],
            ['mudanca', 'Mudanças entre competências'],
            ['divergencia', 'Divergências entre escriturações'],
          ] as const
        ).map(([id, rotulo]) => (
          <button
            key={id || 'tudo'}
            type="button"
            aria-pressed={natureza === id}
            onClick={() => setNatureza(id)}
            className={`rounded-lg px-2.5 py-1 text-xs font-semibold ${natureza === id ? 'bg-brand-primary text-brand-on-primary' : 'border border-brand-border text-brand-secondary hover:border-brand-primary'}`}
          >
            {rotulo}
          </button>
        ))}
        <label className="ml-2 inline-flex items-center gap-1.5 text-brand-text">
          <input type="checkbox" checked={soFiscais} onChange={(e) => setSoFiscais(e.target.checked)} /> Só o que pesa no imposto
        </label>
        <span className="ml-auto text-brand-muted">{total} encontrada(s)</span>
      </div>
      <p className="text-[11px] text-brand-muted">
        <b>Mudança fiscal</b>: campo que muda o imposto (NCM, tipo do item, CEST, alíquota, documento, IE...).{' '}
        <Term id="divergencia_escrituracoes">Divergência</Term>: o mesmo cadastro diferente na EFD ICMS/IPI e na
        EFD-Contribuições do mesmo mês.
      </p>
      {itens === null ? (
        <p className="text-brand-muted">Carregando...</p>
      ) : itens.length === 0 ? (
        <p className="flex items-center gap-1.5 text-status-approved">
          <CheckCircle2 className="h-3.5 w-3.5" aria-hidden /> Nada encontrado com esses filtros.
        </p>
      ) : (
        <ul className="space-y-1.5">
          {itens.map((m, i) => (
            <LinhaMudanca key={`${m.chave}-${m.campo}-${m.competencia}-${i}`} m={m} resumo={resumo} onAbrir={() => onAbrir(m.entidade, m.chave)} />
          ))}
        </ul>
      )}
    </div>
  );
};

/* ------------------------------------------------------------------------------------------ */
/* Lista de cadastros                                                                          */
/* ------------------------------------------------------------------------------------------ */

const POR_PAGINA = 100;

/** "12345678000195" → "/0001-95": o pedaço do CNPJ que diz qual é a matriz ou a filial. */
function sufixoFilial(doc: string): string {
  const d = doc.replace(/\D/g, '');
  return d.length === 14 ? `/${d.slice(8, 12)}-${d.slice(12)}` : doc;
}

const Lista: React.FC<{
  entidade: EntidadeCadastro;
  resumo: CadastrosResumo;
  estab: string;
  revelar: boolean;
  onAbrir: (linha: CadastroLinha) => void;
}> = ({ entidade, resumo, estab, revelar, onAbrir }) => {
  const [busca, setBusca] = useState('');
  const [buscaAplicada, setBuscaAplicada] = useState('');
  const [tipoItem, setTipoItem] = useState('');
  const [soMudancas, setSoMudancas] = useState(false);
  const [pagina, setPagina] = useState(0);
  const [dados, setDados] = useState<CadastrosPagina | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);

  // Busca com pequena espera para não consultar a cada tecla
  useEffect(() => {
    const t = setTimeout(() => setBuscaAplicada(busca), 250);
    return () => clearTimeout(t);
  }, [busca]);
  useEffect(() => setPagina(0), [entidade, buscaAplicada, tipoItem, soMudancas, estab]);

  const filtros = useMemo(
    () => ({ busca: buscaAplicada, cnpj_estab: estab, tipo_item: tipoItem, so_mudancas: soMudancas, revelar }),
    [buscaAplicada, estab, tipoItem, soMudancas, revelar],
  );

  useEffect(() => {
    let cancelado = false;
    fiscowApi
      .listarCadastros(entidade, filtros, pagina * POR_PAGINA, POR_PAGINA)
      .then((p) => !cancelado && setDados(p))
      .catch(() => !cancelado && setDados({ total: 0, itens: [] }));
    return () => {
      cancelado = true;
    };
  }, [entidade, filtros, pagina, resumo]);

  const exportar = async () => {
    try {
      const csv = await fiscowApi.exportarCadastrosCsv(entidade, filtros);
      const nome = `cadastros_${entidade}.csv`;
      const desktop = window.pywebview?.api;
      if (desktop) {
        const r = await desktop.save_text_file(nome, csv, 'csv');
        if (r.saved) setAviso(`Planilha salva em ${r.path}.`);
        return;
      }
      const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
      const a = document.createElement('a');
      a.href = url;
      a.download = nome;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setAviso(e instanceof Error ? e.message : String(e));
    }
  };

  const colunas = COLUNAS[entidade];
  const total = dados?.total ?? 0;
  const singular = ENTIDADES.find((e) => e.id === entidade)?.singular ?? 'cadastro';

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        <label className="relative">
          <span className="sr-only">Buscar {entidade}</span>
          <Search className="pointer-events-none absolute left-2 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-brand-muted" aria-hidden />
          <input
            value={busca}
            onChange={(e) => setBusca(e.target.value)}
            placeholder={entidade === 'produtos' ? 'Código, descrição, NCM, CEST...' : 'Código, nome, CNPJ, IE...'}
            className="w-72 rounded-lg border border-brand-border bg-brand-background py-1.5 pl-7 pr-2 text-xs"
          />
        </label>
        {entidade === 'produtos' && (
          <label className="inline-flex items-center gap-1 text-brand-text">
            <Term id="tipo_item">Tipo</Term>
            <select value={tipoItem} onChange={(e) => setTipoItem(e.target.value)} className="rounded-lg border border-brand-border bg-brand-background px-2 py-1.5 text-xs">
              <option value="">Todos</option>
              {Object.entries(resumo.tipos_item).map(([cod, nome]) => (
                <option key={cod} value={cod}>
                  {cod} · {nome}
                </option>
              ))}
            </select>
          </label>
        )}
        <label className="inline-flex items-center gap-1.5 text-brand-text">
          <input type="checkbox" checked={soMudancas} onChange={(e) => setSoMudancas(e.target.checked)} /> Só os que mudaram
        </label>
        <span className="ml-auto text-brand-muted">
          {total} {total === 1 ? singular : `${singular}s`}
        </span>
        <button type="button" onClick={() => void exportar()} className="inline-flex items-center gap-1 rounded-lg border border-brand-border px-2.5 py-1.5 text-xs font-semibold text-brand-secondary hover:border-brand-primary">
          <Download className="h-3.5 w-3.5" aria-hidden /> Exportar CSV
        </button>
      </div>
      {aviso && <p role="status" className="text-[11px] text-brand-muted">{aviso}</p>}
      <div className="overflow-x-auto rounded-xl border border-brand-border bg-brand-surface">
        <table className="w-full border-collapse text-left">
          <caption className="sr-only">
            {entidade}: versão mais recente de cada cadastro, com as competências em que aparece e as mudanças
          </caption>
          <thead>
            <tr className="text-[10.5px] uppercase tracking-wide text-brand-muted">
              {entidade !== 'estabelecimentos' && <th scope="col" className="border-b border-brand-border px-2.5 py-2">Estab.</th>}
              {colunas.map((c) => (
                <th key={c.campo} scope="col" className={`border-b border-brand-border px-2.5 py-2 ${c.largura ?? ''}`}>
                  {c.termo ? <Term id={c.termo}>{c.titulo}</Term> : c.titulo}
                </th>
              ))}
              <th scope="col" className="border-b border-brand-border px-2.5 py-2">
                <Term id="competencia">Competências</Term>
              </th>
              <th scope="col" className="border-b border-brand-border px-2.5 py-2">Mudanças</th>
            </tr>
          </thead>
          <tbody>
            {dados?.itens.map((l) => (
              <tr
                key={l._chave}
                tabIndex={0}
                onClick={() => onAbrir(l)}
                onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && (e.preventDefault(), onAbrir(l))}
                aria-label={`Abrir o histórico de ${nomeCadastro(entidade, l)}`}
                className="cursor-pointer hover:bg-brand-background focus:bg-brand-background focus:outline-none"
              >
                {entidade !== 'estabelecimentos' && (
                  <td className="border-b border-brand-border px-2.5 py-1.5 font-mono text-[10.5px] text-brand-muted" title={cnpj(String(l.cnpj_estab))}>
                    {sufixoFilial(String(l.cnpj_estab ?? ''))}
                  </td>
                )}
                {colunas.map((c) => (
                  <td key={c.campo} className={`border-b border-brand-border px-2.5 py-1.5 ${c.campo.startsWith('cod_') && c.campo !== 'cod_ncm' ? 'font-mono' : ''}`}>
                    {valorCampo(c.campo, l[c.campo], resumo.tipos_item)}
                  </td>
                ))}
                <td className="whitespace-nowrap border-b border-brand-border px-2.5 py-1.5 text-brand-muted">
                  {l.primeira === l.ultima ? mesAno(l.primeira) : `${mesAno(l.primeira)} → ${mesAno(l.ultima)}`}{' '}
                  <span className="text-[10px]">({l.n_competencias})</span>
                </td>
                <td className="whitespace-nowrap border-b border-brand-border px-2.5 py-1.5">
                  {l.n_mudancas > 0 ? (
                    <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10.5px] font-semibold ${l.mudanca_fiscal ? 'bg-status-warning-bg text-status-warning' : 'bg-brand-background text-brand-muted'}`}>
                      <AlertTriangle className="h-3 w-3" aria-hidden /> {l.n_mudancas} {l.mudanca_fiscal ? 'fiscal' : ''}
                    </span>
                  ) : (
                    <span className="text-brand-muted">—</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {dados && dados.itens.length === 0 && <p className="p-4 text-center text-brand-muted">Nenhum cadastro com esses filtros.</p>}
        {!dados && <p className="p-4 text-center text-brand-muted">Carregando...</p>}
      </div>
      {total > POR_PAGINA && (
        <div className="flex items-center justify-end gap-2 text-brand-muted">
          <button type="button" disabled={pagina === 0} onClick={() => setPagina((p) => p - 1)} className="rounded border border-brand-border px-2 py-1 disabled:opacity-40">
            Anterior
          </button>
          Página {pagina + 1} de {Math.ceil(total / POR_PAGINA)}
          <button type="button" disabled={(pagina + 1) * POR_PAGINA >= total} onClick={() => setPagina((p) => p + 1)} className="rounded border border-brand-border px-2 py-1 disabled:opacity-40">
            Próxima
          </button>
        </div>
      )}
    </div>
  );
};

/* ------------------------------------------------------------------------------------------ */
/* Página                                                                                      */
/* ------------------------------------------------------------------------------------------ */

const ArquivosPainel: React.FC<{
  resumo: CadastrosResumo;
  onRemover: (sha: string) => void;
  onLimpar: () => void;
  onFechar: () => void;
}> = ({ resumo, onRemover, onLimpar, onFechar }) => (
  <div className="fixed inset-0 z-40 flex justify-end bg-black/20" onClick={onFechar}>
    <aside role="dialog" aria-modal="true" aria-label="Arquivos na base" onClick={(e) => e.stopPropagation()} className="flex h-full w-full max-w-2xl flex-col border-l border-brand-border bg-brand-surface text-xs shadow-card">
      <header className="flex items-center justify-between border-b border-brand-border px-4 py-3">
        <span className="text-sm font-bold text-brand-secondary">Arquivos na base ({resumo.arquivos.length})</span>
        <button type="button" onClick={onFechar} aria-label="Fechar" className="rounded p-1 text-brand-muted hover:text-brand-secondary">
          <X className="h-4 w-4" />
        </button>
      </header>
      <ul className="min-h-0 flex-1 space-y-1 overflow-y-auto p-3">
        {resumo.arquivos.map((a) => (
          <li key={a.sha} className={`flex items-center gap-2 rounded-lg border border-brand-border px-2.5 py-1.5 ${a.vigente ? '' : 'opacity-60'}`}>
            <FileText className="h-3.5 w-3.5 shrink-0 text-brand-muted" aria-hidden />
            <span className="min-w-0 flex-1">
              <span className="block truncate font-semibold text-brand-secondary" title={a.nome}>{a.nome}</span>
              <span className="text-brand-muted">
                {TIPO_SPED[a.tipo] ?? a.tipo} · {mesAno(a.competencia)} · {cnpj(a.cnpj)}
                {a.retificadora && ' · retificadora'}
                {!a.vigente && ' · substituído por retificadora'}
              </span>
            </span>
            <button type="button" onClick={() => onRemover(a.sha)} aria-label={`Tirar ${a.nome} da base`} title="Tirar da base (o arquivo original não é apagado)" className="rounded p-1 text-brand-muted hover:text-status-excluded">
              <Trash2 className="h-3.5 w-3.5" />
            </button>
          </li>
        ))}
      </ul>
      <footer className="border-t border-brand-border p-3">
        <button type="button" onClick={onLimpar} className="inline-flex items-center gap-1.5 rounded-lg border border-status-excluded/40 px-3 py-1.5 font-semibold text-status-excluded hover:bg-status-excluded-bg">
          <Trash2 className="h-3.5 w-3.5" aria-hidden /> Esvaziar a base
        </button>
        <span className="ml-2 text-brand-muted">Os arquivos originais nunca são apagados.</span>
      </footer>
    </aside>
  </div>
);

export const CadastrosPage: React.FC<{ lakeDir?: string; onAbrirLake?: () => void }> = ({ lakeDir = '', onAbrirLake }) => {
  const [enviarLake, setEnviarLake] = useState(false);
  const [resumo, setResumo] = useState<CadastrosResumo | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [aviso, setAviso] = useState<AdicionarCadastrosResposta | null>(null);
  const [ocupado, setOcupado] = useState(false);
  const [aba, setAba] = useState<Aba>('produtos');
  const [estab, setEstab] = useState('');
  const [revelar, setRevelar] = useState(false);
  const [aberto, setAberto] = useState<{ entidade: EntidadeCadastro; linha: Pick<CadastroLinha, '_chave'> & Partial<CadastroLinha> } | null>(null);
  const [mostrarArquivos, setMostrarArquivos] = useState(false);
  const [adicionando, setAdicionando] = useState(false);

  useEffect(() => {
    fiscowApi
      .getCadastros()
      .then(setResumo)
      .catch((e: unknown) => setErro(e instanceof Error ? e.message : String(e)));
  }, []);

  const adicionar = useCallback(async (corpo: { fontes?: string[]; pasta?: string; exemplo?: boolean }) => {
    setOcupado(true);
    setErro(null);
    try {
      const r = await fiscowApi.adicionarCadastros(corpo);
      // Arquivos novos: abre a escolha dos registros encontrados neles (0.3.8)
      if ((r.adicionados.length || r.atualizados?.length) && r.resumo.registros_disponiveis?.length) setAba('registros');
      setResumo(r.resumo);
      setAviso(r);
      setAdicionando(false);
    } catch (e) {
      setErro(e instanceof Error ? e.message : String(e));
    } finally {
      setOcupado(false);
    }
  }, []);

  const enviar = useCallback(
    async (arquivos: File[]) => {
      setOcupado(true);
      setErro(null);
      try {
        const fontes: string[] = [];
        for (const f of arquivos) fontes.push((await fiscowApi.uploadSped(f)).source_path);
        await adicionar({ fontes });
      } catch (e) {
        setErro(e instanceof Error ? e.message : String(e));
        setOcupado(false);
      }
    },
    [adicionar],
  );

  const entrada = (compacta: boolean) => (
    <Entrada
      compacta={compacta}
      ocupado={ocupado}
      onFontes={(fontes) => void adicionar({ fontes })}
      onPasta={(pasta) => void adicionar({ pasta })}
      onArquivos={(a) => void enviar(a)}
      onExemplo={compacta ? undefined : () => void adicionar({ exemplo: true })}
    />
  );

  const avisoView = aviso && (
    <div role="status" className="flex items-start gap-2 rounded-xl border border-brand-border bg-brand-surface px-3 py-2">
      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-status-approved" aria-hidden />
      <div className="min-w-0 flex-1">
        <p className="font-semibold text-brand-secondary">{mensagemResultado(aviso)}</p>
        {aviso.erros.length > 0 && (
          <ul className="mt-1 space-y-0.5 text-status-excluded">
            {aviso.erros.map((e) => (
              <li key={e.arquivo}>
                <b>{e.arquivo}</b>: {e.motivo}
              </li>
            ))}
          </ul>
        )}
      </div>
      <button type="button" onClick={() => setAviso(null)} aria-label="Fechar aviso" className="text-brand-muted hover:text-brand-secondary">
        <X className="h-3.5 w-3.5" />
      </button>
    </div>
  );

  if (!resumo) {
    return (
      <div className="p-6 text-xs text-brand-muted">
        {erro ? <p role="alert" className="text-status-excluded">{erro}</p> : 'Abrindo a base de cadastros...'}
      </div>
    );
  }

  if (resumo.arquivos.length === 0) {
    return (
      <div className="h-full overflow-y-auto bg-brand-background">
        <Apresentacao
          entrada={
            <div className="space-y-2">
              {entrada(false)}
              {avisoView}
              {erro && <p role="alert" className="rounded-lg bg-status-excluded-bg p-2 text-status-excluded">{erro}</p>}
            </div>
          }
        />
      </div>
    );
  }

  const estabelecimentos = [...new Map(resumo.cobertura.map((c) => [c.cnpj, c.nome])).entries()];
  const abas: { id: Aba; rotulo: string; qtd: number; icone: React.ReactNode }[] = [
    ...ENTIDADES.map((e) => ({ id: e.id as Aba, rotulo: e.rotulo, qtd: resumo.contagens[e.id] ?? 0, icone: ICONE[e.id] })),
    { id: 'mudancas', rotulo: 'Mudanças', qtd: resumo.mudancas + resumo.divergencias, icone: <GitCompare className="h-3.5 w-3.5" aria-hidden /> },
    ...((resumo.registros_disponiveis?.length ?? 0) > 0
      ? [
          {
            id: 'registros' as Aba,
            rotulo: 'Registros consolidados',
            qtd: resumo.consolidacao?.registros.length ?? 0,
            icone: <Table2 className="h-3.5 w-3.5" aria-hidden />,
          },
        ]
      : []),
  ];

  return (
    <div className="h-full overflow-y-auto bg-brand-background">
      <div className="mx-auto max-w-[1400px] space-y-3 p-4 text-xs">
        <header className="flex flex-wrap items-center gap-x-4 gap-y-2">
          <div>
            <h2 className="text-base font-bold text-brand-secondary">Cadastros SPED</h2>
            <p className="text-brand-muted">
              {resumo.arquivos.length} arquivo(s) · {estabelecimentos.length} estabelecimento(s) ·{' '}
              {resumo.competencias.length > 1
                ? `${mesAno(resumo.competencias[0])} a ${mesAno(resumo.competencias[resumo.competencias.length - 1])}`
                : mesAno(resumo.competencias[0])}
            </p>
          </div>
          <div className="ml-auto flex flex-wrap items-center gap-2">
            <button type="button" onClick={() => setAdicionando((v) => !v)} aria-expanded={adicionando} className="inline-flex items-center gap-1.5 rounded-lg bg-brand-primary px-3 py-1.5 font-semibold text-brand-on-primary hover:opacity-90">
              <Upload className="h-3.5 w-3.5" aria-hidden /> Adicionar arquivos
            </button>
            <button type="button" onClick={() => setMostrarArquivos(true)} className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border px-3 py-1.5 font-semibold text-brand-secondary hover:border-brand-primary">
              <FileText className="h-3.5 w-3.5" aria-hidden /> Arquivos na base
            </button>
            <button type="button" onClick={() => setEnviarLake(true)} className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border px-3 py-1.5 font-semibold text-brand-secondary hover:border-brand-primary">
              <Database className="h-3.5 w-3.5" aria-hidden /> Enviar para o Data Lake
            </button>
          </div>
        </header>
        {adicionando && entrada(true)}
        {avisoView}
        {erro && <p role="alert" className="rounded-lg bg-status-excluded-bg p-2 text-status-excluded">{erro}</p>}

        <MatrizCompetencias resumo={resumo} />

        {resumo.mudancas_fiscais + resumo.divergencias > 0 && (
          <button
            type="button"
            onClick={() => setAba('mudancas')}
            className="flex w-full items-center gap-2 rounded-xl border border-status-warning/40 bg-status-warning-bg px-3 py-2 text-left text-status-warning hover:border-status-warning"
          >
            <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden />
            <span className="flex-1">
              <b>{resumo.mudancas_fiscais} mudança(s) que pesam no imposto</b> (NCM, tipo do item, CEST...)
              {resumo.divergencias > 0 && <> e <b>{resumo.divergencias} divergência(s)</b> entre a EFD ICMS/IPI e a EFD-Contribuições</>}.
            </span>
            <span className="inline-flex items-center gap-1 font-semibold">
              Ver <ArrowRight className="h-3.5 w-3.5" aria-hidden />
            </span>
          </button>
        )}

        <div className="flex flex-wrap items-center gap-2 border-b border-brand-border">
          <nav role="tablist" aria-label="Cadastros" className="flex gap-0.5">
            {abas.map((a) => (
              <button
                key={a.id}
                type="button"
                role="tab"
                aria-selected={aba === a.id}
                onClick={() => setAba(a.id)}
                className={`-mb-px inline-flex items-center gap-1.5 border-b-2 px-3 py-2 font-semibold ${
                  aba === a.id ? 'border-brand-primary text-brand-primary' : 'border-transparent text-brand-muted hover:text-brand-secondary'
                }`}
              >
                {a.icone} {a.rotulo}
                <span className="rounded-full bg-brand-background px-1.5 text-[10px] text-brand-muted">{a.qtd}</span>
              </button>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-2 pb-1">
            {aba !== 'estabelecimentos' && aba !== 'registros' && estabelecimentos.length > 1 && (
              <label className="inline-flex items-center gap-1 text-brand-text">
                <Term id="estabelecimento">Estabelecimento</Term>
                <select value={estab} onChange={(e) => setEstab(e.target.value)} className="max-w-64 rounded-lg border border-brand-border bg-brand-background px-2 py-1.5 text-xs">
                  <option value="">Todos</option>
                  {estabelecimentos.map(([doc, nome]) => (
                    <option key={doc} value={doc}>
                      {nome} ({cnpj(doc)})
                    </option>
                  ))}
                </select>
              </label>
            )}
            {(aba === 'participantes' || aba === 'mudancas' || aba === 'registros') && (
              <button
                type="button"
                onClick={() => setRevelar((v) => !v)}
                aria-pressed={revelar}
                title="CPF de pessoa física fica mascarado (LGPD); mostre só quando precisar"
                className="inline-flex items-center gap-1 rounded-lg border border-brand-border px-2.5 py-1.5 font-semibold text-brand-secondary hover:border-brand-primary"
              >
                {revelar ? <EyeOff className="h-3.5 w-3.5" aria-hidden /> : <Eye className="h-3.5 w-3.5" aria-hidden />}
                {revelar ? 'Mascarar CPF' : 'Mostrar CPF'}
              </button>
            )}
          </div>
        </div>

        <div role="tabpanel" aria-label={abas.find((a) => a.id === aba)?.rotulo}>
          {aba === 'registros' ? (
            <RegistrosView resumo={resumo} revelar={revelar} onConsolidado={(c) => setResumo((r) => (r ? { ...r, consolidacao: c } : r))} />
          ) : aba === 'mudancas' ? (
            <Mudancas
              resumo={resumo}
              estab={estab}
              revelar={revelar}
              onAbrir={(entidade, chave) => setAberto({ entidade, linha: { _chave: chave } })}
            />
          ) : (
            <Lista
              entidade={aba}
              resumo={resumo}
              estab={aba === 'estabelecimentos' ? '' : estab}
              revelar={revelar}
              onAbrir={(linha) => setAberto({ entidade: aba, linha })}
            />
          )}
        </div>
      </div>

      {aberto && (
        <Historico entidade={aberto.entidade} linha={aberto.linha} resumo={resumo} revelar={revelar} onFechar={() => setAberto(null)} />
      )}
      {enviarLake && (
        <EnviarLake
          lakeDir={lakeDir}
          onFechar={() => setEnviarLake(false)}
          onAbrirLake={
            onAbrirLake &&
            (() => {
              setEnviarLake(false);
              onAbrirLake();
            })
          }
        />
      )}
      {mostrarArquivos && (
        <ArquivosPainel
          resumo={resumo}
          onFechar={() => setMostrarArquivos(false)}
          onRemover={(sha) => void fiscowApi.removerArquivoCadastro(sha).then(setResumo)}
          onLimpar={() => {
            if (window.confirm('Esvaziar a base de cadastros? Os arquivos originais não são apagados.')) {
              void fiscowApi.limparCadastros().then((r) => {
                setResumo(r);
                setMostrarArquivos(false);
                setAviso(null);
              });
            }
          }}
        />
      )}
    </div>
  );
};
