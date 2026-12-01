/**
 * Endereços estáveis dentro do Fiscow (Spec 0017, H5 e H7): levam direto a uma regra tributária ou a
 * um campo do Guia SPED. São usados pelos links do Sankey, do painel "Conferir impostos" e de
 * "Entender esta linha".
 *
 *   regras/{pack_id}[/{rule_id}]
 *   guias/{sped}[/{registro}[/{campo}]]
 */
import type { SpedKind } from '../../types/fiscow';

export type Endereco =
  | { area: 'regras'; packId: string; ruleId?: string }
  | { area: 'guias'; sped: SpedKind; registro?: string; campo?: string };

const SPEDS: readonly SpedKind[] = ['efd_icms_ipi', 'efd_contribuicoes', 'ecd', 'ecf', 'efd_reinf', 'e_financeira'];
const SEGMENTO = /^(?!\.+$)[A-Za-z0-9_.-]+$/; // nunca só pontos

export function formatEndereco(e: Endereco): string {
  const partes = e.area === 'regras' ? ['regras', e.packId, e.ruleId] : ['guias', e.sped, e.registro, e.campo];
  const usadas: string[] = [];
  for (const p of partes) {
    if (!p) break;
    usadas.push(encodeURIComponent(p));
  }
  return usadas.join('/');
}

export function parseEndereco(texto: string): Endereco | null {
  const partes = texto.split('/').filter(Boolean).map(decodeURIComponent);
  if (partes.some((p) => !SEGMENTO.test(p))) return null;
  const [area, a, b, c] = partes;
  if (area === 'regras' && a && partes.length <= 3) return { area, packId: a, ruleId: b };
  if (area === 'guias' && a && (SPEDS as readonly string[]).includes(a) && partes.length <= 4) {
    return { area, sped: a as SpedKind, registro: b, campo: c };
  }
  return null;
}
