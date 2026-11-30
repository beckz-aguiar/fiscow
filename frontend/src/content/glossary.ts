/** Glossário central (Constituição Art. VII §2): consulta por termo ou por coluna de tabela. */
import raw from './glossario.json';

export interface GlossarySource {
  titulo: string;
  url: string;
}

export interface GlossaryEntry {
  id: string;
  termo: string;
  simples: string;
  exemplo: string;
  fonte: GlossarySource | null;
  colunas: string[];
}

interface GlossaryFile {
  versao: string;
  termos: GlossaryEntry[];
}

const data = raw as GlossaryFile;

export const GLOSSARY: readonly GlossaryEntry[] = data.termos;

const byId = new Map(GLOSSARY.map((entry) => [entry.id, entry]));
const byColumn = new Map<string, GlossaryEntry>();
for (const entry of GLOSSARY) {
  for (const col of entry.colunas) {
    if (!byColumn.has(col)) byColumn.set(col, entry);
  }
}

export function glossaryById(id: string): GlossaryEntry | undefined {
  return byId.get(id);
}

/** Verbete associado a uma coluna (ex.: `v_bc_icms`, `CFOP`, `c100_CHV_NFE`). */
export function glossaryForColumn(column: string): GlossaryEntry | undefined {
  return byColumn.get(column) ?? byColumn.get(column.replace(/^total_/, ''));
}

function normalize(text: string): string {
  return text
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase();
}

/** Busca simples por termo, explicação ou coluna (usada na Vaquinha Guia). */
export function searchGlossary(query: string, limit = 8): GlossaryEntry[] {
  const q = normalize(query.trim());
  if (!q) return [];
  return GLOSSARY.filter(
    (entry) =>
      normalize(entry.termo).includes(q) ||
      normalize(entry.simples).includes(q) ||
      entry.colunas.some((col) => normalize(col).includes(q)),
  ).slice(0, limit);
}
