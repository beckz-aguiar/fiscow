/**
 * Desenho do Sankey do Raio-X (Spec 0017, H4). As coordenadas vêm prontas do backend (layout
 * determinístico); aqui só se desenha, anima a troca de cenário e trata hover, foco e clique.
 *
 * Guia de visualização: cor só para situação (com ícone e rótulo, nunca só cor); faixas neutras
 * translúcidas; texto sempre na cor de texto; tooltip complementa (a tabela tem tudo).
 */
import React, { useEffect, useMemo, useRef, useState } from 'react';
import type { SankeyFaixa, SankeyLayout, SankeyNo } from '../../types/fiscow';
import { brl, brlCompacto, pct, SITUACAO } from './format';

const MARGEM_Y = 14;
const DURACAO_MS = 450;

interface Props {
  layout: SankeyLayout;
  selecionado: string | null;
  onSelecionar: (no: SankeyNo) => void;
}

function caminho(f: SankeyFaixa, deslocamento = 0): string {
  const xm = (f.x0 + f.x1) / 2;
  const y0 = f.y0 + deslocamento;
  const y1 = f.y1 + deslocamento;
  return `M${f.x0},${y0} C${xm},${y0} ${xm},${y1} ${f.x1},${y1}`;
}

/**
 * Modo "Comparar" (Spec 0017, H6.3): a faixa tem a largura do maior valor e se divide em parte
 * comum (cheia), o que falta pela regra (tracejado: imposto a menos) e o que sobra (destacado:
 * imposto a mais).
 */
function partesComparar(f: SankeyFaixa): { comum: number; diferenca: number; falta: boolean } | null {
  const decl = Number(f.valor_declarado);
  const esp = Number(f.valor_esperado);
  const total = Number(f.valor);
  if (!total || Math.abs(decl - esp) < 0.005) return null;
  const k = f.espessura / total;
  return { comum: Math.min(decl, esp) * k, diferenca: Math.abs(decl - esp) * k, falta: esp > decl };
}

function corDoNo(no: SankeyNo): string {
  // Só a situação tem cor; os demais nós são neutros e discretos (a cor é reservada para status)
  return no.situacao ? (SITUACAO[no.situacao]?.cor ?? 'var(--brand-text-muted)') : 'var(--brand-text-muted)';
}

function prefereMenosMovimento(): boolean {
  return typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
}

/** Interpola nós e faixas de mesmo id entre o desenho anterior e o novo (troca de cenário). */
function useLayoutAnimado(layout: SankeyLayout): SankeyLayout {
  const [atual, setAtual] = useState(layout);
  const anterior = useRef(layout);
  useEffect(() => {
    const de = anterior.current;
    anterior.current = layout;
    const mesmosIds = de.nos.length === layout.nos.length && de.nos.every((n, i) => n.id === layout.nos[i]?.id);
    if (!mesmosIds || prefereMenosMovimento()) {
      setAtual(layout);
      return;
    }
    const inicio = performance.now();
    let quadro = 0;
    const mix = (a: number, b: number, t: number) => a + (b - a) * t;
    const passo = (agora: number) => {
      const t = Math.min(1, (agora - inicio) / DURACAO_MS);
      const e = 1 - (1 - t) ** 3;
      const faixasDe = new Map(de.faixas.map((f) => [f.id, f]));
      setAtual({
        ...layout,
        nos: layout.nos.map((n, i) => ({ ...n, y: mix(de.nos[i].y, n.y, e), altura: mix(de.nos[i].altura, n.altura, e) })),
        faixas: layout.faixas.map((f) => {
          const a = faixasDe.get(f.id);
          return a
            ? { ...f, y0: mix(a.y0, f.y0, e), y1: mix(a.y1, f.y1, e), espessura: mix(a.espessura, f.espessura, e) }
            : f;
        }),
      });
      if (t < 1) quadro = requestAnimationFrame(passo);
    };
    quadro = requestAnimationFrame(passo);
    return () => cancelAnimationFrame(quadro);
  }, [layout]);
  return atual;
}

interface Dica {
  x: number;
  y: number;
  titulo: string;
  valor: string;
  detalhe: string;
}

export const SankeyChart: React.FC<Props> = ({ layout, selecionado, onSelecionar }) => {
  const desenho = useLayoutAnimado(layout);
  const [foco, setFoco] = useState<string | null>(null);
  const [dica, setDica] = useState<Dica | null>(null);
  const caixa = useRef<HTMLDivElement>(null);
  const total = Number(layout.resumo.total);
  const ativo = foco ?? selecionado;

  // Faixas e nós ligados ao nó em destaque (os demais ficam mais apagados)
  const { ligadas, conectados } = useMemo(() => {
    if (!ativo) return { ligadas: null, conectados: null };
    const fs = desenho.faixas.filter((f) => f.origem === ativo || f.destino === ativo);
    return {
      ligadas: new Set(fs.map((f) => f.id)),
      conectados: new Set([ativo, ...fs.flatMap((f) => [f.origem, f.destino])]),
    };
  }, [ativo, desenho.faixas]);

  const mostrarDica = (e: React.MouseEvent | React.FocusEvent, titulo: string, valor: number, detalhe: string) => {
    const r = caixa.current?.getBoundingClientRect();
    const alvo = (e.currentTarget as Element).getBoundingClientRect();
    const px = 'clientX' in e ? e.clientX : alvo.left + alvo.width / 2;
    const py = 'clientY' in e ? e.clientY : alvo.top;
    setDica({ x: px - (r?.left ?? 0), y: py - (r?.top ?? 0), titulo, valor: brl(valor), detalhe });
  };

  const detalheNo = (no: SankeyNo) => {
    const partes = [`${pct(Number(no.valor), total)} do total`];
    if (no.situacao) partes.push(SITUACAO[no.situacao]?.explicacao ?? '');
    if (no.regras.length) partes.push(`${no.regras.length} regra(s) aplicada(s) — clique para ver`);
    if (no.coluna === 0 && no.filtro) partes.push('Clique para abrir este grupo');
    return partes.join(' · ');
  };

  const altura = desenho.altura + MARGEM_Y * 2;
  return (
    <div ref={caixa} className="relative w-full" onMouseLeave={() => setDica(null)}>
      <svg
        viewBox={`0 ${-MARGEM_Y} ${desenho.largura} ${altura}`}
        className="h-auto w-full"
        role="group"
        aria-label={`Caminho do dinheiro: total de ${brl(total)} dividido em composição, tributos e situação da conferência`}
      >
        <g>
          {desenho.faixas.map((f) => {
            const sit = f.situacao ? SITUACAO[f.situacao] : null;
            const realce = ligadas ? ligadas.has(f.id) : false;
            const partes = layout.cenario === 'comparar' && f.situacao ? partesComparar(f) : null;
            if (partes) {
              const topo = -f.espessura / 2;
              const cor = sit ? sit.cor : 'var(--brand-text-muted)';
              return (
                <g key={f.id} opacity={ligadas && !realce ? 0.25 : 1}>
                  {partes.comum > 0 && (
                    <path d={caminho(f, topo + partes.comum / 2)} fill="none" stroke={cor} strokeOpacity={0.3} strokeWidth={Math.max(partes.comum, 1)} />
                  )}
                  <path
                    d={caminho(f, topo + partes.comum + partes.diferenca / 2)}
                    fill="none"
                    stroke={cor}
                    strokeWidth={Math.max(partes.diferenca, 1.5)}
                    strokeOpacity={partes.falta ? 0.55 : 0.75}
                    strokeDasharray={partes.falta ? '8 5' : undefined}
                  >
                    <title>{`${partes.falta ? 'Falta pela regra' : 'Sobra em relação à regra'}: ${brl(Math.abs(Number(f.valor_esperado) - Number(f.valor_declarado)))}`}</title>
                  </path>
                </g>
              );
            }
            return (
              <path
                key={f.id}
                d={caminho(f)}
                fill="none"
                stroke={sit ? sit.cor : 'var(--brand-text-muted)'}
                strokeWidth={Math.max(f.espessura, 1)}
                strokeOpacity={ligadas ? (realce ? 0.5 : 0.08) : sit ? 0.32 : 0.2}
                onMouseMove={(e) =>
                  mostrarDica(
                    e,
                    `${layout.nos.find((n) => n.id === f.origem)?.rotulo ?? ''} → ${layout.nos.find((n) => n.id === f.destino)?.rotulo ?? ''}`,
                    Number(f.valor),
                    `${pct(Number(f.valor), total)} do total`,
                  )
                }
              />
            );
          })}
        </g>
        <g>
          {desenho.nos.map((no) => {
            const sit = no.situacao ? SITUACAO[no.situacao] : null;
            const esquerda = no.coluna === 0;
            const tx = esquerda ? no.x - 8 : no.x + no.largura + 8;
            const cy = no.y + no.altura / 2;
            // Situação é a informação principal: o rótulo aparece sempre (numa linha só se a faixa
            // for fina); nas outras colunas, só quando cabe sem se sobrepor
            const umaLinha = no.coluna === 3 && no.altura < 22;
            const mostraRotulo = no.coluna === 3 || no.altura >= 9;
            const mostraValor = !umaLinha && no.altura >= 22;
            const rotulo = `${sit ? `${sit.icone} ` : ''}${no.rotulo}`;
            // Comparar: a situação mostra "na nota → pela regra"
            const decl = Number(no.valor_declarado);
            const esp = Number(no.valor_esperado);
            const valorTexto =
              layout.cenario === 'comparar' && no.coluna === 3 && Math.abs(decl - esp) >= 0.005
                ? `${brlCompacto(decl)} → ${brlCompacto(esp)}`
                : brlCompacto(Number(no.valor));
            return (
              <g
                key={no.id}
                role="button"
                tabIndex={0}
                aria-pressed={selecionado === no.id}
                aria-label={`${rotulo}: ${brl(Number(no.valor))}, ${pct(Number(no.valor), total)} do total`}
                className="cursor-pointer outline-none"
                onClick={() => onSelecionar(no)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    onSelecionar(no);
                  }
                }}
                onMouseEnter={() => setFoco(no.id)}
                onMouseLeave={() => setFoco(null)}
                onMouseMove={(e) => mostrarDica(e, rotulo, Number(no.valor), detalheNo(no))}
                onFocus={(e) => {
                  setFoco(no.id);
                  mostrarDica(e, rotulo, Number(no.valor), detalheNo(no));
                }}
                onBlur={() => {
                  setFoco(null);
                  setDica(null);
                }}
              >
                {/* Área de clique maior que a marca */}
                <rect x={no.x - 6} y={no.y - 3} width={no.largura + 12} height={Math.max(no.altura, 1) + 6} fill="transparent" />
                <rect
                  x={no.x}
                  y={no.y}
                  width={no.largura}
                  height={Math.max(no.altura, 1)}
                  rx={2}
                  fill={corDoNo(no)}
                  opacity={conectados && !conectados.has(no.id) ? 0.35 : 1}
                />
                {selecionado === no.id && (
                  <rect x={no.x - 3} y={no.y - 3} width={no.largura + 6} height={Math.max(no.altura, 1) + 6} rx={4} fill="none" stroke="var(--brand-primary)" strokeWidth={2} />
                )}
                {mostraRotulo && (
                  <text
                    x={tx}
                    y={mostraValor ? cy - 3 : cy + 4}
                    textAnchor={esquerda ? 'end' : 'start'}
                    fontSize={12}
                    fontWeight={600}
                    fill="var(--brand-text-primary)"
                    paintOrder="stroke"
                    stroke="var(--brand-surface)"
                    strokeWidth={3}
                  >
                    {umaLinha ? `${rotulo} · ${valorTexto}` : rotulo.length > 34 ? `${rotulo.slice(0, 33)}…` : rotulo}
                  </text>
                )}
                {mostraValor && (
                  <text
                    x={tx}
                    y={cy + 12}
                    textAnchor={esquerda ? 'end' : 'start'}
                    fontSize={11}
                    fill="var(--brand-text-muted)"
                    paintOrder="stroke"
                    stroke="var(--brand-surface)"
                    strokeWidth={3}
                  >
                    {valorTexto}
                  </text>
                )}
              </g>
            );
          })}
        </g>
      </svg>
      {dica && (
        <div
          role="tooltip"
          className="pointer-events-none absolute z-10 max-w-xs rounded-lg border border-brand-border bg-brand-surface px-3 py-2 text-xs shadow-card"
          style={{ left: Math.min(dica.x + 12, (caixa.current?.clientWidth ?? 600) - 260), top: dica.y + 12 }}
        >
          <div className="text-sm font-bold text-brand-text">{dica.valor}</div>
          <div className="font-semibold text-brand-secondary">{dica.titulo}</div>
          <div className="mt-0.5 text-brand-muted">{dica.detalhe}</div>
        </div>
      )}
    </div>
  );
};
