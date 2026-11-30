// Exporta a Vaquinha (src/features/mascot/Vaquinha.tsx) como SVGs estáticos em public/brand/.
// Fonte única: o mesmo desenho do app gera o logo, o ícone e as imagens do instalador.
// Uso: node scripts/export-mascot.mjs
import { build } from 'esbuild';
import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const outDir = join(root, 'public', 'brand');
const tmp = join(root, 'node_modules', '.cache', 'mascot-export.mjs');

await build({
  stdin: {
    contents: `
      import React from 'react';
      import { renderToStaticMarkup } from 'react-dom/server';
      import { Vaquinha, VaquinhaCabeca } from './src/features/mascot/Vaquinha';
      export const svgs = {
        'vaquinha_sentada.svg': renderToStaticMarkup(React.createElement(Vaquinha, { pose: 'sentada', size: 400 })),
        'vaquinha_em_pe.svg': renderToStaticMarkup(React.createElement(Vaquinha, { pose: 'em_pe', size: 400 })),
        'vaquinha_icone.svg': renderToStaticMarkup(React.createElement(VaquinhaCabeca, { size: 512 })),
      };
    `,
    resolveDir: root,
    loader: 'tsx',
  },
  bundle: true,
  platform: 'node',
  packages: 'external',
  format: 'esm',
  jsx: 'automatic',
  outfile: tmp,
  logLevel: 'error',
});

const { svgs } = await import(pathToFileURL(tmp).href);
mkdirSync(outDir, { recursive: true });
for (const [name, markup] of Object.entries(svgs)) {
  const svg = markup.replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" ');
  writeFileSync(join(outDir, name), `<?xml version="1.0" encoding="UTF-8"?>\n${svg}\n`);
  console.log('gerado', join('public', 'brand', name));
}
