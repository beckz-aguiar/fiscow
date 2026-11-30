/** Aba "Reforma Tributária" dos Guias SPED (Spec 0014). */
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import glossario from '../../content/glossario.json';
import { LINHA_DO_TEMPO, PENDENCIAS, REVISADO_EM, SIGLAS } from '../../content/reforma';
import { ReformaView } from './ReformaView';

afterEach(cleanup);

describe('conteúdo da Reforma Tributária', () => {
  it('cada etapa e cada pendência citam a base legal', () => {
    for (const e of LINHA_DO_TEMPO) expect(e.base.length).toBeGreaterThan(0);
    for (const p of PENDENCIAS) expect(p.base.length).toBeGreaterThan(0);
    for (const s of SIGLAS) expect(s.base).toBeTruthy();
  });

  it('linha do tempo cobre 2026 a 2033, em ordem', () => {
    expect(LINHA_DO_TEMPO.map((e) => e.ano)).toEqual(['2026', '2027', '2028', '2029 a 2032', '2033']);
  });

  it('o que depende de decisão aparece como pendente (sem alíquota definitiva da CBS de 2027)', () => {
    const titulos = PENDENCIAS.map((p) => p.titulo);
    expect(titulos).toContain('Alíquota da CBS em 2027');
    expect(titulos).toContain('Alíquotas do Imposto Seletivo');
    const e2027 = LINHA_DO_TEMPO.find((e) => e.ano === '2027')!;
    expect(e2027.itens.join(' ')).not.toMatch(/11,\d%/);
  });

  it('data de revisão no formato dd/mm/aaaa', () => {
    expect(REVISADO_EM).toMatch(/^\d{2}\/\d{2}\/\d{4}$/);
  });

  it('siglas novas têm verbete no glossário', () => {
    const termos = glossario.termos.map((t) => t.id);
    for (const id of ['cbs', 'ibs', 'imposto_seletivo', 'cgibs', 'cclasstrib', 'split_payment', 'reforma_tributaria']) {
      expect(termos).toContain(id);
    }
  });
});

describe('ReformaView', () => {
  it('mostra linha do tempo, siglas, mudanças de 2027 e pendências', () => {
    render(<ReformaView />);
    expect(screen.getByRole('heading', { name: 'Reforma Tributária do Consumo' })).toBeTruthy();
    expect(screen.getByRole('heading', { name: /Linha do tempo/ })).toBeTruthy();
    expect(screen.getByRole('heading', { name: /As novas siglas/ })).toBeTruthy();
    expect(screen.getByRole('heading', { name: /O que muda a partir de 2027/ })).toBeTruthy();
    expect(screen.getByRole('heading', { name: /Ainda em definição/ })).toBeTruthy();
    expect(screen.getByText('CBS')).toBeTruthy();
    expect(screen.getByText('cClassTrib')).toBeTruthy();
    expect(screen.getByText(REVISADO_EM)).toBeTruthy();
  });

  it('links de fonte abrem fora do app', () => {
    render(<ReformaView />);
    const links = screen.getAllByRole('link');
    expect(links.length).toBeGreaterThan(0);
    for (const a of links) {
      expect(a.getAttribute('target')).toBe('_blank');
      expect(a.getAttribute('href')).toMatch(/^https:\/\/(www\.planalto\.gov\.br|www\.gov\.br|www12\.senado\.leg\.br)\//);
    }
  });
});
