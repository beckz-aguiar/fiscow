/**
 * Vaquinha do Fiscow (Spec 0006 H1, redesenho na Spec 0007 H8).
 *
 * Ilustração plana com contorno único e contínuo na cor da marca (marrom #3A2214), usando só a
 * paleta do Fiscow: pelagem creme, manchas marrons, coleira verde-folha e sininho no verde de
 * destaque. Detalhes de acabamento:
 *
 * - chifres e orelhas são desenhados ATRÁS da cabeça, com a base escondida pelo contorno: ficam
 *   presos à cabeça em qualquer tamanho;
 * - as manchas são recortadas (clipPath) pelo formato da cabeça e do corpo: nunca vazam;
 * - todas as partes usam o mesmo traço (espessura, junções e pontas arredondadas).
 *
 * Duas poses: "sentada" (patas da frente retas, traseiras abertas) e "em_pe" (acenando).
 * O mesmo desenho gera o logo e o ícone do aplicativo (scripts/export-mascot.mjs).
 */
import React, { useId } from 'react';

export type VaquinhaPose = 'sentada' | 'em_pe';

/** Cores: paleta da marca (brand.config.json) e tons derivados do marrom. */
const C = {
  contorno: '#3A2214', // brand secondary
  pelo: '#FBF7EE', // creme (fundo claro da marca, um passo mais claro)
  mancha: '#3A2214',
  focinho: '#EAD6C2', // marrom a 20%
  narina: '#8A6A55', // marrom a 60%
  chifre: '#E2CBAE', // marrom a 28%
  anel: '#B99877', // marrom a 45%
  orelhaDentro: '#EAD6C2',
  bochecha: '#EFCDB8',
  coleira: '#4F7A1C', // brand primary
  sino: '#7FA82E', // brand accent
  sombra: '#3A2214',
};

const T = {
  stroke: C.contorno,
  strokeWidth: 6,
  strokeLinejoin: 'round' as const,
  strokeLinecap: 'round' as const,
};

const CABECA =
  'M200 100 C258 100 302 136 302 190 C302 242 262 274 200 274 C138 274 98 242 98 190 C98 136 142 100 200 100 Z';

/** Cabeça completa (orelhas e chifres atrás, rosto, focinho). Centro em (200, 188). */
const Cabeca: React.FC<{ uid: string }> = ({ uid }) => (
  <g>
    {/* Chifres: base escondida atrás da cabeça */}
    <path d="M140 132 C128 108 124 86 132 64 C136 56 146 58 148 66 C152 88 162 108 174 122 Z" fill={C.chifre} {...T} />
    <path d="M260 132 C272 108 276 86 268 64 C264 56 254 58 252 66 C248 88 238 108 226 122 Z" fill={C.chifre} {...T} />
    <path d="M131 86 C137 84 143 85 148 89 M134 103 C141 100 148 101 154 105" fill="none" stroke={C.anel} strokeWidth={4} strokeLinecap="round" />
    <path d="M269 86 C263 84 257 85 252 89 M266 103 C259 100 252 101 246 105" fill="none" stroke={C.anel} strokeWidth={4} strokeLinecap="round" />
    {/* Orelhas: abertas para os lados, encaixadas sob a cabeça */}
    <path d="M118 164 C92 150 58 150 40 164 C50 186 84 198 120 190 Z" fill={C.pelo} {...T} />
    <path d="M110 170 C90 162 68 162 56 168 C66 180 88 186 112 183 Z" fill={C.orelhaDentro} />
    <path d="M282 164 C308 150 342 150 360 164 C350 186 316 198 280 190 Z" fill={C.pelo} {...T} />
    <path d="M290 170 C310 162 332 162 344 168 C334 180 312 186 288 183 Z" fill={C.orelhaDentro} />
    {/* Rosto com manchas recortadas pelo formato da cabeça */}
    <clipPath id={`${uid}-cabeca`}>
      <path d={CABECA} />
    </clipPath>
    <path d={CABECA} fill={C.pelo} />
    <g clipPath={`url(#${uid}-cabeca)`}>
      <path d="M96 150 C110 118 146 104 172 112 C178 136 170 168 150 196 C132 212 108 210 96 196 Z" fill={C.mancha} />
      <path d="M304 132 C290 112 262 102 240 106 C236 124 248 146 268 160 C284 168 300 162 306 152 Z" fill={C.mancha} />
    </g>
    <path d={CABECA} fill="none" {...T} />
    {/* Topete */}
    <path d="M178 106 C180 90 194 86 200 98 C206 86 220 90 222 106 C210 101 190 101 178 106 Z" fill={C.mancha} {...T} strokeWidth={4} />
    {/* Olhos: branco + pupila, legíveis sobre a mancha e sobre o creme */}
    <circle cx="156" cy="182" r="14" fill="#FFFFFF" {...T} strokeWidth={4} />
    <circle cx="244" cy="182" r="14" fill="#FFFFFF" {...T} strokeWidth={4} />
    <circle cx="158" cy="184" r="8.5" fill={C.contorno} />
    <circle cx="242" cy="184" r="8.5" fill={C.contorno} />
    <circle cx="161" cy="180" r="3" fill="#FFFFFF" />
    <circle cx="245" cy="180" r="3" fill="#FFFFFF" />
    {/* Bochechas */}
    <ellipse cx="128" cy="222" rx="14" ry="9" fill={C.bochecha} />
    <ellipse cx="272" cy="222" rx="14" ry="9" fill={C.bochecha} />
    {/* Focinho, narinas e sorriso */}
    <ellipse cx="200" cy="232" rx="60" ry="36" fill={C.focinho} {...T} />
    <ellipse cx="180" cy="226" rx="7" ry="5" fill={C.narina} />
    <ellipse cx="220" cy="226" rx="7" ry="5" fill={C.narina} />
    <path d="M184 246 Q200 258 216 246" fill="none" {...T} strokeWidth={5} />
  </g>
);

const Coleira: React.FC = () => (
  <g>
    <path d="M146 262 C176 280 224 280 254 262 L258 280 C226 298 174 298 142 280 Z" fill={C.coleira} {...T} />
    <path d="M200 286 C186 286 182 298 182 310 L176 322 L224 322 L218 310 C218 298 214 286 200 286 Z" fill={C.sino} {...T} />
    <circle cx="200" cy="328" r="6" fill={C.contorno} />
  </g>
);

const CORPO_SENTADA =
  'M150 262 C120 300 104 352 100 400 C98 430 120 446 156 446 L244 446 C280 446 302 430 300 400 C296 352 280 300 250 262 Z';

const Sentada: React.FC<{ uid: string }> = ({ uid }) => (
  <g>
    <ellipse cx="200" cy="454" rx="160" ry="10" fill={C.sombra} opacity="0.12" />
    {/* Rabinho */}
    <path d="M106 392 C82 386 70 362 80 340" fill="none" {...T} />
    <path d="M70 338 C66 322 82 314 90 326 C96 336 88 346 78 346 Z" fill={C.mancha} {...T} strokeWidth={4} />
    {/* Patas traseiras abertas (atrás do corpo) */}
    <path d="M72 446 C56 428 60 396 86 384 C110 374 130 392 130 418 C130 438 114 452 92 452 C84 452 77 450 72 446 Z" fill={C.pelo} {...T} />
    <path d="M328 446 C344 428 340 396 314 384 C290 374 270 392 270 418 C270 438 286 452 308 452 C316 452 323 450 328 446 Z" fill={C.pelo} {...T} />
    {/* Cascos traseiros: ovais com o mesmo contorno do resto */}
    <ellipse cx="92" cy="436" rx="20" ry="13" fill={C.mancha} {...T} />
    <ellipse cx="308" cy="436" rx="20" ry="13" fill={C.mancha} {...T} />
    {/* Corpo */}
    <clipPath id={`${uid}-corpo`}>
      <path d={CORPO_SENTADA} />
    </clipPath>
    <path d={CORPO_SENTADA} fill={C.pelo} />
    <g clipPath={`url(#${uid}-corpo)`}>
      <path d="M90 360 C100 330 126 314 146 322 C156 350 148 388 124 404 C106 412 92 398 90 380 Z" fill={C.mancha} />
      <path d="M310 330 C296 318 276 322 268 338 C266 356 280 372 300 372 Z" fill={C.mancha} />
    </g>
    <path d={CORPO_SENTADA} fill="none" {...T} />
    {/* Patas da frente retas, com cascos */}
    <rect x="160" y="356" width="32" height="92" rx="16" fill={C.pelo} {...T} />
    <rect x="208" y="356" width="32" height="92" rx="16" fill={C.pelo} {...T} />
    <path d="M160 426 L192 426 L192 432 C192 441 185 448 176 448 C167 448 160 441 160 432 Z" fill={C.mancha} {...T} />
    <path d="M208 426 L240 426 L240 432 C240 441 233 448 224 448 C215 448 208 441 208 432 Z" fill={C.mancha} {...T} />
  </g>
);

const CORPO_EM_PE =
  'M150 262 C130 292 124 330 128 368 C132 396 152 406 200 406 C248 406 268 396 272 368 C276 330 270 292 250 262 Z';

const EmPe: React.FC<{ uid: string }> = ({ uid }) => (
  <g>
    <ellipse cx="200" cy="460" rx="100" ry="9" fill={C.sombra} opacity="0.12" />
    {/* Rabinho */}
    <path d="M268 344 C292 340 304 318 298 300" fill="none" {...T} />
    <path d="M290 298 C288 282 304 278 310 290 C314 300 306 308 296 306 Z" fill={C.mancha} {...T} strokeWidth={4} />
    {/* Pernas */}
    {[146, 224].map((x) => (
      <g key={x}>
        <rect x={x} y="382" width="30" height="74" rx="15" fill={C.pelo} {...T} />
        <path d={`M${x} 436 L${x + 30} 436 L${x + 30} 441 C${x + 30} 450 ${x + 23} 456 ${x + 15} 456 C${x + 7} 456 ${x} 450 ${x} 441 Z`} fill={C.mancha} {...T} />
      </g>
    ))}
    {/* Corpo */}
    <clipPath id={`${uid}-corpo`}>
      <path d={CORPO_EM_PE} />
    </clipPath>
    <path d={CORPO_EM_PE} fill={C.pelo} />
    <g clipPath={`url(#${uid}-corpo)`}>
      <path d="M118 340 C124 312 144 298 160 304 C166 330 158 360 140 374 C126 380 116 366 118 350 Z" fill={C.mancha} />
      <path d="M282 312 C270 300 252 304 246 320 C244 338 258 350 278 348 Z" fill={C.mancha} />
    </g>
    <path d={CORPO_EM_PE} fill="none" {...T} />
    {/* Patinha acenando */}
    <path d="M156 300 C130 290 112 268 106 240" fill="none" stroke={C.contorno} strokeWidth={34} strokeLinecap="round" />
    <path d="M156 300 C130 290 112 268 106 240" fill="none" stroke={C.pelo} strokeWidth={22} strokeLinecap="round" />
    <ellipse cx="104" cy="230" rx="15" ry="12" fill={C.mancha} {...T} strokeWidth={4} transform="rotate(-20 104 230)" />
  </g>
);

function useSvgId(): string {
  return `vq${useId().replace(/[^a-zA-Z0-9]/g, '')}`;
}

/** Só a cabeça (com a coleira), enquadrada em quadrado: base do ícone do app e do instalador. */
export const VaquinhaCabeca: React.FC<{ size?: number; className?: string }> = ({ size = 64, className = '' }) => {
  const uid = useSvgId();
  return (
    <svg viewBox="26 40 348 348" width={size} height={size} className={className} aria-hidden>
      <Coleira />
      <Cabeca uid={uid} />
    </svg>
  );
};

interface VaquinhaProps {
  pose?: VaquinhaPose;
  size?: number;
  className?: string;
  /** Texto alternativo; vazio = decorativa. */
  title?: string;
}

export const Vaquinha: React.FC<VaquinhaProps> = ({ pose = 'sentada', size = 120, className = '', title = '' }) => {
  const uid = useSvgId();
  return (
    <svg
      viewBox="20 40 360 430"
      width={size}
      height={(size * 430) / 360}
      className={className}
      role={title ? 'img' : undefined}
      aria-hidden={title ? undefined : true}
      aria-label={title || undefined}
    >
      {pose === 'sentada' ? <Sentada uid={uid} /> : <EmPe uid={uid} />}
      <Coleira />
      <Cabeca uid={uid} />
    </svg>
  );
};
