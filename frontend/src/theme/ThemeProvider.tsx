import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import rawBrandConfig from '../../../brand.config.json';
import type { BrandConfigFile, BrandPreset, BrandTheme, BrandTokens } from '../types/fiscow';

const STORAGE_KEY = 'fiscow.brand_theme.v1';

const defaultConfig = rawBrandConfig as BrandConfigFile;

function buildDefaultTheme(config: BrandConfigFile): BrandTheme {
  const preset =
    config.presets[config.activePreset] ?? Object.values(config.presets)[0];
  return {
    appName: config.appName,
    subtitle: config.subtitle,
    logoFullUrl: `/brand/${config.logoFullPath}`,
    logoCompactUrl: `/brand/${config.logoCompactPath}`,
    logoAlt: config.logoAlt,
    presetId: config.activePreset,
    brand: { ...preset.brand },
    status: { ...preset.status },
  };
}

function applyThemeToCssVariables(theme: BrandTheme): void {
  const root = document.documentElement;
  root.style.setProperty('--brand-primary', theme.brand.primary);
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

function loadInitialTheme(): BrandTheme {
  const fallback = buildDefaultTheme(defaultConfig);
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY);
    if (!saved) return fallback;
    const parsed = JSON.parse(saved) as Partial<BrandTheme>;
    return {
      ...fallback,
      ...parsed,
      brand: { ...fallback.brand, ...(parsed.brand ?? {}) },
      status: { ...fallback.status, ...(parsed.status ?? {}) },
    };
  } catch {
    return fallback;
  }
}

interface ThemeContextValue {
  theme: BrandTheme;
  presets: Record<string, BrandPreset>;
  selectPreset: (presetId: string) => void;
  updateBrandToken: (key: keyof BrandTokens, value: string) => void;
  updateIdentity: (patch: Partial<Pick<BrandTheme, 'appName' | 'subtitle' | 'logoFullUrl' | 'logoCompactUrl' | 'logoAlt'>>) => void;
  importThemeJson: (jsonText: string) => { ok: boolean; error?: string };
  exportThemeJson: () => string;
  resetTheme: () => void;
}

const ThemeContext = createContext<ThemeContextValue | null>(null);

export const ThemeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [theme, setTheme] = useState<BrandTheme>(() => loadInitialTheme());

  useEffect(() => {
    applyThemeToCssVariables(theme);
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(theme));
    } catch {
      // ignora erro de quota do localStorage caso imagem seja muito grande
    }
  }, [theme]);

  const selectPreset = useCallback((presetId: string) => {
    const preset = defaultConfig.presets[presetId];
    if (!preset) return;
    setTheme((prev) => ({
      ...prev,
      presetId,
      brand: { ...preset.brand },
      status: { ...preset.status },
    }));
  }, []);

  const updateBrandToken = useCallback((key: keyof BrandTokens, value: string) => {
    setTheme((prev) => ({
      ...prev,
      presetId: 'custom',
      brand: {
        ...prev.brand,
        [key]: value,
      },
    }));
  }, []);

  const updateIdentity = useCallback(
    (
      patch: Partial<
        Pick<BrandTheme, 'appName' | 'subtitle' | 'logoFullUrl' | 'logoCompactUrl' | 'logoAlt'>
      >,
    ) => {
      setTheme((prev) => ({ ...prev, ...patch }));
    },
    [],
  );

  const importThemeJson = useCallback((jsonText: string): { ok: boolean; error?: string } => {
    try {
      const parsed = JSON.parse(jsonText) as Partial<BrandTheme>;
      if (!parsed || typeof parsed !== 'object' || !parsed.brand) {
        return { ok: false, error: 'JSON inválido: campo obrigatório "brand" não encontrado.' };
      }
      const fallback = buildDefaultTheme(defaultConfig);
      setTheme({
        ...fallback,
        ...parsed,
        brand: { ...fallback.brand, ...parsed.brand },
        status: { ...fallback.status, ...(parsed.status ?? {}) },
      });
      return { ok: true };
    } catch (err) {
      return {
        ok: false,
        error: err instanceof Error ? err.message : 'Não foi possível ler o JSON.',
      };
    }
  }, []);

  const exportThemeJson = useCallback(() => JSON.stringify(theme, null, 2), [theme]);

  const resetTheme = useCallback(() => {
    const fallback = buildDefaultTheme(defaultConfig);
    setTheme(fallback);
    window.localStorage.removeItem(STORAGE_KEY);
  }, []);

  const value = useMemo<ThemeContextValue>(
    () => ({
      theme,
      presets: defaultConfig.presets,
      selectPreset,
      updateBrandToken,
      updateIdentity,
      importThemeJson,
      exportThemeJson,
      resetTheme,
    }),
    [
      theme,
      selectPreset,
      updateBrandToken,
      updateIdentity,
      importThemeJson,
      exportThemeJson,
      resetTheme,
    ],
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
