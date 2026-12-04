/**
 * Guia passo a passo (0.3.8, Spec 0023): na primeira vez que o Fiscow abre (depois de escolher o
 * modo), um passeio pelas partes da tela, destacando cada uma. Dá para fechar a qualquer momento
 * (botão ou Esc) e reabrir em Menu → Guia passo a passo.
 *
 * Cada passo aponta para um elemento da tela por seletor CSS. Se o elemento não estiver visível
 * (ex.: a Vaquinha desligada), o cartão aparece no centro, sem destaque.
 */
import React, { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { ArrowLeft, ArrowRight, Compass, X } from 'lucide-react';

export const TOUR_STORAGE_KEY = 'fiscow.tour.v1';

export interface PassoGuia {
  /** Seletor do elemento destacado; sem seletor, o cartão fica no centro. */
  alvo?: string;
  titulo: string;
  texto: React.ReactNode;
}

export const PASSOS_GUIA: PassoGuia[] = [
  {
    titulo: 'Boas-vindas ao Fiscow',
    texto: (
      <>
        O Fiscow confere notas fiscais e arquivos SPED com regras fiscais que mostram a lei de onde vêm, e explica cada resultado. Este guia
        mostra as partes da tela em poucos passos. Você pode fechá-lo quando quiser (botão <b>Fechar guia</b> ou a tecla Esc) e reabrir em{' '}
        <b>Menu → Guia passo a passo</b>.
      </>
    ),
  },
  {
    alvo: '[data-tour="areas"]',
    titulo: 'As áreas do Fiscow',
    texto: (
      <>
        <b>Guias SPED</b> explica cada registro e campo do arquivo. <b>Regras tributárias</b> mostra (e deixa editar) as regras usadas na
        conferência. <b>Cadastros SPED</b> junta os cadastros e os registros escolhidos de vários arquivos. <b>Estúdio</b> é onde você monta e
        executa a análise.
      </>
    ),
  },
  {
    alvo: 'aside[aria-label="Ferramentas"]',
    titulo: 'Ferramentas',
    texto: (
      <>
        Cada ferramenta faz uma tarefa: ler notas ou SPED, filtrar, aplicar regras fiscais, montar o Dossiê. Clique ou arraste uma delas para o
        canvas.
      </>
    ),
  },
  {
    alvo: '[data-tour="canvas"]',
    titulo: 'O canvas',
    texto: (
      <>
        Aqui você liga as ferramentas, arrastando a bolinha da direita de uma até a esquerda da próxima. Para começar, escolha uma trilha pronta
        (com arquivos de exemplo) ou explore livremente com as suas bases.
      </>
    ),
  },
  {
    alvo: '[data-tour="executar"]',
    titulo: 'Executar o fluxo',
    texto: (
      <>
        Roda a análise inteira no seu computador, sem internet e sem inteligência artificial no cálculo: os mesmos arquivos dão sempre o mesmo
        resultado.
      </>
    ),
  },
  {
    alvo: '[data-tour="visao"]',
    titulo: 'Processo e Dinheiro',
    texto: (
      <>
        <b>Processo</b> mostra as etapas do fluxo. <b>Dinheiro</b> mostra para onde foi cada real: clique em “imposto a mais” ou “a menos” para
        ver a conta que explica a diferença e a lei da regra usada.
      </>
    ),
  },
  {
    alvo: '[data-tour="dossie"]',
    titulo: 'Dossiê',
    texto: <>O relatório final, com as evidências, as regras aplicadas e a base legal. Dá para salvar em PDF.</>,
  },
  {
    alvo: '[data-tour="modo"]',
    titulo: 'Essencial ou Especialista',
    texto: (
      <>
        Muda só a forma de apresentar: nomes simples e explicações (Essencial) ou os códigos originais e o SQL (Especialista). Os números são os
        mesmos.
      </>
    ),
  },
  {
    alvo: '[data-tour="menu"]',
    titulo: 'Menu',
    texto: (
      <>
        Salvar e abrir fluxos, trocar a paleta de cores, o Data Lake, o Explorador SPED, a ajuda da Vaquinha e este guia, para rever quando
        quiser.
      </>
    ),
  },
  {
    titulo: 'Pronto para começar',
    texto: (
      <>
        Uma boa primeira análise: escolha a trilha <b>Conferir alíquotas de ICMS</b> em “Por onde começar?”, clique em <b>Executar fluxo</b> e abra a visão{' '}
        <b>Dinheiro</b>. Dúvidas? A Vaquinha, no canto da tela, responde as mais comuns.
      </>
    ),
  },
];

export function guiaJaVisto(): boolean {
  try {
    return window.localStorage.getItem(TOUR_STORAGE_KEY) !== null;
  } catch {
    return true; // sem armazenamento, não insiste em abrir sozinho
  }
}

function marcarVisto(): void {
  try {
    window.localStorage.setItem(TOUR_STORAGE_KEY, 'visto');
  } catch {
    /* sem armazenamento: só não lembra */
  }
}

interface Caixa {
  top: number;
  left: number;
  width: number;
  height: number;
}

const MARGEM = 8;
const LARGURA_CARTAO = 360;

function caixaDoAlvo(alvo?: string): Caixa | null {
  if (!alvo) return null;
  const el = document.querySelector(alvo);
  if (!el) return null;
  const r = el.getBoundingClientRect();
  if (r.width === 0 && r.height === 0) return null;
  return { top: r.top - MARGEM / 2, left: r.left - MARGEM / 2, width: r.width + MARGEM, height: r.height + MARGEM };
}

/** Cartão ao lado do alvo sem cobri-lo: embaixo, em cima, à direita ou à esquerda (o que couber). */
export function posicaoCartao(
  caixa: Caixa | null,
  alturaCartao: number,
  vw = window.innerWidth,
  vh = window.innerHeight,
): React.CSSProperties {
  const borda = 16;
  const espaco = 12;
  const largura = Math.min(LARGURA_CARTAO, vw - 2 * borda);
  const limitarX = (x: number) => Math.min(Math.max(borda, x), vw - largura - borda);
  const limitarY = (y: number) => Math.min(Math.max(borda, y), vh - alturaCartao - borda);
  // Sem alvo: centralizado pelo CSS, acompanha a janela ao maximizar ou redimensionar
  if (!caixa) return { width: largura, left: '50%', top: '50%', transform: 'translate(-50%, -50%)', maxHeight: vh - 2 * borda, overflowY: 'auto' };
  const centroX = limitarX(caixa.left + caixa.width / 2 - largura / 2);
  const abaixo = caixa.top + caixa.height + espaco;
  if (abaixo + alturaCartao <= vh - borda) return { width: largura, left: centroX, top: abaixo };
  const acima = caixa.top - alturaCartao - espaco;
  if (acima >= borda) return { width: largura, left: centroX, top: acima };
  const topoLado = limitarY(caixa.top + Math.min(caixa.height, vh) / 3 - alturaCartao / 2);
  const direita = caixa.left + caixa.width + espaco;
  if (direita + largura <= vw - borda) return { width: largura, left: direita, top: topoLado };
  const esquerda = caixa.left - largura - espaco;
  if (esquerda >= borda) return { width: largura, left: esquerda, top: topoLado };
  return { width: largura, left: centroX, top: limitarY(vh - alturaCartao - borda) };
}

export const GuiaPassoAPasso: React.FC<{
  aberto: boolean;
  onFechar: () => void;
  passos?: PassoGuia[];
}> = ({ aberto, onFechar, passos = PASSOS_GUIA }) => {
  const [indice, setIndice] = useState(0);
  const [caixa, setCaixa] = useState<Caixa | null>(null);
  const [alturaCartao, setAlturaCartao] = useState(220);
  // Tamanho da janela: muda ao maximizar/redimensionar e reposiciona o cartão
  const [vista, setVista] = useState(() => ({ w: window.innerWidth, h: window.innerHeight }));
  const cartao = useRef<HTMLDivElement>(null);
  const proximo = useRef<HTMLButtonElement>(null);
  const passo = passos[Math.min(indice, passos.length - 1)];
  const ultimo = indice >= passos.length - 1;

  useEffect(() => {
    if (aberto) setIndice(0);
  }, [aberto]);

  const fechar = useCallback(() => {
    marcarVisto();
    onFechar();
  }, [onFechar]);

  // Acompanha o alvo (a tela pode mudar de tamanho ou rolar)
  useLayoutEffect(() => {
    if (!aberto) return;
    const medir = () => {
      const nova = caixaDoAlvo(passo.alvo);
      setCaixa((atual) =>
        atual && nova && atual.top === nova.top && atual.left === nova.left && atual.width === nova.width && atual.height === nova.height
          ? atual
          : nova,
      );
      if (cartao.current) setAlturaCartao(cartao.current.offsetHeight);
      setVista((v) => (v.w === window.innerWidth && v.h === window.innerHeight ? v : { w: window.innerWidth, h: window.innerHeight }));
    };
    medir();
    const el = passo.alvo ? document.querySelector(passo.alvo) : null;
    el?.scrollIntoView?.({ block: 'nearest', inline: 'nearest' });
    window.addEventListener('resize', medir);
    window.addEventListener('scroll', medir, true);
    const t = window.setInterval(medir, 400);
    return () => {
      window.removeEventListener('resize', medir);
      window.removeEventListener('scroll', medir, true);
      window.clearInterval(t);
    };
  }, [aberto, passo]);

  useEffect(() => {
    if (!aberto) return;
    proximo.current?.focus();
    const teclas = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        fechar();
      } else if (e.key === 'ArrowRight') {
        setIndice((i) => Math.min(i + 1, passos.length - 1));
      } else if (e.key === 'ArrowLeft') {
        setIndice((i) => Math.max(i - 1, 0));
      }
    };
    window.addEventListener('keydown', teclas);
    return () => window.removeEventListener('keydown', teclas);
  }, [aberto, fechar, passos.length, indice]);

  if (!aberto) return null;

  return (
    <div className="fixed inset-0 z-[85]" aria-live="polite">
      {/* Escurece a tela e deixa só o alvo iluminado; clicar fora não fecha (só o botão ou Esc) */}
      {caixa ? (
        <div
          aria-hidden
          className="pointer-events-none fixed rounded-xl ring-2 ring-brand-primary transition-all duration-200"
          style={{ ...caixa, boxShadow: '0 0 0 9999px rgba(0,0,0,0.55)' }}
        />
      ) : (
        <div aria-hidden className="fixed inset-0 bg-black/55" />
      )}
      <div
        ref={cartao}
        role="dialog"
        aria-modal="true"
        aria-labelledby="guia-titulo"
        aria-describedby="guia-texto"
        className="fixed rounded-2xl border border-brand-border bg-brand-surface p-4 text-xs shadow-2xl"
        style={posicaoCartao(caixa, alturaCartao, vista.w, vista.h)}
      >
        <div className="flex items-start justify-between gap-2">
          <h2 id="guia-titulo" className="flex items-center gap-1.5 text-sm font-extrabold text-brand-secondary">
            <Compass className="h-4 w-4 shrink-0 text-brand-primary" aria-hidden />
            {passo.titulo}
          </h2>
          <button type="button" onClick={fechar} aria-label="Fechar guia" title="Fechar guia (Esc)" className="rounded p-0.5 text-brand-muted hover:text-brand-secondary">
            <X className="h-4 w-4" aria-hidden />
          </button>
        </div>
        <p id="guia-texto" className="mt-2 leading-relaxed text-brand-text">
          {passo.texto}
        </p>
        <div className="mt-3 flex items-center gap-2">
          <div className="flex gap-1" aria-hidden>
            {passos.map((_, i) => (
              <span key={i} className={`h-1.5 w-1.5 rounded-full ${i === indice ? 'bg-brand-primary' : 'bg-brand-border'}`} />
            ))}
          </div>
          <span className="whitespace-nowrap text-[11px] text-brand-muted">
            Passo {indice + 1} de {passos.length}
          </span>
        </div>
        <div className="mt-2.5 flex items-center justify-end gap-1.5 whitespace-nowrap border-t border-brand-border pt-2.5">
          <div className="contents">
            {!ultimo && (
              <button type="button" onClick={fechar} className="mr-auto rounded-lg px-1 py-1 font-semibold text-brand-muted hover:text-brand-secondary">
                Fechar guia
              </button>
            )}
            {indice > 0 && (
              <button
                type="button"
                onClick={() => setIndice((i) => i - 1)}
                className="inline-flex items-center gap-1 rounded-lg border border-brand-border px-2.5 py-1 font-semibold text-brand-secondary hover:border-brand-primary"
              >
                <ArrowLeft className="h-3.5 w-3.5" aria-hidden /> Anterior
              </button>
            )}
            <button
              ref={proximo}
              type="button"
              onClick={() => (ultimo ? fechar() : setIndice((i) => i + 1))}
              className="inline-flex items-center gap-1 rounded-lg bg-brand-primary px-2.5 py-1 font-semibold text-brand-on-primary hover:opacity-90"
            >
              {ultimo ? 'Começar a usar' : 'Próximo'}
              {!ultimo && <ArrowRight className="h-3.5 w-3.5" aria-hidden />}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
