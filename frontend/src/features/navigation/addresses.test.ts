import { describe, expect, it } from 'vitest';
import { formatEndereco, parseEndereco } from './addresses';

describe('endereços de regra e de campo do Guia (Spec 0017)', () => {
  it('regra: ida e volta', () => {
    const e = { area: 'regras', packId: 'pis_nfe_nao_cumulativo', ruleId: 'PIS_CST01_ALIQUOTA_BASICA' } as const;
    const s = formatEndereco(e);
    expect(s).toBe('regras/pis_nfe_nao_cumulativo/PIS_CST01_ALIQUOTA_BASICA');
    expect(parseEndereco(s)).toEqual(e);
  });

  it('campo do Guia: ida e volta, com níveis opcionais', () => {
    expect(formatEndereco({ area: 'guias', sped: 'efd_icms_ipi', registro: 'C170', campo: 'VL_BC_ICMS' })).toBe(
      'guias/efd_icms_ipi/C170/VL_BC_ICMS',
    );
    expect(parseEndereco('guias/efd_contribuicoes/C170')).toEqual({
      area: 'guias',
      sped: 'efd_contribuicoes',
      registro: 'C170',
      campo: undefined,
    });
    expect(formatEndereco({ area: 'regras', packId: 'icms_interestadual' })).toBe('regras/icms_interestadual');
  });

  it('recusa endereços inválidos', () => {
    expect(parseEndereco('guias/sped_inexistente/C170')).toBeNull();
    expect(parseEndereco('regras')).toBeNull();
    expect(parseEndereco('outra/coisa')).toBeNull();
    expect(parseEndereco('regras/../../segredo')).toBeNull();
    expect(parseEndereco('regras/a/b/c/d')).toBeNull();
    expect(parseEndereco('regras/../x')).toBeNull();
  });
});
