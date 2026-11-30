/**
 * Vaquinha do Fiscow (Spec 0006, H1): ilustração plana em tons pastel, inspirada no estilo do
 * cabritinho de referência — cabeça grande e redonda, orelhas abertas com interior rosado,
 * chifrinhos listrados, bochechas rosadas, coleira com sininho e cascos marrons.
 *
 * Duas poses: "sentada" (mesma postura da referência: patas da frente retas, traseiras abertas)
 * e "em_pe" (levantada, acenando). Desenho em SVG puro: nítido em qualquer tamanho e reutilizado
 * para gerar o logo e o ícone do aplicativo.
 */
import React from 'react';

export type VaquinhaPose = 'sentada' | 'em_pe';

const C = {
  pelo: '#F4F0EA',
  mancha: '#A89F9B',
  manchaEscura: '#8E8582',
  focinho: '#F2C7BC',
  narina: '#C98C84',
  rosa: '#F4B3AE',
  chifre: '#DDBB9A',
  listra: '#B88F6C',
  olho: '#5E4236',
  coleira: '#86624F',
  sino: '#E2B470',
  sinoSombra: '#C68F55',
  casco: '#6E5043',
  linha: '#8A7F7C',
  lingua: '#D47F79',
};

/** Cabeça (compartilhada pelas duas poses), desenhada em torno de (200, 185). */
const Cabeca: React.FC = () => (
  <g>
    {/* Chifrinhos listrados */}
    <g>
      <path d="M140 118 C 126 92 124 70 134 58 C 146 56 158 82 166 112 Z" fill={C.chifre} />
      <path d="M130 76 L 152 66 M128 90 L 156 80 M134 104 L 160 95" stroke={C.listra} strokeWidth="4" strokeLinecap="round" />
      <path d="M260 112 C 266 82 276 58 290 58 C 298 70 294 94 280 120 Z" fill={C.chifre} />
      <path d="M268 72 L 291 80 M264 88 L 293 95 M262 103 L 288 110" stroke={C.listra} strokeWidth="4" strokeLinecap="round" />
    </g>
    {/* Orelhas abertas com interior rosado */}
    <path d="M118 150 C 90 138 52 140 40 150 C 38 170 70 188 112 186 Z" fill={C.mancha} />
    <path d="M110 160 C 88 152 62 154 54 159 C 60 171 84 180 108 177 Z" fill={C.rosa} />
    <path d="M282 150 C 310 138 348 140 360 150 C 362 170 330 188 288 186 Z" fill={C.mancha} />
    <path d="M290 160 C 312 152 338 154 346 159 C 340 171 316 180 292 177 Z" fill={C.rosa} />
    {/* Rosto */}
    <path d="M200 96 C 262 96 306 140 306 196 C 306 248 260 276 200 276 C 140 276 94 248 94 196 C 94 140 138 96 200 96 Z" fill={C.pelo} stroke={C.linha} strokeOpacity="0.25" strokeWidth="2" />
    {/* Manchas de vaca (no lugar das áreas cinza do cabritinho) */}
    <path d="M110 162 C 112 126 150 102 176 104 C 178 132 160 160 150 196 C 140 214 118 214 104 204 C 100 190 104 176 110 162 Z" fill={C.mancha} />
    <path d="M290 156 C 286 128 262 106 236 104 C 238 128 250 150 262 172 C 272 188 290 190 300 182 Z" fill={C.mancha} />
    {/* Topete */}
    <path d="M176 104 C 178 90 190 84 198 92 C 204 82 220 84 222 98 C 214 102 190 104 176 104 Z" fill={C.pelo} />
    {/* Olhos */}
    <ellipse cx="158" cy="186" rx="10" ry="12" fill={C.olho} />
    <ellipse cx="242" cy="186" rx="10" ry="12" fill={C.olho} />
    <circle cx="161" cy="182" r="3" fill="#FFFFFF" opacity="0.85" />
    <circle cx="245" cy="182" r="3" fill="#FFFFFF" opacity="0.85" />
    {/* Bochechas */}
    <ellipse cx="136" cy="220" rx="17" ry="11" fill={C.rosa} />
    <ellipse cx="264" cy="220" rx="17" ry="11" fill={C.rosa} />
    {/* Focinho */}
    <ellipse cx="200" cy="236" rx="52" ry="34" fill={C.focinho} />
    <ellipse cx="182" cy="228" rx="6" ry="4.5" fill={C.narina} />
    <ellipse cx="218" cy="228" rx="6" ry="4.5" fill={C.narina} />
    {/* Sorriso com linguinha */}
    <path d="M184 246 C 190 254 196 255 200 250 C 204 255 210 254 216 246" fill="none" stroke={C.olho} strokeWidth="4" strokeLinecap="round" />
    <path d="M193 251 C 193 262 207 262 207 251 C 204 254 196 254 193 251 Z" fill={C.lingua} />
  </g>
);

/** Coleira com sininho dourado. */
const Coleira: React.FC = () => (
  <g>
    <path d="M140 266 C 168 286 232 286 260 266 L 262 276 C 232 298 168 298 138 276 Z" fill={C.coleira} />
    <path d="M200 286 C 188 290 186 302 186 312 C 186 318 182 320 180 324 L 220 324 C 218 320 214 318 214 312 C 214 302 212 290 200 286 Z" fill={C.sino} />
    <rect x="179" y="321" width="42" height="6" rx="3" fill={C.sinoSombra} />
    <circle cx="200" cy="330" r="6" fill={C.sinoSombra} />
  </g>
);

const Sentada: React.FC = () => (
  <g>
    <ellipse cx="200" cy="452" rx="150" ry="12" fill="#000000" opacity="0.07" />
    {/* Rabinho com tufo */}
    <path d="M110 372 C 92 366 82 346 90 330 C 96 322 104 330 102 340 C 100 352 110 360 118 362 Z" fill={C.manchaEscura} />
    {/* Corpo sentado */}
    <path d="M146 262 C 118 300 100 350 92 400 C 86 430 112 446 150 446 L 252 446 C 290 446 316 430 310 400 C 302 350 284 300 256 262 Z" fill={C.pelo} stroke={C.linha} strokeOpacity="0.25" strokeWidth="2" />
    {/* Mancha nas costas e peito felpudo */}
    <path d="M100 380 C 104 346 118 316 134 300 C 142 330 140 370 128 400 C 116 410 102 402 100 380 Z" fill={C.mancha} />
    <path d="M286 360 C 280 336 270 312 260 300 C 254 326 258 350 270 372 C 278 380 288 374 286 360 Z" fill={C.mancha} />
    <path d="M164 290 C 160 310 160 332 168 350 C 178 368 192 376 200 380 C 208 376 222 368 232 350 C 240 332 240 310 236 290 Z" fill="#FFFFFF" opacity="0.7" />
    {/* Patas traseiras abertas (como na referência) */}
    <path d="M70 446 C 56 430 58 404 74 392 C 92 380 114 392 118 414 C 120 432 110 448 92 450 C 82 451 76 450 70 446 Z" fill={C.casco} />
    <path d="M330 446 C 344 430 342 404 326 392 C 308 380 286 392 282 414 C 280 432 290 448 308 450 C 318 451 324 450 330 446 Z" fill={C.casco} />
    {/* Patas da frente retas, com linhas de contorno */}
    <path d="M148 330 C 150 370 156 410 164 432" fill="none" stroke={C.linha} strokeWidth="3" strokeLinecap="round" />
    <path d="M252 330 C 250 370 244 410 236 432" fill="none" stroke={C.linha} strokeWidth="3" strokeLinecap="round" />
    <path d="M196 384 L 198 432 M204 384 L 202 432" stroke={C.linha} strokeWidth="3" strokeLinecap="round" />
    <path d="M162 426 C 178 422 194 422 198 428 L 198 448 C 190 456 176 456 170 448 C 168 456 160 456 158 448 Z" fill={C.casco} />
    <path d="M238 426 C 222 422 206 422 202 428 L 202 448 C 210 456 224 456 230 448 C 232 456 240 456 242 448 Z" fill={C.casco} />
  </g>
);

const EmPe: React.FC = () => (
  <g>
    <ellipse cx="200" cy="458" rx="96" ry="10" fill="#000000" opacity="0.07" />
    {/* Rabinho */}
    <path d="M276 330 C 300 326 314 306 308 290 C 302 282 294 292 296 302 C 298 314 288 320 278 320 Z" fill={C.manchaEscura} />
    {/* Corpo em pé */}
    <path d="M146 262 C 128 294 122 330 126 370 C 130 396 150 404 200 404 C 250 404 270 396 274 370 C 278 330 272 294 254 262 Z" fill={C.pelo} stroke={C.linha} strokeOpacity="0.25" strokeWidth="2" />
    <path d="M128 352 C 130 324 140 300 152 288 C 160 312 158 340 148 364 C 140 372 128 368 128 352 Z" fill={C.mancha} />
    <path d="M272 340 C 268 318 262 300 252 290 C 246 312 248 334 258 352 C 266 360 274 354 272 340 Z" fill={C.mancha} />
    <path d="M166 290 C 162 312 164 336 174 352 C 182 364 194 370 200 372 C 206 370 218 364 226 352 C 236 336 238 312 234 290 Z" fill="#FFFFFF" opacity="0.7" />
    {/* Pernas */}
    <rect x="146" y="390" width="26" height="62" rx="12" fill={C.pelo} />
    <rect x="228" y="390" width="26" height="62" rx="12" fill={C.pelo} />
    <rect x="176" y="396" width="20" height="50" rx="10" fill={C.mancha} />
    <rect x="204" y="396" width="20" height="50" rx="10" fill={C.mancha} />
    <path d="M144 440 L 174 440 L 174 456 C 166 462 152 462 144 456 Z" fill={C.casco} />
    <path d="M226 440 L 256 440 L 256 456 C 248 462 234 462 226 456 Z" fill={C.casco} />
    <path d="M176 436 L 196 436 L 196 450 C 190 454 182 454 176 450 Z" fill={C.casco} />
    <path d="M204 436 L 224 436 L 224 450 C 218 454 210 454 204 450 Z" fill={C.casco} />
    {/* Patinha acenando: braço arredondado com casquinho */}
    <path d="M152 300 C 126 292 108 270 102 240" fill="none" stroke={C.linha} strokeWidth="30" strokeLinecap="round" opacity="0.35" />
    <path d="M152 300 C 126 292 108 270 102 240" fill="none" stroke={C.pelo} strokeWidth="26" strokeLinecap="round" />
    <ellipse cx="100" cy="230" rx="15" ry="13" fill={C.casco} transform="rotate(-20 100 230)" />
  </g>
);

/** Só a cabeça, enquadrada em quadrado — base do ícone do app e do instalador. */
export const VaquinhaCabeca: React.FC<{ size?: number; className?: string }> = ({ size = 64, className = '' }) => (
  <svg viewBox="30 48 340 300" width={size} height={size} className={className} aria-hidden>
    <Coleira />
    <Cabeca />
  </svg>
);

interface VaquinhaProps {
  pose?: VaquinhaPose;
  size?: number;
  className?: string;
  /** Texto alternativo; vazio = decorativa. */
  title?: string;
}

export const Vaquinha: React.FC<VaquinhaProps> = ({ pose = 'sentada', size = 120, className = '', title = '' }) => (
  <svg
    viewBox="0 0 400 470"
    width={size}
    height={(size * 470) / 400}
    className={className}
    role={title ? 'img' : undefined}
    aria-hidden={title ? undefined : true}
    aria-label={title || undefined}
  >
    {pose === 'sentada' ? <Sentada /> : <EmPe />}
    <Coleira />
    <Cabeca />
  </svg>
);
