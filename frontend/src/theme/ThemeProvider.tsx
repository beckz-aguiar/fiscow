import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import rawBrandConfig from '../../../brand.config.json';
import type { BrandConfigFile, BrandTheme } from '../types/fiscow';

const MODE_STORAGE_KEY = 'fiscow.color_mode.v1';

const brandConfig = rawBrandConfig as BrandConfigFile;

/** Família de paleta (ex.: "classica", "grafite-lima") e modo claro/escuro de cada preset. */
export interface FamiliaPaleta {
  id: string;
  rotulo: string;
}

export const FAMILIAS: FamiliaPaleta[] = [
  { id: 'grafite-lima', rotulo: 'Grafite e lima' },
  { id: 'classica', rotulo: 'Clássica (oliva)' },
].filter((f) => Object.values(brandConfig.presets).some((p) => p.family === f.id));

function presetDe(familia: string, modo: 'claro' | 'escuro'): string | null {
  const achado = Object.entries(brandConfig.presets).find(([, p]) => p.family === familia && p.mode === modo);
  return achado ? achado[0] : null;
}

function buildThemeForPreset(presetId: string): BrandTheme {
  const resolvedId = brandConfig.presets[presetId] ? presetId : brandConfig.activePreset;
  const preset = brandConfig.presets[resolvedId] ?? Object.values(brandConfig.presets)[0];
  return {
    appName: brandConfig.appName,
    subtitle: brandConfig.subtitle,
    logoFullUrl: '/brand/logo_wordmark.png',
    logoCompactUrl: '/brand/logo_icon.png',
    logoAlt: brandConfig.logoAlt,
    presetId: resolvedId,
    brand: { ...preset.brand },
    status: { ...preset.status },
  };
}

function applyThemeToCssVariables(theme: BrandTheme): void {
  const root = document.documentElement;
  root.style.setProperty('--brand-primary', theme.brand.primary);
  // Cor da marca em textos e ícones (pode ser mais escura que a de preenchimento, por contraste)
  root.style.setProperty('--brand-primary-text', theme.brand.primaryText || theme.brand.primary);
  // Texto sobre botões cheios na cor da marca
  root.style.setProperty('--brand-on-primary', theme.brand.onPrimary || theme.brand.background);
  root.style.setProperty('--brand-secondary', theme.brand.secondary);
  root.style.setProperty('--brand-accent', theme.brand.accent);
  root.style.setProperty('--brand-surface', theme.brand.surface);
  root.style.setProperty('--brand-background', theme.brand.background);
  root.style.setProperty('--brand-text-primary', theme.brand.textPrimary);
  root.style.setProperty('--brand-text-muted', theme.brand.textMuted);
  root.style.setProperty('--brand-border', theme.brand.border);

  root.style.setProperty('--status-approved', theme.status.approved);
  root.style.setProperty('--status-approved-bg', theme.status.approvedBg);
  root.style.setProperty('--status-excluded', theme.status.excluded);
  root.style.setProperty('--status-excluded-bg', theme.status.excludedBg);
  root.style.setProperty('--status-warning', theme.status.warning);
  root.style.setProperty('--status-warning-bg', theme.status.warningBg);

  document.title = `${theme.appName} — ${theme.subtitle}`;
}

interface ThemeContextValue {
  theme: BrandTheme;
  isDark: boolean;
  /** Família da paleta ativa (ex.: "grafite-lima"). */
  familia: string;
  toggleColorMode: () => void;
  /** Troca a paleta mantendo o modo (claro/escuro) atual. */
  setFamilia: (familia: string) => void;
}

const ThemeContext = createContext<ThemeContextValue | null>(null);

export const ThemeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [presetId, setPresetId] = useState<string>(() => {
    try {
      const saved = window.localStorage.getItem(MODE_STORAGE_KEY);
      if (saved && brandConfig.presets[saved]) return saved;
    } catch {
      // usa preset padrão definido em brand.config.json
    }
    return brandConfig.activePreset;
  });

  const theme = useMemo(() => buildThemeForPreset(presetId), [presetId]);
  const preset = brandConfig.presets[theme.presetId];
  const isDark = preset?.mode ? preset.mode === 'escuro' : theme.presetId === 'modo-escuro';
  const familia = preset?.family || 'classica';

  useEffect(() => {
    applyThemeToCssVariables(theme);
    try {
      window.localStorage.setItem(MODE_STORAGE_KEY, presetId);
    } catch {
      // ignora erro de armazenamento
    }
  }, [theme, presetId]);

  const toggleColorMode = useCallback(() => {
    setPresetId((prev) => {
      const atual = brandConfig.presets[prev];
      const outro = atual?.family ? presetDe(atual.family, atual.mode === 'escuro' ? 'claro' : 'escuro') : null;
      if (outro) return outro;
      return prev === 'modo-escuro' ? 'fiscow-padrao' : 'modo-escuro';
    });
  }, []);

  const setFamilia = useCallback(
    (nova: string) => setPresetId((prev) => presetDe(nova, brandConfig.presets[prev]?.mode === 'claro' ? 'claro' : 'escuro') ?? prev),
    [],
  );

  const value = useMemo<ThemeContextValue>(
    () => ({ theme, isDark, familia, toggleColorMode, setFamilia }),
    [theme, isDark, familia, toggleColorMode, setFamilia],
  );

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
};

export function useTheme(): ThemeContextValue {
  const ctx = useContext(ThemeContext);
  if (!ctx) {
    throw new Error('useTheme deve ser utilizado dentro de ThemeProvider.');
  }
  return ctx;
}
