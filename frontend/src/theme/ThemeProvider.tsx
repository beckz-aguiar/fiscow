import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import rawBrandConfig from '../../../brand.config.json';
import type { BrandConfigFile, BrandTheme } from '../types/fiscow';

const MODE_STORAGE_KEY = 'fiscow.color_mode.v1';

const brandConfig = rawBrandConfig as BrandConfigFile;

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
  toggleColorMode: () => void;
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
  const isDark = presetId === 'modo-escuro';

  useEffect(() => {
    applyThemeToCssVariables(theme);
    try {
      window.localStorage.setItem(MODE_STORAGE_KEY, presetId);
    } catch {
      // ignora erro de armazenamento
    }
  }, [theme, presetId]);

  const toggleColorMode = useCallback(() => {
    setPresetId((prev) => (prev === 'modo-escuro' ? 'fiscow-padrao' : 'modo-escuro'));
  }, []);

  const value = useMemo<ThemeContextValue>(
    () => ({ theme, isDark, toggleColorMode }),
    [theme, isDark, toggleColorMode],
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
