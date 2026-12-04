/**
 * Visão "Dinheiro" do Estúdio (Spec 0017, H1, H3 a H6): o caminho do dinheiro em Sankey, ao lado
 * da visão "Processo" (canvas). Mesma execução, outra forma de ver.
 *
 * Trilha (lote › grupo › ...), "Ver por" (agrupamento), cenário (Como está / Como deveria ser),
 * resumo em números, gráfico, regras da faixa (painel por cima), itens da faixa e tabela equivalente.
 */
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { BookOpen, Calculator, ChevronRight, GitCompare, Lightbulb, Scale, Table2, Upload, Workflow } from 'lucide-react';
import { fiscowApi } from '../../services/api';
import type { Agrupamento, Cenario, Conciliacao, ExplicacaoDiferenca, ItensDinheiro, Orientacao, RaioXResponse, SankeyLayout, SankeyNo, SpedKind } from '../../types/fiscow';
import { ConciliacaoView } from './ConciliacaoView';
import { GuiaCampoPainel } from './GuiaCampoPainel';
import { brl, pct, SITUACAO } from './format';
import { RaioXEntrada } from './RaioXEntrada';
import { RegraPainel } from './RegraPainel';
import { SankeyChart } from './SankeyChart';

const AGRUPAMENTOS: { id: Agrupamento; rotulo: string }[] = [
  { id: 'operacao', rotulo: 'Operação' },
  { id: 'produto', rotulo: 'Produto' },
  { id: 'ncm', rotulo: 'NCM' },
  { id: 'nota', rotulo: 'Nota' },
  { id: 'cliente', rotulo: 'Cliente ou fornecedor' },
  { id: 'uf_dest', rotulo: 'Estado de destino' },
  { id: 'item', rotulo: 'Item' },
];
/** Ao entrar num grupo, o próximo recorte que faz sentido (lote › produto › nota › item). */
const PROXIMO: Record<Agrupamento, Agrupamento> = {
  operacao: 'produto',
  produto: 'nota',
  ncm: 'produto',
  nota: 'item',
  cliente: 'nota',
  uf_dest: 'cliente',
  item: 'item',
};

interface Passo {
  campo: string;
  valor: string;
  rotulo: string;
  agrupamentoAnterior: Agrupamento;
}

interface Props {
  runId: string | null;
  onPronto: (resultado: RaioXResponse) => void;
  onAbrirRegra: (packId: string, ruleId: string) => void;
  onVerNoProcesso: (nodeId: string) => void;
  onAbrirGuia: (sped: SpedKind, registro: string, campo: string) => void;
  /** Etapa "Conferir impostos" selecionada no Processo: o gráfico abre focado nela (H3.2). */
  focoNodeId?: string | null;
}

export const DinheiroView: React.FC<Props> = ({ runId, onPronto, onAbrirRegra, onVerNoProcesso, onAbrirGuia, focoNodeId }) => {
  const [agrupamento, setAgrupamento] = useState<Agrupamento>('operacao');
  const [cenario, setCenario] = useState<Cenario>('declarado');
  const [trilha, setTrilha] = useState<Passo[]>([]);
  const [layout, setLayout] = useState<SankeyLayout | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [semNotas, setSemNotas] = useState(false);
  const [novaEntrada, setNovaEntrada] = useState(false);
  const [selecionado, setSelecionado] = useState<SankeyNo | null>(null);
  const [itens, setItens] = useState<ItensDinheiro | null>(null);
  // Por que ficou a mais / a menos: a conta de cada regra, em frases (0.3.8)
  const [porque, setPorque] = useState<ExplicacaoDiferenca[]>([]);
  const [regra, setRegra] = useState<{ pack: string; rule: string } | null>(null);
  const [tabela, setTabela] = useState(false);
  const [orientacoes, setOrientacoes] = useState<Orientacao[]>([]);
  const [guiaCampo, setGuiaCampo] = useState<Record<string, string> | null>(null);
  const focoAplicado = useRef<string | null>(null);
  // Conciliação XML × SPED (Spec 0019): só existe quando a análise recebeu os dois
  const [conciliacao, setConciliacao] = useState<Conciliacao | null>(null);
  const [aba, setAba] = useState<'dinheiro' | 'conciliacao'>('dinheiro');
  useEffect(() => {
    setConciliacao(null);
    setAba('dinheiro');
    if (!runId) return;
    let cancelado = false;
    fiscowApi
      .getConciliacao(runId)
      .then((c) => !cancelado && setConciliacao(c))
      .catch(() => undefined);
    return () => {
      cancelado = true;
    };
  }, [runId]);
  const detalhes = useRef<HTMLElement>(null);

  // Ao escolher uma faixa, leva o olhar aos detalhes (regra, orientação e itens) logo abaixo
  useEffect(() => {
    if (selecionado) detalhes.current?.scrollIntoView?.({ block: 'nearest', behavior: 'smooth' });
  }, [selecionado]);

  useEffect(() => {
    void fiscowApi.getOrientacoes().then(setOrientacoes).catch(() => setOrientacoes([]));
  }, []);
  const filtros = trilha.map((p) => `${p.campo}:${p.valor}`).join(',');

  // Nova execução: volta ao lote inteiro
  useEffect(() => {
    setTrilha([]);
    setAgrupamento('operacao');
    setSelecionado(null);
    setItens(null);
    setPorque([]);
    setNovaEntrada(false);
  }, [runId]);

  useEffect(() => {
    if (!runId) return;
    let cancelado = false;
    setErro(null);
    fiscowApi
      .getDinheiro(runId, agrupamento, cenario, filtros)
      .then((l) => {
        if (cancelado) return;
        setLayout(l);
        setSemNotas(false);
      })
      .catch((e: unknown) => {
        if (cancelado) return;
        const msg = e instanceof Error ? e.message : 'Não foi possível montar o gráfico.';
        if (/notas fiscais \(XML\)/.test(msg)) setSemNotas(true);
        else setErro(msg);
      });
    return () => {
      cancelado = true;
    };
  }, [runId, agrupamento, cenario, filtros]);

  const selecionar = useCallback(
    (no: SankeyNo) => {
      if (no.coluna === 0 && no.filtro && no.tipo !== 'outros') {
        setTrilha((t) => [...t, { campo: no.filtro!.campo, valor: no.filtro!.valor, rotulo: no.rotulo, agrupamentoAnterior: agrupamento }]);
        setAgrupamento(PROXIMO[agrupamento]);
        setSelecionado(null);
        setItens(null);
        setPorque([]);
        return;
      }
      setSelecionado(no);
      setPorque([]);
      if (runId) {
        void fiscowApi.getDinheiroItens(runId, no.id, filtros).then(setItens).catch(() => setItens(null));
        void fiscowApi.getDinheiroPorque(runId, no.id, filtros).then(setPorque).catch(() => setPorque([]));
      }
    },
    [agrupamento, filtros, runId],
  );

  /** Volta a um nível da trilha (-1 = todas as notas), com o recorte que estava em uso nele. */
  // Foco vindo do Processo: seleciona o tributo conferido pela etapa escolhida no canvas
  useEffect(() => {
    if (!layout || !focoNodeId || focoAplicado.current === focoNodeId) return;
    const alvo = layout.nos.find((n) => n.coluna === 2 && n.regras.some((r) => r.node_id === focoNodeId));
    if (alvo) {
      focoAplicado.current = focoNodeId;
      selecionar(alvo);
    }
  }, [layout, focoNodeId, selecionar]);

  const voltarPara = (indice: number) => {
    setAgrupamento(trilha[indice + 1]?.agrupamentoAnterior ?? agrupamento);
    setTrilha(trilha.slice(0, indice + 1));
    setSelecionado(null);
    setItens(null);
    setPorque([]);
  };

  if (!runId || semNotas || novaEntrada) {
    return (
      <div className="h-full overflow-y-auto bg-brand-background">
        {semNotas && !novaEntrada && (
          <p className="mx-auto mt-6 max-w-3xl rounded-lg bg-brand-surface p-3 text-xs text-brand-muted ring-1 ring-brand-border">
            O fluxo aberto não lê notas fiscais (XML) nem os itens do SPED (C170). Envie os arquivos abaixo para ver o caminho
            do dinheiro.
          </p>
        )}
        <RaioXEntrada onPronto={onPronto} />
      </div>
    );
  }

  const r = layout?.resumo;
  const total = Number(r?.total ?? 0);
  const atencao = conciliacao
    ? Object.values(conciliacao.contagens).reduce(
        (n, c) => n + (c.valores_diferentes ?? 0) + (c.situacao_diferente ?? 0) + (c.so_no_xml ?? 0),
        0,
      )
    : 0;
  const alternancia = conciliacao && (
    <div role="tablist" aria-label="O que ver" className="flex rounded-lg border border-brand-border p-0.5">
      <button type="button" role="tab" aria-selected={aba === 'dinheiro'} onClick={() => setAba('dinheiro')} className={`rounded-md px-2.5 py-1 font-semibold ${aba === 'dinheiro' ? 'bg-brand-primary text-brand-on-primary' : 'text-brand-muted hover:text-brand-secondary'}`}>
        Caminho do dinheiro
      </button>
      <button type="button" role="tab" aria-selected={aba === 'conciliacao'} onClick={() => setAba('conciliacao')} className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 font-semibold ${aba === 'conciliacao' ? 'bg-brand-primary text-brand-on-primary' : 'text-brand-muted hover:text-brand-secondary'}`}>
        <GitCompare className="h-3.5 w-3.5" aria-hidden /> Conciliação XML × SPED
        {atencao > 0 && <span className="rounded-full bg-status-warning-bg px-1.5 text-[10px] text-status-warning">{atencao}</span>}
      </button>
    </div>
  );
  if (conciliacao && aba === 'conciliacao') {
    return (
      <div className="flex h-full min-h-0 flex-col overflow-y-auto bg-brand-background text-xs">
        <div className="flex flex-wrap items-center gap-3 border-b border-brand-border bg-brand-surface px-4 py-2">
          {alternancia}
          <button type="button" onClick={() => setNovaEntrada(true)} className="ml-auto inline-flex items-center gap-1 rounded-lg border border-brand-border px-2.5 py-1 font-semibold text-brand-secondary">
            <Upload className="h-3.5 w-3.5" aria-hidden /> Outros arquivos
          </button>
        </div>
        <ConciliacaoView runId={runId} dados={conciliacao} />
      </div>
    );
  }
  return (
    <div className="flex h-full min-h-0 flex-col overflow-y-auto bg-brand-background text-xs">
      {/* Controles: uma linha, acima do gráfico */}
      <div className="flex flex-wrap items-center gap-3 border-b border-brand-border bg-brand-surface px-4 py-2">
        {alternancia}
        <nav aria-label="Trilha" className="flex flex-wrap items-center gap-1">
          <button type="button" onClick={() => voltarPara(-1)} className={`rounded px-1.5 py-0.5 font-semibold ${trilha.length ? 'text-brand-primary hover:underline' : 'text-brand-secondary'}`}>
            Todas as notas
          </button>
          {trilha.map((p, i) => (
            <React.Fragment key={`${p.campo}-${p.valor}-${i}`}>
              <ChevronRight className="h-3 w-3 text-brand-muted" aria-hidden />
              <button
                type="button"
                onClick={() => voltarPara(i)}
                aria-current={i === trilha.length - 1 ? 'page' : undefined}
                className={`max-w-[220px] truncate rounded px-1.5 py-0.5 font-semibold ${i === trilha.length - 1 ? 'text-brand-secondary' : 'text-brand-primary hover:underline'}`}
              >
                {p.rotulo}
              </button>
            </React.Fragment>
          ))}
        </nav>
        <label className="ml-auto flex items-center gap-1.5 text-brand-muted">
          Ver por
          <select
            value={agrupamento}
            onChange={(e) => {
              setAgrupamento(e.target.value as Agrupamento);
              setSelecionado(null);
              setItens(null);
              setPorque([]);
            }}
            className="rounded-md border border-brand-border bg-brand-background px-2 py-1 font-semibold text-brand-secondary"
          >
            {AGRUPAMENTOS.map((a) => (
              <option key={a.id} value={a.id}>
                {a.rotulo}
              </option>
            ))}
          </select>
        </label>
        <div role="radiogroup" aria-label="Cenário" className="flex rounded-lg border border-brand-border p-0.5">
          {(
            [
              ['declarado', 'Como está'],
              ['esperado', 'Como deveria ser'],
              ['comparar', 'Comparar'],
            ] as const
          ).map(([id, rotulo]) => (
            <button
              key={id}
              type="button"
              role="radio"
              aria-checked={cenario === id}
              onClick={() => setCenario(id)}
              className={`rounded-md px-2.5 py-1 font-semibold ${cenario === id ? 'bg-brand-primary text-brand-on-primary' : 'text-brand-muted hover:text-brand-secondary'}`}
            >
              {rotulo}
            </button>
          ))}
        </div>
        <button type="button" onClick={() => setTabela((v) => !v)} aria-pressed={tabela} className="inline-flex items-center gap-1 rounded-lg border border-brand-border px-2.5 py-1 font-semibold text-brand-secondary">
          <Table2 className="h-3.5 w-3.5" aria-hidden /> {tabela ? 'Ver gráfico' : 'Ver em tabela'}
        </button>
        <button type="button" onClick={() => setNovaEntrada(true)} className="inline-flex items-center gap-1 rounded-lg border border-brand-border px-2.5 py-1 font-semibold text-brand-secondary">
          <Upload className="h-3.5 w-3.5" aria-hidden /> Outros arquivos
        </button>
      </div>

      {erro && <p role="alert" className="m-4 rounded-lg bg-status-excluded-bg p-3 text-status-excluded">{erro}</p>}

      {r && (
        <div className="grid grid-cols-2 gap-2 px-4 pt-3 sm:grid-cols-3 lg:grid-cols-6">
          {[
            { rotulo: 'Total das notas', valor: brl(r.total) },
            { rotulo: cenario === 'esperado' ? 'Impostos pela regra' : 'Impostos na nota', valor: brl(cenario === 'esperado' ? r.tributos_esperados : r.tributos_declarados) },
            { rotulo: 'Conferido e conforme', valor: brl(r.por_situacao.conforme ?? 0) },
            { rotulo: '▼ A regularizar (imposto a menos)', valor: brl(r.a_regularizar) },
            { rotulo: '▲ A recuperar (imposto a mais)', valor: brl(r.a_recuperar) },
            { rotulo: 'Itens · notas', valor: `${r.itens} · ${r.notas}` },
          ].map((k) => (
            <div key={k.rotulo} className="rounded-xl border border-brand-border bg-brand-surface p-2.5">
              <div className="text-[11px] text-brand-muted">{k.rotulo}</div>
              <div className="mt-0.5 text-sm font-semibold text-brand-text">{k.valor}</div>
            </div>
          ))}
        </div>
      )}
      {r && (Number(r.nao_explicado) > 0 || Number(r.informativos.difal) > 0 || Number(r.informativos.ibs) + Number(r.informativos.cbs) > 0) && (
        <p className="px-4 pt-2 text-[11px] text-brand-muted">
          {Number(r.nao_explicado) > 0 && <>Não explicado (total da nota maior que a soma dos componentes): {brl(r.nao_explicado)}. </>}
          {Number(r.informativos.difal) > 0 && <>DIFAL (partilha do ICMS, fora do total): {brl(r.informativos.difal)}. </>}
          {Number(r.informativos.ibs) + Number(r.informativos.cbs) > 0 && (
            <>IBS e CBS (ano de teste de 2026, fora do total): {brl(Number(r.informativos.ibs) + Number(r.informativos.cbs))}.</>
          )}
        </p>
      )}

      <div className="px-4 py-3">
        {cenario === 'esperado' && (
          <p role="note" className="mb-2 rounded-lg bg-brand-surface px-3 py-2 text-brand-text ring-1 ring-brand-border">
            <b>Como deveria ser:</b> os impostos estão com os valores que a regra indica. O preço da
            mercadoria não muda; o que muda é o <b>valor sem tributos</b> (o que sobra para a empresa).
            As situações continuam marcando onde estava a diferença.
          </p>
        )}
        {cenario === 'comparar' && (
          <p role="note" className="mb-2 rounded-lg bg-brand-surface px-3 py-2 text-brand-text ring-1 ring-brand-border">
            <b>Comparar:</b> em cada tributo conferido, a parte cheia é o que a nota e a regra têm em
            comum; o <b>tracejado</b> é o que falta pela regra (imposto a menos) e a parte{' '}
            <b>destacada</b> é o que sobra (imposto a mais). Se corrigido: {brl(r?.a_regularizar ?? 0)} a
            regularizar e {brl(r?.a_recuperar ?? 0)} a recuperar.
          </p>
        )}
        {layout && !tabela && <SankeyChart layout={layout} selecionado={selecionado?.id ?? null} onSelecionar={selecionar} />}
        {layout && tabela && <TabelaEquivalente layout={layout} total={total} onSelecionar={selecionar} />}
        {layout && layout.nos.length === 0 && <p className="text-center text-brand-muted">Nada a mostrar neste recorte.</p>}
        {!layout && !erro && <p className="text-center text-brand-muted">Montando o gráfico...</p>}
      </div>

      {selecionado && (
        <section ref={detalhes} aria-label={`Detalhes de ${selecionado.rotulo}`} className="mx-4 mb-4 space-y-3 rounded-xl border border-brand-border bg-brand-surface p-3">
          <header className="flex flex-wrap items-baseline justify-between gap-2">
            <h3 className="text-sm font-bold text-brand-secondary">
              {selecionado.situacao ? `${SITUACAO[selecionado.situacao]?.icone ?? ''} ` : ''}
              {selecionado.rotulo} · {brl(selecionado.valor)}
            </h3>
            <span className="text-brand-muted">{pct(Number(selecionado.valor), total)} do total</span>
          </header>
          {selecionado.situacao && <p className="text-brand-text">{SITUACAO[selecionado.situacao]?.explicacao}</p>}
          {porque.length > 0 && (
            <div role="note" aria-label="Por que ficou a mais ou a menos" className="rounded-lg border border-brand-border bg-brand-background p-2.5">
              <p className="flex items-center gap-1 font-bold text-brand-secondary">
                <Calculator className="h-3.5 w-3.5 text-brand-accent" aria-hidden />
                {porque.every((p) => p.situacao === 'a_mais')
                  ? 'Por que é imposto a mais'
                  : porque.every((p) => p.situacao === 'a_menos')
                    ? 'Por que é imposto a menos'
                    : 'Por que é imposto a mais ou a menos'}
              </p>
              <ul className="mt-1 space-y-2">
                {porque.map((p) => (
                  <li key={`${p.tributo}-${p.situacao}-${p.regra_id ?? ''}`} className="leading-snug">
                    <p className="text-brand-text">
                      <span className="mr-1">{SITUACAO[p.situacao]?.icone ?? ''}</span>
                      {p.frase}
                    </p>
                    {p.exemplo && <p className="mt-0.5 text-[11px] text-brand-muted">{p.exemplo}</p>}
                    {p.dispositivo_legal && (
                      <p className="mt-0.5 text-[11px] text-brand-muted">
                        Base legal:{' '}
                        {p.regra_pack_id && p.regra_id ? (
                          <button
                            type="button"
                            onClick={() => setRegra({ pack: p.regra_pack_id!, rule: p.regra_id! })}
                            className="inline-flex items-center gap-1 font-semibold text-brand-secondary hover:text-brand-primary hover:underline"
                          >
                            <Scale className="h-3 w-3 text-brand-accent" aria-hidden />
                            {p.dispositivo_legal}
                          </button>
                        ) : (
                          p.dispositivo_legal
                        )}
                      </p>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {(() => {
            const o = orientacoes.find((x) => x.situacao === selecionado.situacao);
            if (!o) return null;
            return (
              <div role="note" className="rounded-lg border border-brand-border bg-brand-background p-2.5">
                <p className="flex items-center gap-1 font-bold text-brand-secondary">
                  <Lightbulb className="h-3.5 w-3.5 text-brand-accent" aria-hidden /> {o.titulo}
                </p>
                <p className="mt-1 leading-snug text-brand-text">{o.texto}</p>
                {o.fontes.length > 0 && (
                  <p className="mt-1 text-[11px] text-brand-muted">
                    Fontes:{' '}
                    {o.fontes.map((f, i) => (
                      <React.Fragment key={f.titulo}>
                        {i > 0 && '; '}
                        <a href={f.url} target="_blank" rel="noreferrer" className="hover:text-brand-primary hover:underline">
                          {f.titulo}
                        </a>
                      </React.Fragment>
                    ))}
                  </p>
                )}
              </div>
            );
          })()}
          {selecionado.campo_guia && (
            <button
              type="button"
              onClick={() => setGuiaCampo(selecionado.campo_guia ?? null)}
              className="inline-flex items-center gap-1 rounded-lg border border-brand-border px-2.5 py-1 font-semibold text-brand-secondary hover:border-brand-primary"
            >
              <BookOpen className="h-3.5 w-3.5 text-brand-primary" aria-hidden />
              O que é este campo no Guia SPED ({selecionado.campo_guia.registro} › {selecionado.campo_guia.campo})
            </button>
          )}
          {selecionado.regras.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {selecionado.regras.map((rg) => (
                <span key={`${rg.node_id}-${rg.rule_id}`} className="inline-flex items-center gap-1 rounded-full border border-brand-border bg-brand-background py-0.5 pl-2 pr-1">
                  <button type="button" onClick={() => setRegra({ pack: rg.pack_id, rule: rg.rule_id })} className="inline-flex items-center gap-1 font-semibold text-brand-secondary hover:text-brand-primary">
                    <Scale className="h-3 w-3 text-brand-accent" aria-hidden />
                    {rg.titulo} · {rg.dispositivo_legal}
                  </button>
                  <button type="button" onClick={() => onVerNoProcesso(rg.node_id)} title="Ver a etapa no Processo" aria-label={`Ver a etapa de ${rg.titulo} no Processo`} className="rounded-full p-1 text-brand-muted hover:text-brand-primary">
                    <Workflow className="h-3 w-3" aria-hidden />
                  </button>
                </span>
              ))}
            </div>
          )}
          {itens && itens.total > 0 && (
            <div className="max-h-72 overflow-auto rounded-lg border border-brand-border">
              <table className="w-full text-left text-[11px]">
                <caption className="sr-only">Itens de {selecionado.rotulo}</caption>
                <thead className="sticky top-0 bg-brand-background text-brand-muted">
                  <tr>
                    <th className="px-2 py-1.5">Nota</th>
                    <th className="px-2 py-1.5">Item</th>
                    <th className="px-2 py-1.5">Produto</th>
                    <th className="px-2 py-1.5">CFOP</th>
                    <th className="px-2 py-1.5 text-right">Na nota</th>
                    <th className="px-2 py-1.5 text-right">Pela regra</th>
                    <th className="px-2 py-1.5">Situação</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-brand-border/60">
                  {itens.itens.map((it) => (
                    <tr key={`${it.chave_nfe}-${it.n_item}`}>
                      <td className="px-2 py-1">NF {it.numero_nf}</td>
                      <td className="px-2 py-1">{it.n_item || '—'}</td>
                      <td className="px-2 py-1">{it.produto}</td>
                      <td className="px-2 py-1 font-mono">{it.cfop ?? '—'}</td>
                      <td className="px-2 py-1 text-right">{brl(it.valor_declarado)}</td>
                      <td className="px-2 py-1 text-right">{brl(it.valor_esperado)}</td>
                      <td className="px-2 py-1">{it.situacoes.map((s) => `${SITUACAO[s]?.icone ?? ''} ${SITUACAO[s]?.rotulo ?? s}`).join(', ') || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {itens.total > itens.itens.length && (
                <p className="p-2 text-brand-muted">Mostrando {itens.itens.length} de {itens.total} itens.</p>
              )}
            </div>
          )}
        </section>
      )}

      {guiaCampo && (
        <GuiaCampoPainel
          sped={guiaCampo.sped as SpedKind}
          registro={guiaCampo.registro}
          campo={guiaCampo.campo}
          onFechar={() => setGuiaCampo(null)}
          onAbrirEmGuias={() => {
            const g = guiaCampo;
            setGuiaCampo(null);
            onAbrirGuia(g.sped as SpedKind, g.registro, g.campo);
          }}
        />
      )}

      {regra && runId && (
        <RegraPainel
          runId={runId}
          packId={regra.pack}
          ruleId={regra.rule}
          onFechar={() => setRegra(null)}
          onAbrirEmRegras={(p, rr) => {
            setRegra(null);
            onAbrirRegra(p, rr);
          }}
        />
      )}
    </div>
  );
};

const COLUNAS = ['Grupo', 'Composição do valor', 'Tributo', 'Situação da conferência'];

/** Tabela equivalente ao gráfico (RF-009): todo valor do Sankey sem depender dele. */
const TabelaEquivalente: React.FC<{ layout: SankeyLayout; total: number; onSelecionar: (no: SankeyNo) => void }> = ({ layout, total, onSelecionar }) => (
  <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
    {COLUNAS.map((titulo, ci) => (
      <table key={titulo} className="w-full rounded-xl border border-brand-border bg-brand-surface text-[11px]">
        <caption className="px-2 pt-2 text-left font-bold text-brand-secondary">{titulo}</caption>
        <tbody>
          {layout.nos
            .filter((n) => n.coluna === ci)
            .map((n) => (
              <tr key={n.id} className="border-t border-brand-border/60">
                <td className="px-2 py-1">
                  <button type="button" onClick={() => onSelecionar(n)} className="text-left text-brand-text hover:text-brand-primary hover:underline">
                    {n.situacao ? `${SITUACAO[n.situacao]?.icone ?? ''} ` : ''}
                    {n.rotulo}
                  </button>
                </td>
                <td className="px-2 py-1 text-right font-semibold text-brand-text">{brl(n.valor)}</td>
                <td className="px-2 py-1 text-right text-brand-muted">{pct(Number(n.valor), total)}</td>
              </tr>
            ))}
        </tbody>
      </table>
    ))}
  </div>
);
